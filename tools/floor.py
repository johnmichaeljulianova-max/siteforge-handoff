#!/usr/bin/env python
"""
THE FACTORY FLOOR — the control surface for building sites in bulk.

    python tools/floor.py            -> http://localhost:8010

Stdlib only (same pattern as scout/ui.py). No framework, no build step, no pip.

WHAT IT IS
----------
One screen an operator running many sites actually needs: every site as a row, what STAGE
it is at, whether it passes the gate, what is blocking it, and one-click actions to move it
forward. Plus the scout board underneath — pick a market, and it becomes a queued site.

STATE IS DERIVED FROM DISK, NOT FROM A STATE MACHINE.
The pipeline writes files (site-spec.json, content/pages/*.json, dist/, score-report.json),
and those files ARE the truth. Reading them is always correct, never drifts, and survives a
crash. batch.py's status field is advisory; the disk is authoritative. So this reads:

    site-spec.json         exists   -> the site is scaffolded
    content/pages/*.json   exist    -> content generated
    dist/index.html        exists   -> built
    score-report.json      exists   -> scored; we read the verdict + blockers from it
    phone.trackingNumber   set      -> the one thing that hard-blocks the ship

Actions shell out to the tools that already exist (tools/assemble.py, engine/tools/
scorer.py) — the floor orchestrates, it does not reimplement. And it NEVER adds an override:
a blocked site cannot be marked ready from here, because the whole point of the gate is that
you can't argue with it.
"""
import http.server, json, os, socketserver, subprocess, sys, io, glob, threading, urllib.parse

import functools

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SITES = os.path.join(ROOT, "sites")
PORT = 8010
if __name__ == "__main__":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

# jobs currently running (site -> status string), so the UI can show "building..."
JOBS = {}

# Per-site preview servers. A built site links its assets by ABSOLUTE path (/img/...,
# /_astro/x.css) — so it MUST be served from a root, not a /preview/<name>/ subpath, or
# every stylesheet and image 404s and the page renders bare. So each site's dist/ gets its
# own tiny static server on its own port (exactly what `astro preview` does), started on
# demand and reused. site -> port.
PREVIEWS = {}
_PREVIEW_BASE = 8020


def ensure_preview(name):
    """Start (or reuse) a static server rooted at sites/<name>/dist. Returns the port."""
    if name in PREVIEWS:
        return PREVIEWS[name]
    dist = os.path.join(SITES, name, "dist")
    if not os.path.isdir(dist):
        return None
    port = _PREVIEW_BASE + (len(PREVIEWS) % 200)
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=dist)
    handler.log_message = lambda *a, **k: None
    srv = socketserver.ThreadingTCPServer(("127.0.0.1", port), handler)
    srv.allow_reuse_address = True
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    PREVIEWS[name] = port
    return port

CSS = """
:root{--bg:#0f1115;--card:#171a21;--line:#242833;--tx:#e6e8ec;--dim:#8b93a7;
--good:#3fb950;--warn:#d29922;--bad:#f85149;--acc:#58a6ff}
@media(prefers-color-scheme:light){:root{--bg:#f6f7f9;--card:#fff;--line:#e3e6ea;
--tx:#1b1f27;--dim:#6b7280;--acc:#0969da}}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--tx);font:14px/1.5 ui-sans-serif,system-ui,-apple-system,Segoe UI,Roboto,sans-serif}
header{padding:18px 26px;border-bottom:1px solid var(--line);display:flex;align-items:baseline;gap:14px;flex-wrap:wrap}
h1{font-size:16px;margin:0;letter-spacing:-.01em}
h2{font-size:14px;margin:26px 0 10px}
.sub{color:var(--dim);font-size:13px}
main{padding:22px 26px;max-width:1500px}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px;margin-bottom:20px}
.kpi{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:12px 14px}
.kpi .v{font-size:20px;font-weight:600}.kpi .l{color:var(--dim);font-size:12px}
.wrap{overflow-x:auto;border:1px solid var(--line);border-radius:8px;background:var(--card)}
table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums}
th{text-align:left;padding:9px 12px;font-size:11px;text-transform:uppercase;letter-spacing:.05em;color:var(--dim);border-bottom:1px solid var(--line);white-space:nowrap}
td{padding:9px 12px;border-bottom:1px solid var(--line);white-space:nowrap}
tr:last-child td{border-bottom:none}
.num{text-align:right}
.pill{display:inline-block;padding:1px 9px;border-radius:99px;font-size:11px;font-weight:600}
.p-scaffolded{background:rgba(139,147,167,.18);color:var(--dim)}
.p-generated{background:rgba(88,166,255,.16);color:var(--acc)}
.p-built{background:rgba(88,166,255,.16);color:var(--acc)}
.p-blocked{background:rgba(210,153,34,.16);color:var(--warn)}
.p-ready{background:rgba(63,185,80,.16);color:var(--good)}
.p-live{background:rgba(63,185,80,.24);color:var(--good)}
.p-building{background:rgba(88,166,255,.24);color:var(--acc)}
.btn{background:var(--acc);color:#fff;border:none;border-radius:6px;padding:5px 12px;font-size:12px;font-weight:600;cursor:pointer}
.btn:hover{opacity:.9}.btn:disabled{opacity:.4;cursor:default}
.btn--ghost{background:transparent;border:1px solid var(--line);color:var(--tx)}
.note{color:var(--dim);font-size:12px;margin:8px 0 16px;max-width:80ch}
.block{color:var(--bad)}.warnc{color:var(--warn)}
code{background:var(--line);padding:1px 5px;border-radius:4px;font-size:12px}
a{color:var(--acc)}
"""


# ---------------------------------------------------------------- state (from disk)
def score_report(sdir):
    p = os.path.join(sdir, "score-report.json")
    if not os.path.exists(p):
        return None
    try:
        return json.load(open(p, encoding="utf-8"))
    except Exception:
        return None


def site_state(name):
    """Everything about one site, read straight off disk. Never drifts."""
    sdir = os.path.join(SITES, name)
    spec_p = os.path.join(sdir, "site-spec.json")
    st = {"name": name, "stage": "scaffolded", "pages": 0, "built": False,
          "scored": False, "blockers": None, "warnings": None, "tracking": False,
          "trade": "", "metro": "", "domain": ""}
    if not os.path.exists(spec_p):
        st["stage"] = "empty"
        return st
    try:
        spec = json.load(open(spec_p, encoding="utf-8"))
    except Exception:
        return st
    st["trade"] = spec.get("niche", {}).get("plural", "")
    st["metro"] = spec.get("business", {}).get("address", {}).get("city", "")
    st["domain"] = spec.get("business", {}).get("domain", "")
    st["tracking"] = bool(spec.get("business", {}).get("phone", {}).get("trackingNumber"))

    st["pages"] = len(glob.glob(os.path.join(sdir, "content", "pages", "*.json")))
    st["built"] = os.path.exists(os.path.join(sdir, "dist", "index.html"))

    rpt = score_report(sdir)
    if rpt:
        st["scored"] = True
        # the report stores raw findings; derive the counts + the blocking check names
        finds = rpt.get("findings", [])
        blocks = [f for f in finds if (f.get("severity") or f.get("sev")) == "BLOCK"]
        st["blockers"] = len(blocks)
        st["warnings"] = sum(1 for f in finds if (f.get("severity") or f.get("sev")) == "WARN")
        # what's blocking, deduped (usually just the tracking number on a finished site)
        st["blockChecks"] = sorted({f.get("check", "?") for f in blocks})

    # derive the headline stage
    if name in JOBS:
        st["stage"] = "building"
    elif st["scored"] and st["blockers"] == 0:
        st["stage"] = "ready"
    elif st["scored"] and (st["blockers"] or 0) > 0:
        st["stage"] = "blocked"
    elif st["built"]:
        st["stage"] = "built"
    elif st["pages"]:
        st["stage"] = "generated"
    return st


def all_sites():
    if not os.path.isdir(SITES):
        return []
    names = [d for d in sorted(os.listdir(SITES))
             if os.path.isdir(os.path.join(SITES, d)) and not d.startswith(".")]
    return [site_state(n) for n in names]


def board(limit=25):
    p = os.path.join(ROOT, "scout", "out", "cityhunt.json")
    if not os.path.exists(p):
        return []
    try:
        b = json.load(open(p, encoding="utf-8"))
    except Exception:
        return []
    b = [r for r in b if r.get("calls", 0) >= 5]
    b.sort(key=lambda r: -r.get("mo", 0))
    return b[:limit]


# ---------------------------------------------------------------- actions
def _job_log(name):
    d = os.path.join(SITES, name, ".floor")
    os.makedirs(d, exist_ok=True)
    return os.path.join(d, "job.log")


def _run_step(name, log, title, cmd, cwd, env=None, timeout=300):
    """Run one pipeline step, APPENDING its output to the job log. The floor used to
    capture subprocess output and throw it away — so a failed build silently reverted the
    row with no reason. Now every step's stdout/stderr + exit code lands in the log, and
    the UI can tail it. Blind-to-failure was the #1 gap for an unattended bulk run."""
    with open(log, "a", encoding="utf-8") as fh:
        fh.write(f"\n===== {title} =====\n")
    try:
        r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True,
                           env=env, timeout=timeout)
        with open(log, "a", encoding="utf-8") as fh:
            fh.write((r.stdout or "") + (r.stderr or ""))
            fh.write(f"\n[exit {r.returncode}]\n")
        return r.returncode
    except subprocess.TimeoutExpired:
        with open(log, "a", encoding="utf-8") as fh:
            fh.write(f"\n[TIMEOUT after {timeout}s]\n")
        return -1


def run_build(name):
    """Assemble+build via the shared engine, then score. Orchestration only — every step
    is logged so the operator is never blind to a failure."""
    JOBS[name] = "building"
    log = _job_log(name)
    open(log, "w", encoding="utf-8").close()          # fresh log per run
    try:
        rc = _run_step(name, log, "assemble + build",
                       [sys.executable, os.path.join(HERE, "assemble.py"), name, "--build"],
                       cwd=ROOT, timeout=300)
        if rc != 0:
            with open(log, "a", encoding="utf-8") as fh:
                fh.write("\n!! BUILD FAILED — skipping score.\n")
            return
        scorer = os.path.join(ROOT, "engine", "tools", "scorer.py")
        if os.path.exists(scorer):
            env = {**os.environ, "SITEFORGE_SITE": os.path.join(SITES, name)}
            _run_step(name, log, "score (5-gate)",
                      [sys.executable, scorer], cwd=os.path.join(SITES, name),
                      env=env, timeout=180)
    finally:
        JOBS.pop(name, None)


# ---------------------------------------------------------------- render
def stage_pill(st):
    s = st["stage"]
    label = {"building": "building…"}.get(s, s)
    extra = ""
    if s == "blocked":
        extra = f" · {st['blockers']}"
    return f"<span class='pill p-{s}'>{label}{extra}</span>"


def page():
    sites = [s for s in all_sites() if s["stage"] != "empty"]
    ready = sum(1 for s in sites if s["stage"] == "ready")
    blocked = sum(1 for s in sites if s["stage"] == "blocked")
    building = sum(1 for s in sites if s["stage"] == "building")

    rows = []
    for s in sites:
        # blockers cell: the tracking number is the usual lone hard blocker
        if s["scored"]:
            if s["blockers"]:
                checks = s.get("blockChecks", [])
                why = ", ".join(checks[:2]) + ("…" if len(checks) > 2 else "")
                bc = f"<span class='block'>{s['blockers']} block</span> <span class=sub>{why}</span>"
            else:
                bc = "<span class='p-ready pill'>passes</span>"
            if s["warnings"]:
                bc += f" <span class='warnc'>{s['warnings']}w</span>"
        else:
            bc = "<span class=sub>—</span>"
        track = "✓" if s["tracking"] else "<span class=block>needs #</span>"
        busy = s["stage"] == "building"
        rows.append(f"""<tr>
  <td><b>{s['name']}</b></td>
  <td>{stage_pill(s)}</td>
  <td class=num>{s['pages'] or '—'}</td>
  <td>{bc}</td>
  <td>{track}</td>
  <td style="color:var(--dim)">{s['domain'] or '—'}</td>
  <td>
    <button class=btn onclick="act('build','{s['name']}',this)" {'disabled' if busy else ''}>Build + Score</button>
    {'<a class="btn btn--ghost" href="/view/'+s['name']+'" target=_blank>View</a>' if s['built'] else ''}
    <button class="btn btn--ghost" onclick="showlog('{s['name']}')">Log</button>
  </td>
</tr>""")

    brows = []
    have = {s["name"] for s in sites}
    for r in board():
        slug = (r["city"].split(",")[0] + "-" + r["trade"]).lower().replace(" ", "-")
        queued = "in queue" if any(slug in n for n in have) else ""
        brows.append(f"""<tr>
  <td><b>{r['city']}</b></td><td>{r['trade']}</td>
  <td class=num>{r['vol']:,}</td><td class=num>${r['pay']:.0f}</td>
  <td class=num>{r['pRank']:.0%}</td><td class=num>{r['calls']:.1f}</td>
  <td class=num><b>${r['mo']:,.0f}</b></td>
  <td>{queued or "<span class=sub>—</span>"}</td>
</tr>""")

    return f"""
<header><h1>The Factory Floor</h1>
  <span class=sub>build the network — one engine, N sites</span></header>
<main>
  <div class=grid>
    <div class=kpi><div class=v>{len(sites)}</div><div class=l>sites</div></div>
    <div class=kpi><div class=v>{ready}</div><div class=l>ready to ship</div></div>
    <div class=kpi><div class=v>{blocked}</div><div class=l>blocked</div></div>
    <div class=kpi><div class=v>{building}</div><div class=l>building</div></div>
  </div>

  <p class=note>State is read from disk — the files the pipeline writes ARE the truth. "Build + Score"
    assembles the site from the shared <code>engine/</code> and runs the gate. A blocked site cannot be
    forced through: there is no override, by design. The lone blocker on a finished site is almost
    always the tracking number — the one thing that makes a call billable.</p>

  <div class=wrap><table>
    <tr><th>site</th><th>stage</th><th class=num>pages</th><th>gate</th><th>tracking #</th><th>domain</th><th>actions</th></tr>
    {''.join(rows) or '<tr><td colspan=7 class=sub style="padding:20px">No sites yet.</td></tr>'}
  </table></div>

  <h2>The board — measured markets (queue a build)</h2>
  <p class=note>From the scout hunt (<code>scout/out/cityhunt.json</code>), ranked by monthly revenue at the
    floor payout. Building a market is still a deliberate act — scaffold the site, generate its content,
    then it appears above.</p>
  <div class=wrap><table>
    <tr><th>city</th><th>trade</th><th class=num>vol/mo</th><th class=num>$/call</th><th class=num>P(rank)</th>
        <th class=num>calls/mo</th><th class=num>$/mo</th><th>status</th></tr>
    {''.join(brows) or '<tr><td colspan=8 class=sub style="padding:20px">Run scout/cityhunt.py first.</td></tr>'}
  </table></div>
</main>
<script>
async function showlog(site){{
  const r = await fetch('/api/log?site='+encodeURIComponent(site));
  const d = await r.json();
  let m = document.getElementById('logm');
  if(!m){{ m=document.createElement('div'); m.id='logm';
    m.style.cssText='position:fixed;inset:5% 8%;background:#0b0d12;border:1px solid #242833;border-radius:10px;padding:16px;overflow:auto;z-index:99;box-shadow:0 20px 60px rgba(0,0,0,.6)';
    m.onclick=e=>{{if(e.target===m)m.remove()}}; document.body.appendChild(m); }}
  m.innerHTML='<div style="color:#8b93a7;font-size:12px;margin-bottom:8px">'+site+' — last build log '+(d.running?'(running…)':'')+' · click outside to close</div><pre style="white-space:pre-wrap;font:12px ui-monospace,monospace;color:#e6e8ec;margin:0">'+d.log.replace(/</g,'&lt;')+'</pre>';
}}
async function act(kind, site, btn){{
  btn.disabled=true; btn.textContent='working…';
  await fetch('/api/'+kind+'?site='+encodeURIComponent(site), {{method:'POST'}});
  poll();
}}
async function poll(){{
  const r = await fetch('/api/state'); const s = await r.json();
  // simplest: reload when nothing is building, else keep polling
  if (s.building > 0) setTimeout(poll, 1500); else location.reload();
}}
</script>"""


class H(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _send(self, body, ctype="text/html; charset=utf-8", code=200):
        b = body.encode() if isinstance(body, str) else body
        self.send_response(code)
        self.send_header("content-type", ctype)
        self.send_header("content-length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        if self.path.startswith("/api/state"):
            sites = [s for s in all_sites() if s["stage"] != "empty"]
            return self._send(json.dumps({"building": sum(1 for s in sites if s["stage"] == "building"),
                                          "sites": sites}), "application/json")
        if self.path.startswith("/api/log"):
            args = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            name = (args.get("site") or [""])[0]
            log = _job_log(name)
            txt = open(log, encoding="utf-8", errors="replace").read()[-8000:] if os.path.exists(log) else "(no log yet)"
            return self._send(json.dumps({"log": txt, "running": name in JOBS}), "application/json")
        if self.path.startswith("/view/"):
            # Redirect to the site's OWN static server (served from root, so absolute
            # asset paths resolve). This is the fix for the bare-HTML preview.
            name = urllib.parse.unquote(self.path[len("/view/"):]).strip("/")
            port = ensure_preview(name)
            if not port:
                return self._send("not built", code=404)
            self.send_response(302)
            self.send_header("location", f"http://localhost:{port}/")
            self.end_headers()
            return
        html = (f"<!doctype html><html><head><meta charset=utf-8>"
                f"<meta name=viewport content='width=device-width,initial-scale=1'>"
                f"<title>Factory Floor</title><style>{CSS}</style></head><body>{page()}</body></html>")
        self._send(html)

    def do_POST(self):
        q = urllib.parse.urlparse(self.path)
        args = urllib.parse.parse_qs(q.query)
        site = (args.get("site") or [""])[0]
        if q.path == "/api/build" and site and os.path.isdir(os.path.join(SITES, site)):
            # run in a thread so the UI stays responsive; state comes back via /api/state
            threading.Thread(target=run_build, args=(site,), daemon=True).start()
            return self._send(json.dumps({"ok": True}), "application/json")
        self._send(json.dumps({"ok": False}), "application/json", 400)


if __name__ == "__main__":
    socketserver.ThreadingTCPServer.allow_reuse_address = True
    with socketserver.ThreadingTCPServer(("127.0.0.1", PORT), H) as s:
        print(f"  THE FACTORY FLOOR  ->  http://localhost:{PORT}")
        print("  ctrl-c to stop")
        s.serve_forever()
