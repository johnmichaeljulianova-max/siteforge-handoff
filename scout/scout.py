#!/usr/bin/env python
"""
THE SCOUT — runs all four gates and emits a VERDICT, not a score.

    python scout/scout.py <opportunity-input.json>

Four gates. ALL must pass. Any failure is fatal and names itself in a sentence
you can go and verify with your own eyes:

    GATE 1  BUYER     someone to sell the call to?            -> else it earns $0
    GATE 2  WINNABLE  can a zero-link site take a top slot?   -> the gate NH didn't have
    GATE 3  VALUABLE  does the money work?                    -> EV range, gated on the low end
    GATE 4  TRUTHFUL  can we say anything true about it?      -> else it IS a doorway page

Output: opportunity.json -> straight into SiteForge's page-plan stage.
"""
import json, os, sys, io

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from serp import assess as gate_winnable          # noqa: E402
from gates import gate_buyer, gate_valuable, gate_truthful   # noqa: E402

BAR = "=" * 84


def run(inp):
    niche, city = inp["niche"], inp["city"]
    buyers = inp.get("buyers", [])
    serp = inp["serp"]
    features = serp.get("features", {})

    # --- GATE 1: BUYER (cheapest first -- without it nothing else matters) ---
    g1 = gate_buyer(niche, city, buyers)

    # --- GATE 2: WINNABLE ---
    g2 = gate_winnable(serp, niche)

    # --- GATE 3: VALUABLE (uses the position Gate 2 says we can actually reach) ---
    pos = g2.get("bestPosition") or 10
    g3 = gate_valuable(inp["volume"], inp.get("cpc"), pos, features,
                       g1["payout"] or inp.get("payoutPerCall", 40))

    # --- GATE 4: TRUTHFUL ---
    g4 = gate_truthful(city, inp.get("factProbe", {}))

    gates = {"buyer": g1, "winnable": g2, "valuable": g3, "truthful": g4}
    failed = [k for k, v in gates.items() if not v["pass"]]
    verdict = "GO" if not failed else "NO-GO"

    return {
        "niche": niche, "city": city, "keyword": serp.get("keyword"),
        "verdict": verdict, "failedGates": failed,
        "gates": {k: {kk: vv for kk, vv in v.items() if kk != "rows"} for k, v in gates.items()},
        # what SiteForge needs if this is a GO
        "build": None if failed else {
            "payoutPerCall": g1["payout"],
            "expectedMonthly": [g3["evLow"], g3["evHigh"]],
            "targetPosition": pos,
            "keywords": inp.get("keywords", [serp.get("keyword")]),
        },
    }


def report(v):
    icon = {True: "PASS", False: "FAIL"}
    print(BAR)
    print(f"  SCOUT — {v['niche']} / {v['city']}    \"{v['keyword']}\"")
    print(BAR)
    for name, key in [("1  BUYER    ", "buyer"), ("2  WINNABLE ", "winnable"),
                      ("3  VALUABLE ", "valuable"), ("4  TRUTHFUL ", "truthful")]:
        g = v["gates"][key]
        print(f"  GATE {name} {icon[g['pass']]}")
        for line in _wrap(g["why"], 76):
            print(f"        {line}")
        print()
    print(BAR)
    if v["verdict"] == "GO":
        b = v["build"]
        print(f"  VERDICT: GO")
        print(f"  Expected ${b['expectedMonthly'][0]}-${b['expectedMonthly'][1]}/mo at position "
              f"#{b['targetPosition']}, ${b['payoutPerCall']}/call.")
    else:
        print(f"  VERDICT: NO-GO   (failed: {', '.join(v['failedGates'])})")
        print(f"  Do not build. The reason above is checkable -- go look at the SERP.")
    print(BAR)


def _wrap(s, w):
    out, line = [], ""
    for word in s.split():
        if len(line) + len(word) + 1 > w:
            out.append(line); line = word
        else:
            line = (line + " " + word).strip()
    if line:
        out.append(line)
    return out


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__); sys.exit(1)
    inp = json.load(open(sys.argv[1], encoding="utf-8"))
    v = run(inp)
    report(v)
    out = os.path.join(HERE, "out", f"{inp['city'].split(',')[0].lower().replace(' ', '-')}-{inp['niche'].replace(' ', '-')}.json")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    json.dump(v, open(out, "w", encoding="utf-8"), indent=2, ensure_ascii=False)
    print(f"\n  -> {os.path.relpath(out, os.path.dirname(HERE))}")
    sys.exit(0 if v["verdict"] == "GO" else 1)
