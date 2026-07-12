#!/usr/bin/env python
"""
SHORTLIST — the national hunt, built so PAYOUT is the only thing still missing.

    python scout/shortlist.py            # run the hunt
    python scout/shortlist.py --cached   # re-rank, $0

WHY THIS EXISTS
---------------
The Phoenix-vs-Milwaukee decision does not merely DEPEND on the payout -- it FLIPS on it:

    Phoenix AC @ $25/call (sourced floor)  ->  $92/mo   -- Milwaukee wins
    Phoenix AC @ $55/call (sourced high)   -> $203/mo   -- Phoenix wins by 2x

So there is no point pretending to a single answer before Service Direct tells us what a
call actually pays in a given (trade x metro). But there is also no point WAITING, because
payout is ONE INPUT and everything else is measurable today -- and cached forever.

So: measure everything else NOW. Score each market at BOTH ENDS of the sourced band.
Then split the board into two piles, which is the only honest thing to do with it:

    ROBUST            wins at $25 AND at $55.  The payout does not decide it. BUILD THESE.
    PAYOUT-DEPENDENT  wins at $55 but not $25. Hold until Service Direct answers.

A market that only works at the top of the band is a market that only works if we are
lucky, and we are a brand-new publisher with no call history. We get the bad Tuesday.
"""
import json, os, sys, io, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
if __name__ == "__main__":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

from providers import DataForSEO, provider, BUDGET, BudgetExceeded
from serp import assess, authority_map
from discover import Labs, classify_intent

# The sourced band. Three independent networks converge here; nothing is invented.
#   Service Direct  $35-$100 plumbing, ~$40 avg home services   (their affiliate page)
#   Marketcall      $20-$100 HVAC
#   OfferVault      HVAC up to $80; typical campaigns $25-$55
PAYOUT_LO, PAYOUT_HI = 25, 55

BILLABLE = 0.60      # SOURCED: Service Direct, "roughly 60% convert into monetizable"
CTR      = 0.15      # ASSUMED, pessimistic
MAP      = 0.55      # ASSUMED. GBP-ineligible -- the pack eats the top.
CALL     = 0.10      # ASSUMED
BUILD, RUN_MO, HORIZON = 200, 5, 24

# (metro, location string, trade, seed terms that define the site's page cluster)
TRADES = {
    "plumbing": ["plumber", "drain cleaning", "water heater repair", "emergency plumber"],
    "hvac":     ["ac repair", "air conditioning repair", "furnace repair", "hvac repair"],
    "roofing":  ["roofing", "roof repair", "roof replacement"],
    "pest":     ["pest control", "exterminator", "termite control"],
}
METROS = [
    ("Phoenix",     "Phoenix,Arizona,United States"),
    ("Milwaukee",   "Milwaukee,Wisconsin,United States"),
    ("Houston",     "Houston,Texas,United States"),
    ("Tampa",       "Tampa,Florida,United States"),
    ("Las Vegas",   "Las Vegas,Nevada,United States"),
    ("Charlotte",   "Charlotte,North Carolina,United States"),
]


def monthly(vol, p_rank, payout):
    return vol * CTR * MAP * CALL * BILLABLE * payout * p_rank


def roi(m):
    gross, cost = m * max(0, HORIZON - 9), BUILD + RUN_MO * HORIZON
    return (gross - cost) / cost


def pages_for(trade, ideas, top_n=3):
    """Pick the site's money pages from what DISCOVERY found -- not from what I imagined."""
    seeds = TRADES[trade]
    hits = []
    for r in ideas:
        kw = r["keyword"].lower()
        if r["volume"] < 100:
            continue
        if classify_intent(kw) == "DIY":
            continue
        if not any(s.split()[0] in kw for s in seeds):
            continue
        hits.append(r)
    # dedupe by (volume, cpc) -- Google reports one query under many aliases
    seen, out = set(), []
    for h in sorted(hits, key=lambda r: -(r["volume"] * (r["cpc"] or 0))):
        k = (h["volume"], round(h["cpc"] or 0, 2))
        if k in seen:
            continue
        seen.add(k)
        out.append(h)
    return out[:top_n]


def run():
    p, labs, prov = DataForSEO(), Labs(), provider()
    board = []
    for metro, loc in METROS:
        try:
            ideas = []
            seeds = [s for t in TRADES.values() for s in t]
            for i in range(0, len(seeds), 6):
                ideas += labs.keyword_ideas(seeds[i:i + 6], loc)
        except BudgetExceeded as e:
            print(f"  ! {metro}: {e}", file=sys.stderr); break
        except Exception as e:
            print(f"  ! {metro} discovery: {e}", file=sys.stderr); continue

        for trade in TRADES:
            pages = pages_for(trade, ideas)
            if not pages:
                continue
            lo_t = hi_t = 0
            detail = []
            for pg in pages:
                try:
                    s = p.serp(pg["keyword"], loc)
                except BudgetExceeded:
                    break
                except Exception:
                    continue
                v = assess(s, trade, authority_map(s, prov))
                if not v["pass"]:
                    continue
                mp = s["features"].get("mapPack")
                m = MAP if mp else 1.0
                lo = pg["volume"] * CTR * m * CALL * BILLABLE * PAYOUT_LO * v["pRank"]
                hi = pg["volume"] * CTR * m * CALL * BILLABLE * PAYOUT_HI * v["pRank"]
                lo_t += lo; hi_t += hi
                detail.append((pg["keyword"], pg["volume"], v["pRank"], pg["cpc"]))
            if not detail:
                continue
            board.append({
                "metro": metro, "trade": trade,
                "vol": sum(d[1] for d in detail),
                "pages": detail,
                "lo": lo_t, "hi": hi_t,
                "roiLo": roi(lo_t), "roiHi": roi(hi_t),
                "robust": roi(lo_t) > 1.0,      # pays for itself at the FLOOR
            })
            print(f"    {metro:11s} {trade:9s} {sum(d[1] for d in detail):>5}/mo  "
                  f"${lo_t:>5.0f}-${hi_t:>5.0f}/mo   {roi(lo_t):>5.1f}x-{roi(hi_t):.0f}x",
                  file=sys.stderr)
    return board


def report(board):
    board.sort(key=lambda r: -r["roiLo"])
    robust = [r for r in board if r["robust"]]
    dep    = [r for r in board if not r["robust"] and r["roiHi"] > 1.0]
    dead   = [r for r in board if r["roiHi"] <= 1.0]
    bar = "=" * 100
    print(bar)
    print("  THE SHORTLIST — everything measured except the one number SD owes us")
    print(bar)
    print(f"  payout band: ${PAYOUT_LO} (sourced floor) .. ${PAYOUT_HI} (sourced typical high)\n")

    def rows(rs, title, note):
        if not rs:
            return
        print(f"  {title}")
        print(f"  {note}\n")
        print(f"    {'METRO':12s} {'TRADE':9s} {'VOL':>6s} {'$/MO @$25':>10s} {'$/MO @$55':>10s} "
              f"{'ROI @$25':>9s} {'ROI @$55':>9s}")
        print("    " + "-" * 76)
        for r in rs:
            print(f"    {r['metro']:12s} {r['trade']:9s} {r['vol']:>6,} "
                  f"{'$'+format(r['lo'],'.0f'):>10s} {'$'+format(r['hi'],'.0f'):>10s} "
                  f"{format(r['roiLo'],'.1f')+'x':>9s} {format(r['roiHi'],'.1f')+'x':>9s}")
        print()

    rows(robust, "ROBUST — pays for itself at the FLOOR of the band.",
         "  The payout does not decide these. They survive the bad Tuesday. BUILD THESE.")
    rows(dep, "PAYOUT-DEPENDENT — only works if a call pays near the TOP of the band.",
         "  We are a new publisher with zero call history. HOLD until Service Direct answers.")
    rows(dead, "DEAD — does not clear cost even at the top of the band.", "")

    if robust:
        b = robust[0]
        print(f"  BUILD FIRST: {b['metro']} {b['trade']}  —  {b['roiLo']:.1f}x even at $25/call")
        for kw, vol, pr, cpc in b["pages"]:
            print(f"     {kw[:42]:42s} {vol:>6,}/mo   P(rank) {pr:>3.0%}   CPC ${cpc:.2f}")
    else:
        print("  NOTHING IS ROBUST. Every market on the board needs a top-of-band payout")
        print("  to work. That is not a decision we get to make -- it is Service Direct's")
        print("  to answer. Hold.")
    print(f"\n  spent: ${BUDGET.spent:.2f}")
    print(bar)


if __name__ == "__main__":
    b = run()
    os.makedirs(os.path.join(HERE, "out"), exist_ok=True)
    json.dump(b, open(os.path.join(HERE, "out", "shortlist.json"), "w"), indent=1)
    report(b)
