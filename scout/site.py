#!/usr/bin/env python
"""
SCOUT — SITE MODE.  The unit of decision is a SITE, not a keyword.

Running the four gates on ONE keyword taught us something the tool was built to find:
"drain cleaning sturtevant" is a total walkover (8 of 10 page-one results are
programmatic spam, all three top slots displaceable) -- and it is worth $8-24/month.
A single small town is not a business.

The BUSINESS is the aggregation: one site, one metro, N towns x M services.
So the gates run PER PAGE, and the money is judged on the PORTFOLIO.

  PER PAGE : buyer, winnable, truthful   -> a page that fails these is DROPPED
  PER SITE : valuable                    -> the SUM of surviving pages must clear cost

    python scout/site.py <site-input.json>
"""
import json, os, sys, io

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from serp import assess as gate_winnable
from gates import gate_buyer, gate_valuable, gate_truthful

BAR = "=" * 86
SITE_COST_MONTHLY = 60          # domain + hosting + amortised build/maintenance
SITE_MIN_MARGIN   = 2.0         # the site must earn >= 2x its cost to be worth the risk


def run_site(inp):
    niche = inp["niche"]
    buyers = inp.get("buyers", [])
    pages, dropped = [], []

    for t in inp["targets"]:
        city, serp = t["city"], t["serp"]
        g1 = gate_buyer(niche, city, buyers)
        g2 = gate_winnable(serp, niche)
        g4 = gate_truthful(city, t.get("factProbe", {}))

        # A page must pass buyer + winnable + truthful to EXIST at all.
        hard = {"buyer": g1, "winnable": g2, "truthful": g4}
        fails = [k for k, v in hard.items() if not v["pass"]]
        if fails:
            dropped.append({"city": city, "keyword": serp.get("keyword"),
                            "failed": fails, "why": hard[fails[0]]["why"]})
            continue

        pos = g2["bestPosition"] or 10
        g3 = gate_valuable(t["volume"], t.get("cpc"), pos, serp.get("features", {}),
                           g1["payout"], build_cost_monthly=0)   # cost is judged at SITE level
        pages.append({"city": city, "keyword": serp.get("keyword"),
                      "keywords": t.get("keywords", [serp.get("keyword")]), "volume": t["volume"],
                      "position": pos, "evLow": g3["evLow"], "evHigh": g3["evHigh"],
                      "beatableSlots": g2["beatableSlots"], "truthScore": g4["truthScore"],
                      "payout": g1["payout"]})

    ev_lo = sum(p["evLow"] for p in pages)
    ev_hi = sum(p["evHigh"] for p in pages)
    viable = ev_lo >= SITE_COST_MONTHLY * SITE_MIN_MARGIN and len(pages) >= 2

    return {"niche": niche, "metro": inp.get("metro"), "pages": pages, "dropped": dropped,
            "evLow": ev_lo, "evHigh": ev_hi, "cost": SITE_COST_MONTHLY,
            "verdict": "GO" if viable else "NO-GO",
            "why": (f"{len(pages)} viable pages, ${ev_lo}-${ev_hi}/mo vs ${SITE_COST_MONTHLY}/mo cost "
                    f"({ev_lo / SITE_COST_MONTHLY:.1f}x)." if viable else
                    f"{len(pages)} viable pages earn only ${ev_lo}-${ev_hi}/mo against a "
                    f"${SITE_COST_MONTHLY}/mo cost. Needs {SITE_MIN_MARGIN:g}x to be worth the risk. "
                    f"Add more towns/services, or pick a metro with more demand.")}


def report(v):
    print(BAR)
    print(f"  SCOUT — SITE MODE:  {v['niche']} / {v['metro']}")
    print(BAR)
    print(f"  {'CITY':18s} {'VOL':>5s} {'POS':>4s} {'SLOTS':>6s} {'TRUTH':>6s} {'$/MO (low-high)':>18s}")
    print("  " + "-" * 66)
    for p in v["pages"]:
        print(f"  {p['city']:18s} {p['volume']:>5d} {'#'+str(p['position']):>4s} "
              f"{p['beatableSlots']:>6g} {p['truthScore']:>6d} "
              f"{'$' + str(p['evLow']) + '-$' + str(p['evHigh']):>18s}")
    if v["dropped"]:
        print()
        print("  DROPPED (a page that fails buyer/winnable/truthful does not get built):")
        for d in v["dropped"]:
            print(f"    X {d['city']:16s} failed: {', '.join(d['failed'])}")
            print(f"      {d['why'][:88]}")
    print("  " + "-" * 66)
    print(f"  {'SITE TOTAL':18s} {'':>5s} {'':>4s} {'':>6s} {'':>6s} "
          f"{'$' + str(v['evLow']) + '-$' + str(v['evHigh']):>18s}   vs ${v['cost']}/mo cost")
    print()
    print(BAR)
    print(f"  VERDICT: {v['verdict']}")
    print(f"  {v['why']}")
    print(BAR)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__); sys.exit(1)
    inp = json.load(open(sys.argv[1], encoding="utf-8"))
    v = run_site(inp)
    report(v)
    os.makedirs(os.path.join(HERE, "out"), exist_ok=True)
    key = ((v["metro"] or "x").split(",")[0] + "-" + v["niche"]).lower().replace(" ", "-")
    out = os.path.join(HERE, "out", "site-" + key + ".json")
    json.dump(v, open(out, "w", encoding="utf-8"), indent=2, ensure_ascii=False)
    print(f"\n  -> {os.path.relpath(out, os.path.dirname(HERE))}")
    sys.exit(0 if v["verdict"] == "GO" else 1)
