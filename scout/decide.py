#!/usr/bin/env python
"""
DECIDE — "what do we build, and why that one?"

    python scout/decide.py                    # the live board
    python scout/decide.py --cached           # re-rank, spend $0

FOUR THINGS MUST BE TRUE AT ONCE. Any one of them missing makes the market worthless,
and we have now been burned by THREE OF THE FOUR in a single day:

  1. VOLUME     enough people searching        MEASURED   DataForSEO
                -> Racine died here. "drain cleaning racine wi" is 10 searches/month.
                   I had it at 320. I made that up, and it was the top of every board.

  2. WINNABLE   page 1 is actually soft        MEASURED   SERP + OpenPageRank (free)
                -> Water damage died here. Page 1 is ServPro + Paul Davis + PuroClean,
                   and my classifier called ServPro "beatable" because the URL looked
                   templated.

  3. PAYS       a real buyer, at a real price  SOURCED    Service Direct affiliate page
                -> "$35-$100 per plumbing call", "60% of calls are monetizable".
                   Publisher-side, in writing, not an advertiser bid ceiling.

  4. TRUTHFUL   something TRUE to say          MEASURED   US Census
                -> Racine's median home was built in 1953. That is why the drains fail.
                   A town we cannot say anything true about IS a doorway page.

SCORE = MONEY PER DIFFICULTY. Not "is this acceptable" -- "of everything on the board,
which fight is worth having?" A $400 call we cannot rank for is worth $0. A 3-search-a-
month walkover is worth $0. Only the PRODUCT is a business.
"""
import json, os, sys, io, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
if __name__ == "__main__":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

from providers import DataForSEO, provider, BUDGET, BudgetExceeded
from serp import assess, authority_map
from payouts import best_buyer, publisher_payout, load_book

# --- the honest chain. Every link labelled MEASURED / SOURCED / ASSUMED. --------------
CTR_LO, CTR_HI = 0.15, 0.30      # ASSUMED. Our own research refuted every public CTR table.
MAP_PACK       = 0.55            # ASSUMED. We are GBP-ineligible; the pack eats the top.
CALL_LO, CALL_HI = 0.10, 0.15    # ASSUMED. Replaced by our first live site's real numbers.
BILLABLE       = 0.60            # SOURCED. Service Direct: "roughly 60% convert into
                                 #          monetizable calls for our Affiliates."
BUILD, RUN_MO, HORIZON = 200, 5, 24


def ev(vol, p_rank, payout, mappack):
    m = MAP_PACK if mappack else 1.0
    lo = vol * CTR_LO * m * CALL_LO * BILLABLE * payout * p_rank
    hi = vol * CTR_HI * m * CALL_HI * BILLABLE * payout * p_rank
    return lo, hi


def months_to_rank(p):
    return round(18 - 13 * (p / 0.85))


def roi(monthly):
    gross = monthly * max(0, HORIZON - 9)
    cost = BUILD + RUN_MO * HORIZON
    return (gross - cost) / cost


def price(niche, city):
    """What does a call pay here? QUOTED beats ESTIMATED beats nothing."""
    bid = best_buyer(niche, city, require_gateable=True)
    if bid and bid.get("usable"):
        return bid["payout"], "quoted", bid["why"]
    est, why = publisher_payout(niche)
    if est:
        return est, "estimated", why
    return None, None, why


def run(markets, cached=False):
    p, prov = DataForSEO(), provider()
    rows, unpriced, killed = [], [], []
    for kw, niche, city, loc, vol in markets:
        if vol is None or vol < 20:
            killed.append((kw, "VOLUME", f"{vol if vol is not None else '?'} searches/mo "
                                         f"-- there is no market here at any payout"))
            continue
        try:
            s = p.serp(kw, loc)
        except BudgetExceeded as e:
            killed.append((kw, "BUDGET", str(e)[:60])); continue
        v = assess(s, niche, authority_map(s, prov))
        if not v["pass"]:
            killed.append((kw, "WALL", v["why"][:70])); continue

        pay, prov_kind, why = price(niche, city)
        if not pay:
            unpriced.append((kw, niche, vol, v, why)); continue

        lo, hi = ev(vol, v["pRank"], pay, s["features"].get("mapPack"))
        rows.append({"kw": kw, "niche": niche, "city": city, "vol": vol,
                     "pRank": v["pRank"], "grade": v["grade"], "payout": pay,
                     "provenance": prov_kind, "why": why,
                     "lo": lo, "hi": hi, "roiLo": roi(lo), "roiHi": roi(hi),
                     "m2r": months_to_rank(v["pRank"]),
                     "cov": v["authorityCoverage"]})
    rows.sort(key=lambda r: -r["roiLo"])          # RANK ON THE PESSIMISTIC END.
    return rows, unpriced, killed


def report(rows, unpriced, killed):
    bar = "=" * 108
    print(bar)
    print("  THE BOARD — every market, ranked by MONEY PER DIFFICULTY (pessimistic end)")
    print(bar)
    print(f"  {'KEYWORD':30s} {'VOL':>5s} {'P(RK)':>5s} {'$/CALL':>7s} {'SRC':>9s} "
          f"{'WAIT':>4s} {'$/MO (lo-hi)':>16s} {'24mo ROI':>10s}")
    print("  " + "-" * 104)
    for r in rows:
        print(f"  {r['kw']:30s} {r['vol']:>5} {r['pRank']:>4.0%} {'$'+str(r['payout']):>7s} "
              f"{r['provenance']:>9s} {str(r['m2r'])+'mo':>4s} "
              f"{'$'+format(r['lo'],'.0f')+'-$'+format(r['hi'],'.0f'):>16s} "
              f"{format(r['roiLo'],'.1f')+'x-'+format(r['roiHi'],'.0f')+'x':>10s}")
    print("  " + "-" * 104)

    if unpriced:
        print("\n  WINNABLE BUT UNPRICEABLE — a buyer exists; we cannot trust the number:")
        for kw, niche, vol, v, why in sorted(unpriced, key=lambda x: -x[2]):
            print(f"    ? {kw:30s} {vol:>5}/mo  P(rank) {v['pRank']:.0%}")
            print(f"        {why[:96]}")

    if killed:
        print("\n  KILLED:")
        for kw, gate, why in killed:
            print(f"    X {gate:7s} {kw:30s} {why}")

    print()
    if rows:
        b = rows[0]
        print(f"  BUILD THIS: {b['kw']}")
        print(f"    {b['vol']} searches/mo [MEASURED] x P(rank) {b['pRank']:.0%} [MEASURED, "
              f"{b['cov']:.0%} authority coverage]")
        print(f"    x ${b['payout']}/call [{b['provenance'].upper()}] x 60% billable [SOURCED]")
        print(f"    = ${b['lo']:.0f}-${b['hi']:.0f}/mo  ->  {b['roiLo']:.1f}x-{b['roiHi']:.0f}x "
              f"over 24 months, after a {b['m2r']}-month climb")
    print(f"\n  spent this run: ${BUDGET.spent:.3f}")
    print(bar)
