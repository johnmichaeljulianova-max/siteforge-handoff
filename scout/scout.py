#!/usr/bin/env python
"""THE SCOUT: hard truth/routing gates plus advisory or required economics."""
import json, os, sys, io
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, ROOT)
from serp import assess as gate_winnable
from gates import gate_buyer, gate_valuable, gate_truthful
import factory_policy
BAR = "=" * 84


def run(inp):
    policy = factory_policy.load_policy()
    model = factory_policy.infer_scout_monetization(inp, policy)
    economics = factory_policy.scout_economics(inp, policy)
    niche, city, serp = inp["niche"], inp["city"], inp["serp"]
    g1 = gate_buyer(niche, city, inp.get("buyers", []), monetization_model=model)
    g2 = gate_winnable(serp, niche)
    g4 = gate_truthful(city, inp.get("factProbe", {}))
    hard_failed = [key for key, gate in {"buyer": g1, "winnable": g2, "truthful": g4}.items()
                   if not gate["pass"]]
    unit = g1.get("payout") if model == "lead_sale" and g1.get("priced") else None
    if model != "lead_sale":
        unit = economics.get("valuePerLead", economics.get("grossProfitPerLead"))
    if hard_failed:
        g3 = {"pass": False, "status": "NOT_EVALUATED", "why": "Hard gate failed first."}
        verdict = "NO-GO"
    elif unit is None:
        g3 = {"pass": False, "status": "NEEDS_DATA",
              "why": "Missing sourced payout or owned-operator valuePerLead; no value was invented."}
        verdict = "NEEDS_DATA"
    else:
        position = g2.get("bestPosition") or 10
        band = economics.get("visitorToLead", [0.10, 0.15])
        g3 = gate_valuable(inp["volume"], inp.get("cpc"), position, serp.get("features", {}),
                           float(unit), build_cost_monthly=economics["siteCostMonthly"],
                           visitor_to_action=(float(band[0]), float(band[1])),
                           realization_rate=0.60 if model == "lead_sale" else float(economics.get("realizationRate", 1.0)),
                           map_pack_multiplier=0.55 if model == "lead_sale" else 1.0)
        g3["status"] = "ABOVE_TARGET" if g3["pass"] else "BELOW_TARGET"
        verdict = "GO" if g3["pass"] else ("GO-EXPERIMENT" if economics["mode"] == "advisory" else "NO-GO")
    gates = {"buyer": g1, "winnable": g2, "valuable": g3, "truthful": g4}
    buildable = verdict in ("GO", "GO-EXPERIMENT")
    return {"niche": niche, "city": city, "keyword": serp.get("keyword"),
            "monetization": {"model": model}, "verdict": verdict,
            "failedGates": hard_failed, "buildAuthorized": buildable,
            "gates": {key: {k: val for k, val in gate.items() if k != "rows"} for key, gate in gates.items()},
            "build": ({"unitValue": unit,
                       "expectedMonthly": [g3.get("evLow", 0), g3.get("evHigh", 0)],
                       "targetPosition": g2.get("bestPosition") or 10,
                       "keywords": inp.get("keywords", [serp.get("keyword")])}
                      if buildable and unit is not None else None)}


def report(value):
    print(BAR)
    print(f"  SCOUT: {value['niche']} / {value['city']} / {value['monetization']['model']}")
    print(BAR)
    for key in ("buyer", "winnable", "valuable", "truthful"):
        gate = value["gates"][key]
        print(f"  {key.upper():10s} {'PASS' if gate.get('pass') else gate.get('status', 'FAIL')}")
        print(f"    {gate['why']}")
    print(BAR); print(f"  VERDICT: {value['verdict']}"); print(BAR)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__); sys.exit(1)
    inp = json.load(open(sys.argv[1], encoding="utf-8"))
    value = run(inp); report(value)
    out = os.path.join(HERE, "out", f"{inp['city'].split(',')[0].lower().replace(' ', '-')}-{inp['niche'].replace(' ', '-')}.json")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    json.dump(value, open(out, "w", encoding="utf-8"), indent=2, ensure_ascii=False)
    print(f"\n  -> {os.path.relpath(out, os.path.dirname(HERE))}")
    sys.exit(0 if value["buildAuthorized"] else 1)
