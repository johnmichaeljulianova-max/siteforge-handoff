#!/usr/bin/env python
"""
PIPELINE UI — an n8n-style map of the SiteForge generation pipeline.

    python tools/pipeline.py          # serve on http://localhost:8011

Shows every stage as a node in a flow: what it does, when it runs (once / per-page /
per-image), the command behind it, and — for the prompt-bearing stages — the actual prompt.
The writer CAGE rules, the photo GUARD, and every photo prompt are EDITABLE here: a save
writes an override to prompts/overrides.json, which generate.py / genimages.py read on their
next run (falling back to the in-code default). Reset removes the override.

Stdlib only (same pattern as tools/floor.py). No build step, no framework.
"""
import http.server, socketserver, json, os, sys, io

if __name__ == "__main__":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)                       # prompt_store
sys.path.insert(0, HERE)                       # genimages
sys.path.insert(0, os.path.join(ROOT, "engine", "tools"))  # generate / ledger

import prompt_store

# --- pull the in-code DEFAULT prompts from the scripts (fail-safe if a script won't import)
try:
    import genimages as gi
    GUARD_DEFAULT = gi.GUARD
    MANIFESTS = gi.MANIFESTS
    norm = gi.norm
    IMAGEPLAN_DEFAULT = gi.IMAGEPLAN_RULES
except Exception as e:
    GUARD_DEFAULT, MANIFESTS, norm = f"(could not load genimages: {e})", {}, lambda x: x
    IMAGEPLAN_DEFAULT = f"(could not load genimages: {e})"
try:
    import generate as gen
    CAGE_DEFAULT = gen.CAGE_STYLE
except Exception as e:
    CAGE_DEFAULT = f"(could not load generate: {e})"


def _prompt_entry(key, label, default):
    ov = prompt_store.load().get(key)
    overridden = isinstance(ov, str) and ov.strip() != ""
    return {"key": key, "label": label, "default": default,
            "current": ov if overridden else default, "overridden": overridden}


def photo_prompts():
    """Per-trade photo prompts, grouped for the Photos node's trade selector."""
    out = {}
    for trade, man in MANIFESTS.items():
        rows = []
        for name, entry in man.items():
            e = norm(entry)
            tag = e.get("slot") and f"{e['slot']} → {e.get('page','')}" or e.get("intent", "")
            rows.append(_prompt_entry(f"photo:{trade}:{name}", f"{name}  ({tag})", e["prompt"]))
        out[trade] = rows
    return out


def pipeline_data():
    """The node graph. Each node: id, label, when (fan-out), command, description, and any
    editable prompts. Grouped into phases for the map."""
    phases = [
        {"name": "Setup", "nodes": [
            {"id": "scaffold", "label": "Scaffold site", "when": "once",
             "cmd": "site-spec.json  (from The Scout / manual)",
             "desc": "The site contract: licensed-operator identity, monetization model, legal entity, services, cities, direct phone, and optional exact credential records. Portfolio license coverage and capital authorization come from factory-policy.json."},
            {"id": "facts", "label": "Fact ledger", "when": "once",
             "cmd": "engine/tools/ledger.py validate",
             "desc": "Per-trade niche facts + per-city Census facts, each cited. The ONLY things a writer is allowed to state. Amortized across sites in the same city."},
        ]},
        {"name": "Content  (per page)", "nodes": [
            {"id": "cage", "label": "Build the cage", "when": "per-page",
             "cmd": "engine/tools/generate.py brief <slug>",
             "desc": "Assembles allowed facts, the structured operating model, editable writer style, and immutable fact/claim rules. Style cannot remove the invariants.",
             "prompts": [_prompt_entry("cage:style", "Writer style (immutable grounding and license rules are appended in code)", CAGE_DEFAULT)]},
            {"id": "write", "label": "Writer (subagent)", "when": "per-page",
             "cmd": "Claude subagent reads the cage → writes page JSON",
             "desc": "A Claude subagent writes the page inside the cage. Its prompt IS the cage above (facts + rules). It fails closed: no fact → write less."},
            {"id": "accept", "label": "Oracle gate", "when": "per-page",
             "cmd": "engine/tools/generate.py accept <slug> <json>",
             "desc": "BLOCKS install unless every number/proper noun traces to a fact and claims match the site operating model. Licensed operators may describe fact-listed work; referral sites may not."},
        ]},
        {"name": "Media", "nodes": [
            {"id": "charts", "label": "Ledger charts", "when": "once",
             "cmd": "engine/tools/images.py",
             "desc": "Honest SVG charts drawn from the ledger (housing-age, water-hardness, cooling-load). Trade-aware, fail-closed. No prompt — deterministic from facts."},
            {"id": "planimages", "label": "Plan images (image director)", "when": "per-trade",
             "cmd": "tools/genimages.py plan <site>  →  planner subagent  →  accept-manifest",
             "desc": "The meta-step: instead of hand-writing image prompts per niche, a planner subagent reads THIS prompt + the site's services and WRITES the image manifest (one hero per service + supporting shots + the generation prompt for each). Honesty-gated, saved to prompts/manifests/<trade>.json, then the Photo node generates from it. Edit THIS to change how every niche's photo set is designed.",
             "prompts": [_prompt_entry("imageplan:rules", "Image-director rules (the prompt that WRITES the per-niche image prompts)", IMAGEPLAN_DEFAULT)]},
            {"id": "photos", "label": "Photo generation", "when": "per-image",
             "cmd": "tools/genimages.py <site>",
             "desc": "Photorealistic equipment/scene photos via Codex, with per-site variation. Equipment ONLY — never a person as staff or a job as ours (16 CFR 465). Lands in _review/.",
             "prompts": [_prompt_entry("photo:style", "Optional photo art direction; immutable honesty guard is always appended", "")],
             "photoTrades": photo_prompts()},
            {"id": "review", "label": "Review gate", "when": "manual",
             "cmd": "look at sites/<site>/_review/",
             "desc": "A human/agent LOOKS at every generated image and deletes duds (mangled geometry, stray text, a person) BEFORE anything is wired. Nothing ships unlooked-at."},
            {"id": "wire", "label": "Wire photos", "when": "once",
             "cmd": "tools/genimages.py <site> --wire",
             "desc": "Places reviewed photos: move to public/img, set per-page spec.heroImages, inject figures, re-run the accept oracle. Idempotent."},
        ]},
        {"name": "Build & Ship", "nodes": [
            {"id": "build", "label": "Assemble + build", "when": "once",
             "cmd": "tools/assemble.py <site> --build",
             "desc": "Lays the site's data onto the shared engine, runs Astro build → sites/<site>/dist, strips the data back out. One engine, data-only sites."},
            {"id": "score", "label": "Scorer (5 gates)", "when": "once",
             "cmd": "engine/tools/scorer.py",
             "desc": "Gates the build on the BUILT html: COMPLIANCE, INTEGRITY (anti-doorway), SEO, GROUNDING, CONVERSION. Any BLOCK = the site cannot ship. Evidence-backed checks only."},
            {"id": "deploy", "label": "Deploy", "when": "once",
             "cmd": "(Cloudflare Pages — not built yet)",
             "desc": "Publish dist + the lead-form function, point the domain. The remaining ship-side work."},
        ]},
    ]
    return {"phases": phases}


PAGE = r"""<!doctype html><html><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>SiteForge — Pipeline</title>
<style>
  :root{--bg:#0d1117;--card:#161b22;--line:#30363d;--ink:#e6edf3;--mut:#8b949e;--acc:#58a6ff;--ok:#3fb950;--warn:#d29922;}
  *{box-sizing:border-box} body{margin:0;background:var(--bg);color:var(--ink);font:14px/1.5 system-ui,sans-serif;display:flex;height:100vh;overflow:hidden}
  h1{font-size:15px;margin:0} h2{font-size:12px;text-transform:uppercase;letter-spacing:.08em;color:var(--mut);margin:22px 0 8px}
  #map{width:420px;min-width:420px;border-right:1px solid var(--line);overflow:auto;padding:16px}
  .top{display:flex;align-items:center;justify-content:space-between;margin-bottom:6px}
  .phase{position:relative;padding-left:18px}
  .phase:before{content:"";position:absolute;left:6px;top:4px;bottom:-8px;width:2px;background:var(--line)}
  .node{position:relative;background:var(--card);border:1px solid var(--line);border-radius:9px;padding:10px 12px;margin:8px 0;cursor:pointer;transition:.12s}
  .node:hover{border-color:var(--acc)} .node.sel{border-color:var(--acc);box-shadow:0 0 0 1px var(--acc)}
  .node:before{content:"";position:absolute;left:-12px;top:20px;width:10px;height:2px;background:var(--line)}
  .node .l{font-weight:600;display:flex;align-items:center;gap:8px}
  .badge{font-size:10px;padding:1px 7px;border-radius:20px;border:1px solid var(--line);color:var(--mut)}
  .badge.pp{color:var(--acc);border-color:var(--acc)} .badge.pi{color:var(--warn);border-color:var(--warn)}
  .node .c{color:var(--mut);font:11px/1.4 ui-monospace,monospace;margin-top:4px;word-break:break-all}
  .dot{width:7px;height:7px;border-radius:50%;background:var(--warn);display:inline-block;margin-left:auto}
  #panel{flex:1;overflow:auto;padding:24px 28px}
  .empty{color:var(--mut);margin-top:40px;text-align:center}
  .cmd{background:#0b0f14;border:1px solid var(--line);border-radius:7px;padding:8px 11px;font:12px ui-monospace,monospace;color:var(--acc);margin:10px 0}
  .desc{color:var(--ink);margin:6px 0 14px}
  .pr{border:1px solid var(--line);border-radius:9px;margin:14px 0;overflow:hidden}
  .pr .h{background:var(--card);padding:9px 12px;display:flex;align-items:center;gap:10px;font-weight:600}
  .pr textarea{width:100%;border:0;background:#0b0f14;color:var(--ink);font:12px/1.5 ui-monospace,monospace;padding:12px;resize:vertical;min-height:150px;display:block}
  .pr .a{display:flex;gap:8px;padding:9px 12px;background:var(--card);border-top:1px solid var(--line)}
  button{font:13px system-ui;padding:6px 13px;border-radius:7px;border:1px solid var(--line);background:#21262d;color:var(--ink);cursor:pointer}
  button.p{background:var(--acc);border-color:var(--acc);color:#04101f;font-weight:600}
  button:disabled{opacity:.5;cursor:default}
  .pill{font-size:10px;padding:1px 8px;border-radius:20px;background:var(--warn);color:#04101f;font-weight:700}
  select{background:#21262d;color:var(--ink);border:1px solid var(--line);border-radius:6px;padding:5px 8px;font:13px system-ui;margin:6px 0 2px}
  .note{color:var(--mut);font-size:12px;margin-top:2px}
  .saved{color:var(--ok);font-size:12px;align-self:center}
</style></head><body>
<div id="map"><div class="top"><h1>⚙️  SiteForge Pipeline</h1></div>
  <div class="note">Click a stage. Prompts save to prompts/overrides.json and steer the next run.</div>
  <div id="phases"></div></div>
<div id="panel"><div class="empty">Select a stage on the left to see its prompt(s) and command.</div></div>
<script>
let DATA=null, SEL=null;
async function load(){ DATA=await (await fetch('/api/pipeline')).json(); renderMap(); }
function badge(w){ if(w==='per-page')return '<span class="badge pp">per page</span>';
  if(w==='per-image')return '<span class="badge pi">per image</span>';
  if(w==='per-trade')return '<span class="badge pp">per trade</span>';
  if(w==='manual')return '<span class="badge">manual</span>'; return '<span class="badge">once</span>'; }
function renderMap(){
  const host=document.getElementById('phases'); host.innerHTML='';
  DATA.phases.forEach(ph=>{
    const h=document.createElement('h2'); h.textContent=ph.name; host.appendChild(h);
    const box=document.createElement('div'); box.className='phase';
    ph.nodes.forEach(n=>{
      const overr=(n.prompts||[]).some(p=>p.overridden)||Object.values(n.photoTrades||{}).flat().some(p=>p.overridden);
      const d=document.createElement('div'); d.className='node'; d.dataset.id=n.id;
      d.innerHTML='<div class="l">'+n.label+badge(n.when)+(overr?'<span class="dot" title="has an edited prompt"></span>':'')+'</div><div class="c">'+n.cmd+'</div>';
      d.onclick=()=>{ SEL=n.id; document.querySelectorAll('.node').forEach(x=>x.classList.remove('sel')); d.classList.add('sel'); renderPanel(n); };
      box.appendChild(d);
    });
    host.appendChild(box);
  });
}
function editor(p){
  const wrap=document.createElement('div'); wrap.className='pr';
  wrap.innerHTML='<div class="h">'+p.label+(p.overridden?' <span class="pill">edited</span>':'')+'</div>';
  const ta=document.createElement('textarea'); ta.value=p.current; wrap.appendChild(ta);
  const a=document.createElement('div'); a.className='a';
  const save=document.createElement('button'); save.className='p'; save.textContent='Save';
  const reset=document.createElement('button'); reset.textContent='Reset to default'; reset.disabled=!p.overridden;
  const msg=document.createElement('span'); msg.className='saved';
  save.onclick=async()=>{ await fetch('/api/prompt',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({key:p.key,value:ta.value})});
    msg.textContent='saved ✓'; await load(); reselect(); };
  reset.onclick=async()=>{ await fetch('/api/reset',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({key:p.key})});
    msg.textContent='reset ✓'; await load(); reselect(); };
  a.appendChild(save); a.appendChild(reset); a.appendChild(msg); wrap.appendChild(a);
  return wrap;
}
function reselect(){ const n=DATA.phases.flatMap(p=>p.nodes).find(x=>x.id===SEL); if(n){document.querySelector('.node[data-id="'+SEL+'"]').classList.add('sel'); renderPanel(n);} }
function renderPanel(n){
  const el=document.getElementById('panel'); el.innerHTML='';
  const t=document.createElement('h1'); t.innerHTML=n.label+' '+badge(n.when); el.appendChild(t);
  const c=document.createElement('div'); c.className='cmd'; c.textContent=n.cmd; el.appendChild(c);
  const d=document.createElement('div'); d.className='desc'; d.textContent=n.desc; el.appendChild(d);
  (n.prompts||[]).forEach(p=>el.appendChild(editor(p)));
  if(n.photoTrades){
    const trades=Object.keys(n.photoTrades); if(trades.length){
      const lab=document.createElement('div'); lab.className='note'; lab.textContent='Per-image prompts — pick a trade:'; el.appendChild(lab);
      const sel=document.createElement('select'); trades.forEach(t=>{const o=document.createElement('option');o.value=t;o.textContent=t;sel.appendChild(o);}); el.appendChild(sel);
      const holder=document.createElement('div'); el.appendChild(holder);
      const draw=()=>{ holder.innerHTML=''; n.photoTrades[sel.value].forEach(p=>holder.appendChild(editor(p))); };
      sel.onchange=draw; draw();
    }
  }
  if(!(n.prompts||[]).length && !n.photoTrades){ const p=document.createElement('div'); p.className='note'; p.textContent='No editable prompt — this stage is deterministic (code/gates), not a prompt.'; el.appendChild(p); }
}
load();
</script></body></html>"""


class H(http.server.BaseHTTPRequestHandler):
    def _send(self, code, body, ctype="application/json"):
        b = body.encode("utf-8") if isinstance(body, str) else body
        self.send_response(code); self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)

    def do_GET(self):
        if self.path == "/" or self.path.startswith("/index"):
            self._send(200, PAGE, "text/html; charset=utf-8")
        elif self.path == "/api/pipeline":
            self._send(200, json.dumps(pipeline_data()))
        else:
            self._send(404, "{}")

    def do_POST(self):
        n = int(self.headers.get("Content-Length", 0))
        data = json.loads(self.rfile.read(n) or "{}")
        if self.path == "/api/prompt":
            prompt_store.set_(data["key"], data.get("value", ""))
            self._send(200, json.dumps({"ok": True}))
        elif self.path == "/api/reset":
            prompt_store.reset(data["key"])
            self._send(200, json.dumps({"ok": True}))
        else:
            self._send(404, "{}")

    def log_message(self, *a):
        pass


def main():
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8011
    with socketserver.TCPServer(("127.0.0.1", port), H) as srv:
        print(f"  Pipeline UI  ->  http://localhost:{port}")
        print("  Ctrl-C to stop.")
        try:
            srv.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
