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
def p_rank(beatable, contested, blocked, best_pos):
    if best_pos is None or best_pos > 5:
        return 0.0                       # nothing reachable near the top -> no business
    top = beatable + contested * 0.5
    if blocked >= 7:      return 0.03    # a wall
    if blocked >= 5:      return 0.15    # brutal
    if blocked >= 3:      return 0.35    # hard, but a real fight
    if top >= 6:          return 0.85    # walkover (the Sturtevant case)
    if top >= 4:          return 0.65
    return 0.45


def months_to_rank(blocked, beatable):
    """Harder SERP = longer climb = more months earning nothing."""
    if blocked >= 5:  return 16
    if blocked >= 3:  return 12
    if beatable >= 6: return 5           # displacing thin spam is fast
    return 8


def score(ev_monthly, beatable, contested, blocked, best_pos,
          build_cost=200, run_cost_monthly=5, horizon=24):
    """Risk-adjusted return on effort, over a 24-month horizon."""
    p = p_rank(beatable, contested, blocked, best_pos)
    m2r = months_to_rank(blocked, beatable)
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

    cases = [
        # label,                       payout, beatable, contested, blocked, bestPos
        ("$10 call, total walkover",      10,  8, 0, 1, 1),
        ("$40 call, walkover",            40,  8, 0, 1, 1),
        ("$40 call, hard fight",          40,  2, 3, 4, 2),
        ("$120 call, hard fight",        120,  2, 3, 4, 2),
        ("$400 call, hard fight",        400,  2, 3, 4, 2),
        ("$400 call, brutal",            400,  1, 2, 6, 3),
        ("$400 call, a WALL (Home Depot)",400, 0, 1, 9, 8),
    ]
    print(f"  {'OPPORTUNITY':30s} {'EV/mo':>7s} {'P(rank)':>8s} {'MONTHS':>7s} "
          f"{'24mo PROFIT':>12s} {'ROI':>7s}")
    print("  " + "-" * 90)
    rows = []
    for label, payout, b, c, bl, pos in cases:
        ev = SEARCHES * CTR * CALL * BILL * payout
        s = score(ev, b, c, bl, pos)
        rows.append((s["roi"], label, s))
        flag = "  <- WALL: no payout fixes this" if s["pRank"] <= 0.05 else ""
        print(f"  {label:30s} {'$'+str(s['evMonthly']):>7s} {s['pRank']:>7.0%} "
              f"{str(s['monthsToRank'])+'mo':>7s} "
              f"{'$'+str(s['profit24mo']):>12s} {s['roi']:>6.1f}x{flag}")
    print("  " + "-" * 90)
    print()
    best = max(rows)[1]
    print(f"  BEST BET: {best}")
    print()
    print("  READ IT:")
    print("    * The $400 HARD fight beats the $40 walkover -- you were right.")
    print("    * The $10 walkover is worthless no matter how easy it is.")
    print("    * The $400 WALL is still worthless. Home Depot does not care what you're paid.")
    print("      That is the one thing that stays binary: you cannot pay your way past it.")
    print("=" * 96)
