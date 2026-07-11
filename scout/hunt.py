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
from serp import assess, authority_map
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


def hunt(cands, with_authority=False):
    ranked, killed, unpriced = [], [], []
    for c in cands:
        niche, city = c["niche"], c["city"]

        g1 = gate_buyer(niche, city, c.get("buyers", []))
        if not g1["pass"]:
            killed.append((c, "BUYER", g1["why"])); continue

        g4 = gate_truthful(city, c.get("factProbe", {}))
        if not g4["pass"]:
            killed.append((c, "TRUTHFUL", g4["why"])); continue

        # Authority lookups run ONLY after the free gates have killed what they can.
        # A SERP costs money; a market with no buyer is worth $0 no matter who ranks
        # in it. Never pay to measure something we have already refused.
        auth = authority_map(c["serp"]) if with_authority else {}
        g2 = assess(c["serp"], niche, auth)
        if not g2["pass"]:
            killed.append((c, "WALL", g2["why"])); continue

        # PRICE LAST. The HARD GATES run first and they are all free: a market with no
        # buyer, nothing true to say, or Home Depot on page 1 is dead at ANY payout, so
        # we do not need its price to reject it -- and we must not let a missing price
        # disguise a market that was dead on its own terms.
        # What survives to here is genuinely winnable and genuinely sellable. If we still
        # cannot price it, that is not a rejection. It is a QUESTION, and it has an owner.
        if not g1["priced"]:
            unpriced.append((c, g1, g2)); continue

        feats = c["serp"].get("features", {})
        ev = ev_monthly(c["volume"], g1["payout"], feats)
        k = g2["counts"]
        # rows = the POSITIONAL classification. Without it, score() falls back to the
        # count-bucket model that cannot tell a brand at #1 from one at #9.
        s = score(ev, k["beatable"], k["contested"], k["blocked"], g2["bestPosition"],
                  rows=g2["rows"])
        ranked.append({**c, "grade": g2["grade"], "payout": g1["payout"],
                       "truthScore": g4["truthScore"],
                       "authorityCoverage": g2["authorityCoverage"], **s})

    ranked.sort(key=lambda x: -x["roi"])
    return ranked, killed, unpriced


def sensitivity(cands, with_authority=False):
    """
    Is the BEST BET a finding, or is it an artefact of one constant I made up?

    UNSIZED_BEATABLE is the weight we give a slot we classified from URL SHAPE but
    never actually measured. Nothing we own can pin that number. So instead of picking
    a flattering value and quietly ranking on it, we sweep the whole plausible range
    and check whether the winner survives.

      SAME WINNER at every setting -> the data is choosing. Act on it.
      WINNER FLIPS                 -> MY ASSUMPTION is choosing, not the SERP.
                                      The only honest output is "I don't know yet",
                                      and the fix is link data, not a better guess.
    """
    import rank as R
    original, winners = R.UNSIZED_BEATABLE, {}
    try:
        for v in (0.5, 0.7, 1.0):
            R.UNSIZED_BEATABLE = v
            ranked, _, _ = hunt(cands, with_authority)
            winners[v] = (f"{ranked[0]['niche']} / {ranked[0]['city'].split(',')[0]}",
                          ranked[0]["roi"]) if ranked else ("(nothing viable)", 0)
    finally:
        R.UNSIZED_BEATABLE = original
    return winners


def main():
    cands = json.load(open(sys.argv[1], encoding="utf-8"))
    topn = int(sys.argv[2]) if len(sys.argv) > 2 else 999
    ranked, killed, unpriced = hunt(cands, with_authority="--authority" in sys.argv)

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
    if unpriced:
        print()
        print("  CANNOT BE PRICED — a buyer exists, but nobody has told us what they pay:")
        print("  (these already PASSED buyer, truthful and winnable — they are live prospects)")
        for c, g, g2 in sorted(unpriced, key=lambda x: -x[0]["volume"]):
            print(f"    ? {c['niche'] + ' / ' + c['city'].split(',')[0]:30s} "
                  f"vol {c['volume']:>4d}/mo  {g2['grade']:11s} P(rank) {g2['pRank']:.0%}"
                  f"   payout: {g['provenance'].upper()}")
        print()
        print("  These are NOT rejected — they are UNKNOWN, and they are the shortlist.")
        print("  Payout multiplies EV linearly, so pricing them from a guess would not")
        print("  nudge this board, it would SET it. The fix is a rep quote or one settled")
        print("  call. Not a better estimate.")

    print()
    print(f"  {len(ranked)} viable   {len(unpriced)} unpriced   {len(killed)} killed")

    # --- HOW MUCH OF THIS BOARD IS MEASURED? ---------------------------------------
    cov = sum(r.get("authorityCoverage", 0) for r in ranked) / len(ranked) if ranked else 0
    if ranked and cov < 0.5:
        print()
        print(f"  !! AUTHORITY COVERAGE: {cov:.0%}. Page-1 slots are being classified from")
        print(f"     URL SHAPE, not link data. Every P(rank) below is an INFORMED GUESS.")

    if not ranked:
        print()
        print("  NOTHING IS RANKABLE. Not because these markets are bad — several look")
        print("  strong — but because we do not know what a single call is worth. The two")
        print("  halves of this tool are:")
        print("     CAN WE RANK?      needs link data      -> DataForSEO key")
        print("     WHAT DOES IT PAY? needs a real buyer   -> a network rep, or one settled call")
        print("  We are currently guessing at both. Guesses do not get to rank a board.")
    if ranked:
        b = ranked[0]
        print(f"  BEST BET: {b['niche']} / {b['city']} — {b['grade']}, "
              f"${b['payout']}/call, {b['roi']:.1f}x over 24 months")

        # Is that pick real, or is it my own constant talking?
        w = sensitivity(cands, "--authority" in sys.argv)
        picks = {name for name, _ in w.values()}
        print()
        if len(picks) == 1:
            print(f"  ROBUST: same winner across every setting of the one constant we")
            print(f"  cannot measure (unsized-slot weight 0.5 -> 1.0). The SERP is choosing,")
            print(f"  not the assumption. Safe to act on.")
        else:
            print(f"  ** NOT ROBUST — I CANNOT ACTUALLY CALL THIS. **")
            print(f"  The winner FLIPS depending on how much credit I give a slot I never")
            print(f"  measured. That means the pick is coming from MY ASSUMPTION, not the data:")
            for v, (name, roi) in sorted(w.items()):
                print(f"      unsized-slot weight {v:.1f}  ->  {name}  ({roi:.1f}x)")
            print(f"  No better guess fixes this. It needs link data (DataForSEO).")
    print(bar)
    os.makedirs(os.path.join(HERE, "out"), exist_ok=True)
    json.dump({"ranked": ranked, "killed": [{"niche": c["niche"], "city": c["city"],
               "gate": g, "why": w} for c, g, w in killed]},
              open(os.path.join(HERE, "out", "hunt.json"), "w", encoding="utf-8"),
              indent=2, ensure_ascii=False)
    print(f"\n  -> scout/out/hunt.json")


if __name__ == "__main__":
    main()
