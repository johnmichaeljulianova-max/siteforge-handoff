#!/usr/bin/env python
"""
THE HUNT — rank many candidate markets by MONEY PER DIFFICULTY.

    python scout/hunt.py <candidates.json> [top-N]

This is what the tool is actually FOR. Not "is this market acceptable?" but
"of everything on the board, which fights are worth having?"

  HARD GATES (binary -- no payout on earth fixes these):
     BUYER     nobody to sell the call to        -> earns $0
     TRUTHFUL  nothing true to say about the town -> it IS a doorway page
     WALL      page 1 is Home Depot / Angi / Roto-Rooter
               A zero-link domain has no chance at ANY payout. In strong SERPs
               LINKS bind, and we have zero. You cannot pay your way past it.

  RANK (everything that survives) by 24-month risk-adjusted ROI:
     EV/month x P(rank) x months-actually-earning  /  cost

The two things this prices that a difficulty score never could:
  * P(RANK)        a hard SERP is a 35% shot, a walkover is 85%.
  * MONTHS-TO-RANK a hard market pays NOTHING for ~12 months. Out of a 24-month
                   window that is half your revenue gone -- and it is what really
                   makes hard markets expensive. Not the difficulty. The WAITING.
"""
import json, os, sys, io

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from serp import assess
from gates import gate_buyer, gate_truthful
from rank import score


CTR, CALL, BILL = 0.15, 0.10, 0.60      # the pessimistic chain (gates.py)
LAYOUT = {"mapPack": 0.55, "aiOverview": 0.42, "adsHeavy": 0.80}


def ev_monthly(volume, payout, features):
    mult = 1.0
    if features.get("mapPack"):    mult *= LAYOUT["mapPack"]
    if features.get("aiOverview"): mult *= LAYOUT["aiOverview"]
    if features.get("ads", 0) >= 3: mult *= LAYOUT["adsHeavy"]
    return volume * CTR * mult * CALL * BILL * payout


def hunt(cands):
    ranked, killed = [], []
    for c in cands:
        niche, city = c["niche"], c["city"]

        g1 = gate_buyer(niche, city, c.get("buyers", []))
        if not g1["pass"]:
            killed.append((c, "BUYER", g1["why"])); continue

        g4 = gate_truthful(city, c.get("factProbe", {}))
        if not g4["pass"]:
            killed.append((c, "TRUTHFUL", g4["why"])); continue

        g2 = assess(c["serp"], niche)
        if not g2["pass"]:
            killed.append((c, "WALL", g2["why"])); continue

        feats = c["serp"].get("features", {})
        ev = ev_monthly(c["volume"], g1["payout"], feats)
        k = g2["counts"]
        s = score(ev, k["beatable"], k["contested"], k["blocked"], g2["bestPosition"])
        ranked.append({**c, "grade": g2["grade"], "payout": g1["payout"],
                       "truthScore": g4["truthScore"], **s})

    ranked.sort(key=lambda x: -x["roi"])
    return ranked, killed


def main():
    cands = json.load(open(sys.argv[1], encoding="utf-8"))
    topn = int(sys.argv[2]) if len(sys.argv) > 2 else 999
    ranked, killed = hunt(cands)

    bar = "=" * 104
    print(bar)
    print("  THE HUNT — every market on the board, ranked by money per difficulty")
    print(bar)
    print(f"  {'#':>2s} {'NICHE / CITY':32s} {'$/CALL':>6s} {'VOL':>5s} {'GRADE':11s} "
          f"{'P(RANK)':>7s} {'WAIT':>5s} {'EV/MO':>7s} {'24mo ROI':>9s}")
    print("  " + "-" * 100)
    for i, r in enumerate(ranked[:topn], 1):
        print(f"  {i:>2d} {r['niche'] + ' / ' + r['city'].split(',')[0]:32s} "
              f"{'$'+str(r['payout']):>6s} {r['volume']:>5d} {r['grade']:11s} "
              f"{r['pRank']:>6.0%} {str(r['monthsToRank'])+'mo':>5s} "
              f"{'$'+str(r['evMonthly']):>7s} {r['roi']:>8.1f}x")
    print("  " + "-" * 100)
    if killed:
        print()
        print("  KILLED BY A HARD GATE (no payout fixes these):")
        for c, gate, why in killed:
            print(f"    X {gate:9s} {c['niche'] + ' / ' + c['city'].split(',')[0]:30s} {why[:52]}")
    print()
    print(f"  {len(ranked)} viable   {len(killed)} killed")
    if ranked:
        b = ranked[0]
        print(f"  BEST BET: {b['niche']} / {b['city']} — {b['grade']}, "
              f"${b['payout']}/call, {b['roi']:.1f}x over 24 months")
    print(bar)
    os.makedirs(os.path.join(HERE, "out"), exist_ok=True)
    json.dump({"ranked": ranked, "killed": [{"niche": c["niche"], "city": c["city"],
               "gate": g, "why": w} for c, g, w in killed]},
              open(os.path.join(HERE, "out", "hunt.json"), "w", encoding="utf-8"),
              indent=2, ensure_ascii=False)
    print(f"\n  -> scout/out/hunt.json")


if __name__ == "__main__":
    main()
