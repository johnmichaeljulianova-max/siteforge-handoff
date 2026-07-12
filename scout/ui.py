#!/usr/bin/env python
"""
THE SCOUT — a local UI.

    python scout/ui.py          -> http://localhost:8099

Stdlib only. No pip, no build step, no framework.

WHAT IT SHOWS, AND WHY IT SHOWS IT THAT WAY
-------------------------------------------
Every number on this page carries WHERE IT CAME FROM, because the whole history of this
project is numbers that looked fine and weren't:

    MEASURED   a real API said so          (SERP, volume, authority)
    SOURCED    a network published it      (Service Direct's own data)
    ASSUMED    we picked it                (CTR, visitor->call -- the 8.6x spread)

The board is ranked on the FLOOR payout, never the ceiling. Pricing off the top of a
range is the single mistake this project has made three separate times (eLocal's $390
advertiser ceiling, my $81 bid-scaled Phoenix estimate, the $50 Reddit median that was
really HVAC technician overtime pay).

VARIANCE IS SHOWN, NOT HIDDEN. A market earning $2,176/mo on 2.7 calls is not the same
asset as one earning $1,023/mo on 23.6 calls. A bad month in the first one is $0.
"""
import http.server, json, os, socketserver, sys, urllib.parse, io, threading, subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
ROOT = os.path.dirname(HERE)
PORT = 8100

CSS = """
:root{--bg:#0f1115;--card:#171a21;--line:#242833;--tx:#e6e8ec;--dim:#8b93a7;
--good:#3fb950;--warn:#d29922;--bad:#f85149;--acc:#58a6ff}
@media(prefers-color-scheme:light){:root{--bg:#f6f7f9;--card:#fff;--line:#e3e6ea;
--tx:#1b1f27;--dim:#6b7280;--acc:#0969da}}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--tx);font:14px/1.5 ui-sans-serif,system-ui,-apple-system,Segoe UI,Roboto,sans-serif}
header{padding:20px 28px;border-bottom:1px solid var(--line);display:flex;align-items:baseline;gap:16px;flex-wrap:wrap}
h1{font-size:17px;margin:0;letter-spacing:-.01em}
.sub{color:var(--dim);font-size:13px}
main{padding:24px 28px;max-width:1400px}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:12px;margin-bottom:22px}
.kpi{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:14px 16px}
.kpi .v{font-size:22px;font-weight:600;letter-spacing:-.02em}
.kpi .l{color:var(--dim);font-size:12px;margin-top:2px}
.wrap{overflow-x:auto;border:1px solid var(--line);border-radius:8px;background:var(--card)}
table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums}
th{text-align:left;padding:10px 12px;font-size:11px;text-transform:uppercase;letter-spacing:.05em;
color:var(--dim);border-bottom:1px solid var(--line);white-space:nowrap;font-weight:600}
td{padding:10px 12px;border-bottom:1px solid var(--line);white-space:nowrap}
tr:last-child td{border-bottom:none}
tr.row:hover{background:rgba(88,166,255,.06);cursor:pointer}
.num{text-align:right}
.tag{display:inline-block;padding:1px 7px;border-radius:99px;font-size:11px;font-weight:600}
.t-measured{background:rgba(63,185,80,.15);color:var(--good)}
.t-sourced{background:rgba(88,166,255,.15);color:var(--acc)}
.t-assumed{background:rgba(210,153,34,.15);color:var(--warn)}
.t-thin{background:rgba(248,81,73,.15);color:var(--bad)}
.note{color:var(--dim);font-size:12px;margin:8px 0 18px;max-width:74ch}
h2{font-size:14px;margin:26px 0 10px;letter-spacing:-.01em}
.detail{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:16px;margin-top:8px;display:none}
.detail.open{display:block}
.detail table{font-size:13px}
.bar{height:4px;background:var(--line);border-radius:2px;overflow:hidden;width:70px;display:inline-block;vertical-align:middle}
.bar>i{display:block;height:100%;background:var(--acc)}
code{background:var(--line);padding:1px 5px;border-radius:4px;font-size:12px}
"""


REQUIRED = ("metro", "trade", "vol", "payLo", "calls", "lo", "hi", "roi", "pages")


def board():
    """Only the ALL-TRADES board has a `trade` key. The earlier restoration-only run has a
    different shape -- reading it blew up the page. Validate the schema instead of trusting
    the filename, and skip any record that does not carry every field the table renders."""
    for f in ("final-all.json", "final.json"):
        p = os.path.join(HERE, "out", f)
        if not os.path.exists(p):
            continue
        try:
            raw = json.load(open(p, encoding="utf-8"))
        except Exception:
            continue
        ok = [r for r in raw if isinstance(r, dict) and all(k in r for k in REQUIRED)]
        if ok:
            return ok, f
    return [], None


def money(x):
    return f"${x:,.0f}"


def page():
    b, src = board()
    if not b:
        return ("<main><h1>No board yet.</h1><p class=note>Run "
                "<code>python scout/final.py</code> first.</p></main>")

    solid = [r for r in b if not r.get("thin")]
    thin  = [r for r in b if r.get("thin")]
    total_lo = sum(r["lo"] for r in solid)
    metros = len({r["metro"] for r in b})
    trades = len({r["trade"] for r in b})

    rows = []
    for i, r in enumerate(solid):
        # variance: calls/mo is the thing that decides whether a bad month is $0
        cm = r["calls"]
        vtag = ("<span class='tag t-thin'>1/mo</span>" if cm < 1.5 else
                "<span class='tag t-assumed'>low</span>" if cm < 5 else
                "<span class='tag t-measured'>steady</span>")
        pgs = "".join(
            f"<tr><td>{p['kw']}</td><td class=num>{p['vol']:,}</td>"
            f"<td class=num>{p['pRank']:.0%}</td><td>{p['grade']}</td></tr>"
            for p in r["pages"])
        rows.append(f"""
<tr class=row onclick="var d=document.getElementById('d{i}');d.classList.toggle('open')">
  <td class=num>{i+1}</td>
  <td><b>{r['metro']}</b></td>
  <td>{r['trade']}</td>
  <td class=num>{r['vol']:,}</td>
  <td class=num>${r['payLo']}</td>
  <td class=num>{cm:.1f}</td>
  <td>{vtag}</td>
  <td class=num><b>{money(r['lo'])}</b> <span style="color:var(--dim)">–{money(r['hi'])}</span></td>
  <td class=num>{r['roi']:.0f}x</td>
</tr>
<tr><td colspan=9 style="padding:0;border:none">
  <div class=detail id=d{i}>
    <b>{r['metro']} · {r['trade']}</b>
    <p class=note style="margin:6px 0 12px">
      Payout <b>${r['payLo']}–${r['payHi']}/call</b> <span class='tag t-sourced'>SOURCED</span>
      — Service Direct's own per-zip advertiser bids × the spread solved from their two
      published plumbing numbers. Ranked on the <b>floor</b>.
      Volume &amp; P(rank) <span class='tag t-measured'>MEASURED</span>.
      CTR 15% and visitor→call 10% <span class='tag t-assumed'>ASSUMED</span> — the 8.6x
      spread only a live site collapses.
    </p>
    <table><tr><th>page</th><th class=num>vol/mo</th><th class=num>P(rank)</th><th>grade</th></tr>{pgs}</table>
  </div>
</td></tr>""")

    thin_rows = "".join(
        f"<tr><td>{r['metro']}</td><td>{r['trade']}</td><td class=num>${r['payLo']}</td>"
        f"<td class=num>{r['calls']:.1f}</td><td class=num>{money(r['lo'])}</td></tr>"
        for r in thin[:10])

    return f"""
<header>
  <h1>The Scout</h1>
  <span class=sub>every trade × every metro where Service Direct has a live advertiser</span>
</header>
<main>
  <div class=grid>
    <div class=kpi><div class=v>{len(b)}</div><div class=l>viable markets</div></div>
    <div class=kpi><div class=v>{metros}</div><div class=l>metros</div></div>
    <div class=kpi><div class=v>{trades}</div><div class=l>trades</div></div>
    <div class=kpi><div class=v>{money(solid[0]['lo']) if solid else '—'}</div><div class=l>best · monthly, floor payout</div></div>
  </div>

  <p class=note>
    Ranked on the <b>floor</b> payout, never the ceiling. Pricing off the top of a range is
    the mistake this project made three separate times — eLocal's $390 (an <i>advertiser</i>
    bid), my $81 bid-scaled Phoenix estimate, and a $50 Reddit median that was really HVAC
    technician overtime pay. <b>Calls/mo is the variance column</b>: a market earning
    $2,176/mo on 2.7 calls is not the same asset as one earning $1,023/mo on 23.6 calls.
    A bad month in the first is <b>$0</b>.
  </p>

  <div class=wrap><table>
    <tr><th>#</th><th>metro</th><th>trade</th><th class=num>vol/mo</th><th class=num>$/call</th>
        <th class=num>calls/mo</th><th>variance</th><th class=num>$/mo (floor–top)</th><th class=num>24mo ROI</th></tr>
    {''.join(rows)}
  </table></div>

  <h2>Too thin to trust — under ~1 billable call a month</h2>
  <p class=note>High expected value, but a bad month is literally zero. A 58x ROI on one
     call a month is a lottery ticket, not a business.</p>
  <div class=wrap><table>
    <tr><th>metro</th><th>trade</th><th class=num>$/call</th><th class=num>calls/mo</th><th class=num>$/mo</th></tr>
    {thin_rows}
  </table></div>

  <p class=note style="margin-top:22px">
    Source: <code>scout/out/{src}</code>. Buyer gate from Service Direct's per-zip advertiser
    data — <b>a metro/trade absent from it earns $0 at any ranking</b>, which is what killed
    Milwaukee plumbing.
  </p>
</main>"""


class H(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        if self.path.startswith("/api/board"):
            b, _ = board()
            body = json.dumps(b).encode()
            self.send_response(200)
            self.send_header("content-type", "application/json")
            self.send_header("content-length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        html = (f"<!doctype html><html><head><meta charset=utf-8>"
                f"<meta name=viewport content='width=device-width,initial-scale=1'>"
                f"<title>The Scout</title><style>{CSS}</style></head><body>{page()}</body></html>")
        body = html.encode()
        self.send_response(200)
        self.send_header("content-type", "text/html; charset=utf-8")
        self.send_header("content-length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


if __name__ == "__main__":
    socketserver.TCPServer.allow_reuse_address = True
    with socketserver.TCPServer(("127.0.0.1", PORT), H) as s:
        print(f"  THE SCOUT  ->  http://localhost:{PORT}")
        print("  ctrl-c to stop")
        s.serve_forever()
