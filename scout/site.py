#!/usr/bin/env python
"""SCOUT site mode: market evidence plus a separate portfolio authorization."""
import json, os, sys, io

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, ROOT)
from serp import assess as gate_winnable
from gates import gate_buyer, gate_valuable, gate_truthful
import factory_policy

BAR = "=" * 86


def _unit_economics(inp, target, model, buyer_gate):
    economics = {**(inp.get("economics") or {}), **(target.get("economics") or {})}
    if model == "lead_sale":
        if not buyer_gate.get("priced"):
            return None, None, None, "Buyer coverage exists but payout is not sourced."
        return buyer_gate["payout"], (0.10, 0.15), 0.60, None
    value = economics.get("valuePerLead")
    if value is None:
        value = economics.get("grossProfitPerLead")
    if value is None:
        return None, None, None, (
            "Owned-operator economics need economics.valuePerLead or grossProfitPerLead. "
            "This is missing data, not a market rejection.")
    band = economics.get("visitorToLead", [0.10, 0.15])
    return float(value), (float(band[0]), float(band[1])), float(economics.get("realizationRate", 1.0)), None


def run_site(inp):
    policy = factory_policy.load_policy()
    model = factory_policy.infer_scout_monetization(inp, policy)
    economics = factory_policy.scout_economics(inp, policy)
    niche, buyers = inp["niche"], inp.get("buyers", [])
    pages, dropped, pending = [], [], []
    for target in inp["targets"]:
        city, serp = target["city"], target["serp"]
        g1 = gate_buyer(niche, city, buyers, monetization_model=model)
        g2 = gate_winnable(serp, niche)
        g4 = gate_truthful(city, target.get("factProbe", {}))
        hard = {"buyer": g1, "winnable": g2, "truthful": g4}
        fails = [key for key, gate in hard.items() if not gate["pass"]]
        if fails:
            dropped.append({"city": city, "keyword": serp.get("keyword"),
                            "failed": fails, "why": hard[fails[0]]["why"]})
            continue
        unit, action_band, realization, missing = _unit_economics(inp, target, model, g1)
        position = g2.get("bestPosition") or 10
        base = {"city": city, "keyword": serp.get("keyword"),
                "keywords": target.get("keywords", [serp.get("keyword")]),
                "volume": target["volume"], "position": position,
                "beatableSlots": g2["beatableSlots"], "truthScore": g4["truthScore"]}
        if missing:
            pending.append({**base, "why": missing})
            continue
        g3 = gate_valuable(target["volume"], target.get("cpc"), position,
                           serp.get("features", {}), unit, build_cost_monthly=0,
                           visitor_to_action=action_band, realization_rate=realization,
                           map_pack_multiplier=0.55 if model == "lead_sale" else 1.0)
        pages.append({**base, "evLow": g3["evLow"], "evHigh": g3["evHigh"],
                      "unitValue": unit, "monetizationModel": model})

    ev_low = sum(page["evLow"] for page in pages)
    ev_high = sum(page["evHigh"] for page in pages)
    cost, margin = economics["siteCostMonthly"], economics["minMargin"]
    if pending:
        verdict, status = "NEEDS_DATA", "NEEDS_DATA"
        why = f"{len(pending)} viable page(s) need owned-operator value or sourced payout data."
    elif not pages:
        verdict, status = "NO-GO", "NO_VIABLE_PAGES"
        why = "No page cleared the buyer/routing, winnability, and local-truth gates."
    else:
        above = ev_low >= cost * margin
        status = "ABOVE_TARGET" if above else "BELOW_TARGET"
        verdict = "GO" if above else ("GO-EXPERIMENT" if economics["mode"] == "advisory" else "NO-GO")
        why = (f"{len(pages)} viable pages, estimated USD {ev_low}-{ev_high}/mo vs "
               f"USD {cost:.0f}/mo at a {margin:g}x target. Economics are "
               f"{status.lower().replace('_', ' ')} and policy mode is {economics['mode']}.")
    return {"niche": niche, "metro": inp.get("metro"), "monetization": {"model": model},
            "pages": pages, "pending": pending, "dropped": dropped,
            "evLow": ev_low, "evHigh": ev_high, "cost": cost, "minMargin": margin,
            "economicsStatus": status, "verdict": verdict,
            "buildAuthorized": verdict in ("GO", "GO-EXPERIMENT"), "why": why}


def report(value):
    print(BAR)
    print(f"  SCOUT SITE: {value['niche']} / {value['metro']} / {value['monetization']['model']}")
    print(BAR)
    for page in value["pages"]:
        print(f"  PASS {page['city']:24s} USD {page['evLow']}-{page['evHigh']}/mo")
    for page in value.get("pending", []):
        print(f"  DATA {page['city']:24s} {page['why']}")
    for page in value["dropped"]:
        print(f"  DROP {page['city']:24s} failed {', '.join(page['failed'])}")
    print(BAR)
    print(f"  VERDICT: {value['verdict']} / ECONOMICS: {value['economicsStatus']}")
    print(f"  {value['why']}")
    print(BAR)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__); sys.exit(1)
    inp = json.load(open(sys.argv[1], encoding="utf-8"))
    value = run_site(inp); report(value)
    os.makedirs(os.path.join(HERE, "out"), exist_ok=True)
    key = ((value["metro"] or "x").split(",")[0] + "-" + value["niche"]).lower().replace(" ", "-")
    out = os.path.join(HERE, "out", "site-" + key + ".json")
    json.dump(value, open(out, "w", encoding="utf-8"), indent=2, ensure_ascii=False)
    print(f"\n  -> {os.path.relpath(out, os.path.dirname(HERE))}")
    sys.exit(0 if value["buildAuthorized"] else 1)
