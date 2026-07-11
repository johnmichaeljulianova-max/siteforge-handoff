#!/usr/bin/env python
"""
SCOUT — OPPORTUNITY RANKER.  Money per difficulty, risk-adjusted.

This is what Niche Hunter was FOR, and what my first version got wrong: I turned a
RANKING problem into a pass/fail problem. A hunter is supposed to find the BEST
opportunities, not merely refuse the bad ones.

    "It could be a $400 call if it's possible to rank enough to have a chance,
     or a $10 call that's super easy to rank."   -- exactly right.

So: two kinds of question, and they are NOT the same.

  HARD GATES (binary -- no payout fixes these):
    * BUYER    -- nobody to sell the call to  -> it earns $0. Full stop.
    * TRUTHFUL -- nothing true to say about the town -> it IS a doorway page.
    * BLOCKED  -- page 1 is Home Depot / Roto-Rooter / Angi / Yelp.
                  A zero-link domain does not have "a chance" there at ANY payout.
                  In strong SERPs LINKS are the binding constraint and we have zero.
                  You cannot pay your way past Home Depot.

  SCORE (a gradient -- rank everything that survives):
    risk-adjusted return on effort. A hard $400 market can absolutely beat an easy
    $10 one -- the maths just has to price the RISK and the WAITING.

THE COST NOBODY PRICES: TIME-TO-RANK.
A hard market takes 12-18 months to rank. That is 12-18 months of earning NOTHING.
In year one that is most of your revenue gone -- and it is what actually makes hard
markets expensive. Not the difficulty. The waiting.
"""
import io, sys

if __name__ == "__main__":          # a LIBRARY must never rewrap stdout
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

# --- P(we actually reach the target position), from the competitor mix -------------
# Honest: these are JUDGEMENTS, not measurements. Nobody has published a credible
# "probability of ranking" model and we are not going to pretend otherwise.
# They are stated openly so they can be argued with -- and replaced with our own
# data the moment we have live sites that did or did not rank.
#
# WHY THIS WAS REWRITTEN (v2):
# v1 bucketed on the COUNT of blocked results -- `if blocked >= 3: return 0.35`.
# Two things were wrong with that, and both got dangerous the moment serp.py started
# resolving slots with real link data:
#
#   1. A CLIFF. 2 blocked -> 85%. 3 blocked -> 35%. One reclassified slot swung the
#      score 2.4x. Authority lookups reclassify slots ROUTINELY -- so the signal we
#      just made accurate was feeding a function that amplified single-slot noise
#      into a 2.4x error. Better data through a brittle function is not better.
#
#   2. POSITION WAS IGNORED. Three national brands at #8/#9/#10 scored exactly like
#      three at #1/#2/#3. Those are not remotely the same SERP. The clicks live in
#      the top 3; what sits at #9 is scenery.
#
# v2 is CONTINUOUS and POSITION-WEIGHTED. It asks the only question that pays:
# "how much of the TOP THREE can we actually take?" -- with the rest of page 1 as a
# weak secondary signal (a uniformly soft page-1 says the niche itself is soft).
OPENNESS = {"BEATABLE": 1.0, "CONTESTED": 0.5, "BLOCKED": 0.0, "NEUTRAL": 0.0}
# NEUTRAL (.gov, wikipedia) = 0.0 deliberately: we cannot displace it either. It is not
# a rival for the LEAD, but it is absolutely an obstacle to the POSITION -- and this
# function is about position. Gate 3 is where it stops mattering for money.

# --- FAIL CLOSED ON UNMEASURED SLOTS ---------------------------------------------
# We already discount CONTESTED to half a slot because we don't know how strong it is.
# But we were taking a shape-derived BEATABLE at FULL face value -- and a shape verdict
# ("this URL looks like a templated city page") is a HYPOTHESIS, not a measurement. It
# is exactly how infinityroofing.com -- a real, established company -- got scored as a
# free win. Uncertainty must cost us in BOTH directions or it isn't caution, it's bias.
#
# So: an unsized BEATABLE is discounted. Confirm it with link data and it pays in full.
#
# HOW FAR TO DISCOUNT IT IS THE BIGGEST UNMEASURED ASSUMPTION IN THIS ENTIRE MODEL.
#   1.0 asserts "URL shape tells us everything"  -- that was v1, and it was wrong.
#   0.5 asserts "URL shape tells us NOTHING"     -- equally an invention, in the other
#       direction. A programmatic city subdomain really IS likelier to be weak than a
#       random unknown business. Shape is EVIDENCE. It is just not PROOF.
# The honest value is somewhere between, and NOTHING we have can pin it. So we do not
# pretend: 0.7 is a stated judgement, and `hunt.py --sensitivity` re-runs the whole
# board across the full 0.5-1.0 range. If the best bet SURVIVES that sweep, the pick is
# robust and we can act. If it FLIPS, then the model is not choosing the market -- this
# constant is -- and the correct output is "I cannot decide this without link data."
#
# That is what DataForSEO actually buys: it deletes this constant.
UNSIZED_BEATABLE = 0.7

P_FLOOR, P_CEIL = 0.02, 0.85     # a wall is never 0% and a walkover is never a promise
TOP3_WEIGHT = 0.75               # the top 3 is where the clicks are; the tail is scenery


def _openness(row):
    cls = row[1]
    sized = row[4] if len(row) > 4 else False
    if cls == "BEATABLE" and not sized:
        return UNSIZED_BEATABLE
    return OPENNESS.get(cls, 0.5)


def p_rank(beatable, contested, blocked, best_pos, rows=None):
    """
    rows: positional classification from serp.assess --
          [(pos, cls, why, domain, sized), ...]   `sized` = backed by real link data.
    This is the ACCURATE path: it knows WHERE the strength sits, and how much of the
    verdict is measured rather than guessed. Without rows we fall back to the old
    count-based estimate, which knows neither.
    """
    if rows:
        top3 = [r for r in rows if r[0] <= 3]
        if not top3:
            return P_FLOOR
        top3_open = sum(_openness(r) for r in top3) / len(top3)
        page_open = sum(_openness(r) for r in rows) / len(rows)
        openness = TOP3_WEIGHT * top3_open + (1 - TOP3_WEIGHT) * page_open
        return round(P_FLOOR + (P_CEIL - P_FLOOR) * openness, 3)

    # --- legacy count-only fallback (no positional data available) ---
    if best_pos is None or best_pos > 5:
        return 0.0                       # nothing reachable near the top -> no business
    top = beatable + contested * 0.5
    if blocked >= 7:      return 0.03    # a wall
    if blocked >= 5:      return 0.15    # brutal
    if blocked >= 3:      return 0.35    # hard, but a real fight
    if top >= 6:          return 0.85    # walkover (the Sturtevant case)
    if top >= 4:          return 0.65
    return 0.45


FAST_CLIMB, SLOW_CLIMB = 5, 18       # months. Displacing thin spam is fast; fighting
                                     # real link profiles is slow. Judgement, not data --
                                     # our own live sites will replace these numbers.


def months_to_rank(blocked, beatable, p=None):
    """Harder SERP = longer climb = more months earning NOTHING.
    Continuous in p for the same reason p_rank is: a one-slot reclassification must
    not teleport a market from a 5-month climb to a 16-month one."""
    if p is not None:
        return round(SLOW_CLIMB - (SLOW_CLIMB - FAST_CLIMB) * (p / P_CEIL))
    if blocked >= 5:  return 16          # legacy count-only fallback
    if blocked >= 3:  return 12
    if beatable >= 6: return 5
    return 8


def score(ev_monthly, beatable, contested, blocked, best_pos,
          build_cost=200, run_cost_monthly=5, horizon=24, rows=None):
    """Risk-adjusted return on effort, over a 24-month horizon."""
    p = p_rank(beatable, contested, blocked, best_pos, rows)
    m2r = months_to_rank(blocked, beatable, p if rows else None)
    earning_months = max(0, horizon - m2r)

    gross = ev_monthly * earning_months * p
    cost = build_cost + run_cost_monthly * horizon
    profit = gross - cost
    roi = profit / cost if cost else 0

    return {
        "pRank": p, "monthsToRank": m2r, "earningMonths": earning_months,
        "evMonthly": round(ev_monthly), "gross24mo": round(gross),
        "cost24mo": round(cost), "profit24mo": round(profit), "roi": round(roi, 2),
    }


if __name__ == "__main__":
    print("=" * 96)
    print("  MONEY PER DIFFICULTY — can a hard $400 call beat an easy $10 one?")
    print("=" * 96)
    print("  Same 500 searches/month in every row. Only the payout and the SERP change.\n")
    SEARCHES = 500
    CTR, CALL, BILL = 0.15, 0.10, 0.60          # pessimistic chain (see gates.py)

    B, C, X = "BEATABLE", "CONTESTED", "BLOCKED"
    cases = [
        # label,                        payout, page-1 LAYOUT (position order -- this is
        #                                       what v1 could not see)
        ("$10 call, total walkover",       10, [B,B,B,B,B,C,B,B,X,B]),
        ("$40 call, walkover",             40, [B,B,B,B,B,C,B,B,X,B]),
        ("$40 call, hard fight",           40, [X,B,C,X,C,B,X,C,X,B]),
        ("$120 call, hard fight",         120, [X,B,C,X,C,B,X,C,X,B]),
        ("$400 call, hard fight",         400, [X,B,C,X,C,B,X,C,X,B]),
        ("$400 call, brutal",             400, [X,X,C,X,B,X,C,X,X,C]),
        ("$400 call, a WALL (Home Depot)",400, [X,X,X,X,X,X,X,C,X,X]),
        # The case v1 was BLIND to: same 3 blocked, but they sit at the BOTTOM.
        ("$40 call, brands buried at #8+",  40, [B,B,C,B,B,C,B,X,X,X]),
    ]
    print(f"  {'OPPORTUNITY':32s} {'EV/mo':>7s} {'P(rank)':>8s} {'MONTHS':>7s} "
          f"{'24mo PROFIT':>12s} {'ROI':>7s}")
    print("  " + "-" * 92)
    out = []
    for label, payout, layout in cases:
        rows = [(i, cls, "", "") for i, cls in enumerate(layout, 1)]
        b = sum(1 for c in layout if c == B)
        c_ = sum(1 for c in layout if c == C)
        bl = sum(1 for c in layout if c == X)
        pos = next((i for i, cl in enumerate(layout, 1) if cl in (B, C)), None)
        ev = SEARCHES * CTR * CALL * BILL * payout
        s = score(ev, b, c_, bl, pos, rows=rows)
        out.append((s["roi"], label, s))
        flag = "  <- WALL: no payout fixes this" if s["pRank"] <= 0.05 else ""
        print(f"  {label:32s} {'$'+str(s['evMonthly']):>7s} {s['pRank']:>7.0%} "
              f"{str(s['monthsToRank'])+'mo':>7s} "
              f"{'$'+str(s['profit24mo']):>12s} {s['roi']:>6.1f}x{flag}")
    print("  " + "-" * 92)
    print()
    best = max(out)[1]
    print(f"  BEST BET: {best}")
    print()
    print("  READ IT:")
    print("    * The $400 HARD fight beats the $40 walkover -- you were right.")
    print("    * The $10 walkover is worthless no matter how easy it is.")
    print("    * The $400 WALL is still worthless. Home Depot does not care what you're paid.")
    print("      That is the one thing that stays binary: you cannot pay your way past it.")
    print()
    print("  NEW IN v2 — look at the last row.")
    print("    'brands buried at #8+' has the SAME 3 blocked slots as a hard fight.")
    print("    v1 counted them and scored it identically. But they sit at #8, #9, #10 --")
    print("    below where anybody clicks -- and the top 3 is wide open. It is a walkover")
    print("    wearing a hard fight's costume, and we were about to walk past it.")
    print("=" * 96)
