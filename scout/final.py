#!/usr/bin/env python
"""
THE LOOP — every trade, every metro with a buyer. No pre-selection.

    python scout/final.py

I nearly rigged this. I narrowed the hunt to RESTORATION because Service Direct's demand
data showed it pays 10-100x everything else -- and that is picking on ONE axis, which is
the exact error I have made all day in the other direction (Houston plumbing: huge volume,
$9/call). Money per difficulty needs BOTH, plus the thing neither axis shows:

    restoration   HIGH payout ($280-1675/call)   LOW volume  (~1-4 calls/mo)
    plumbing/hvac LOW payout  ($9-107/call)      HIGH volume (~10-60 calls/mo)

A market is the PRODUCT. So we run every trade in every metro where Service Direct
actually has an advertiser, and we let the arithmetic pick.

GATES (all measured, nothing invented):
  BUYER     SD's own per-zip advertiser data. No advertiser = $0 at any ranking.
  PAYS      their advertiser CPL x the spread solved from their own two published
            plumbing numbers. GATED ON THE FLOOR (0.43) -- a new publisher with no call
            history gets the bad Tuesday, not the Los Angeles moment.
  VOLUME    DataForSEO, keywords DISCOVERED not typed by me.
  WINNABLE  real SERP + free OpenPageRank authority on every page-1 slot.
"""
import json, os, sys, io, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
if __name__ == "__main__":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

from providers import DataForSEO, provider, BUDGET, BudgetExceeded
from serp import assess, authority_map
from discover import Labs, classify_intent
from demand_sd import payout, cpl

BILLABLE, CTR, MAP, CALL = 0.60, 0.15, 0.55, 0.10
BUILD, RUN_MO, HORIZON = 200, 5, 24
CALLS_FLOOR = 0.8      # below ~1 billable call/month a bad month is simply $0.

LOCS = {
    "Denver": "Denver,Colorado,United States",
    "Los Angeles": "Los Angeles,California,United States",
    "San Diego": "San Diego,California,United States",
    "Salt Lake City": "Salt Lake City,Utah,United States",
    "Seattle": "Seattle,Washington,United States",
    "Austin": "Austin,Texas,United States",
    "Boston": "Boston,Massachusetts,United States",
    "Dallas": "Dallas,Texas,United States",
    "Atlanta": "Atlanta,Georgia,United States",
    "Phoenix": "Phoenix,Arizona,United States",
    "Minneapolis": "Minneapolis,Minnesota,United States",
    "Portland": "Portland,Oregon,United States",
    "Las Vegas": "Las Vegas,Nevada,United States",
    "Tampa": "Tampa,Florida,United States",
    "Charlotte": "Charlotte,North Carolina,United States",
    "Houston": "Houston,Texas,United States",
    "Nashville": "Nashville,Tennessee,United States",
    "Kansas City": "Kansas City,Missouri,United States",
}

# EVERY trade Service Direct buys that we can seed keywords for.
TRADE_SEEDS = {
    "water damage":     ["water damage restoration", "flood damage repair", "water removal"],
    "fire damage":      ["fire damage restoration", "smoke damage repair"],
    "mold":             ["mold removal", "mold remediation"],
    "plumbing":         ["plumber", "drain cleaning", "water heater repair"],
    "hvac":             ["ac repair", "air conditioning repair"],
    "heating":          ["furnace repair", "heating repair"],
    "roofing":          ["roofing", "roof repair"],
    "pest":             ["pest control", "exterminator"],
    "garage door":      ["garage door repair"],
    "electrician":      ["electrician"],
    "locksmith":        ["locksmith"],
    "appliance repair": ["appliance repair"],
}
# words that mark a keyword as belonging to a trade
TRADE_WORDS = {
    "water damage": ("water damage", "flood", "water restoration", "water removal"),
    "fire damage":  ("fire damage", "smoke damage"),
    "mold":         ("mold",),
    "plumbing":     ("plumb", "drain", "water heater", "sewer", "rooter"),
    "hvac":         ("ac repair", "air condition", "aircon", "a/c", "hvac"),
    "heating":      ("furnace", "heating repair", "heater repair"),
    "roofing":      ("roof",),
    "pest":         ("pest", "exterminat", "termite", "bed bug", "rodent"),
    "garage door":  ("garage door",),
    "electrician":  ("electrician", "electrical"),
    "locksmith":    ("locksmith", "lockout"),
    "appliance repair": ("appliance", "refrigerator repair", "washer repair", "dryer repair"),
}


def trade_of(kw):
    kw = kw.lower()
    # order matters: 'water heater' is plumbing, not water damage
    for t in ("water damage", "fire damage", "mold", "heating", "hvac", "plumbing",
              "roofing", "pest", "garage door", "electrician", "locksmith",
              "appliance repair"):
        if any(w in kw for w in TRADE_WORDS[t]):
            if t == "water damage" and "water heater" in kw:
                continue
            return t
    return None


def run():
    p, labs, prov = DataForSEO(), Labs(), provider()
    board = []
    seeds = [s for v in TRADE_SEEDS.values() for s in v]

    for metro, loc in LOCS.items():
        ideas = []
        try:
            for i in range(0, len(seeds), 8):
                ideas += labs.keyword_ideas(seeds[i:i + 8], loc)
        except BudgetExceeded as e:
            print(f"  ! {e}", file=sys.stderr); break
        except Exception as e:
            print(f"  ! {metro}: {e}", file=sys.stderr); continue

        # cluster, filter, bucket by trade
        seen, by_trade = set(), {}
        for r in ideas:
            kw = (r["keyword"] or "").lower()
            if r["volume"] < 100 or classify_intent(kw) == "DIY":
                continue
            k = (r["volume"], round(r["cpc"] or 0, 2))
            if k in seen:
                continue
            seen.add(k)
            t = trade_of(kw)
            if not t:
                continue
            by_trade.setdefault(t, []).append(r)

        for trade, kws in by_trade.items():
            pay_lo, pay_hi, why = payout(trade, metro)
            if not pay_lo:                       # NO ADVERTISER -> $0 at any ranking
                continue
            kws.sort(key=lambda r: -(r["volume"] * (r["cpc"] or 0)))
            pages, lo_t, hi_t, calls = [], 0.0, 0.0, 0.0
            for c in kws[:4]:
                try:
                    s = p.serp(c["keyword"], loc)
                except BudgetExceeded:
                    break
                except Exception:
                    continue
                a = assess(s, trade, authority_map(s, prov))
                if not a["pass"]:
                    continue
                mult = MAP if s["features"].get("mapPack") else 1.0
                base = c["volume"] * CTR * mult * CALL * BILLABLE * a["pRank"]
                lo_t += base * pay_lo; hi_t += base * pay_hi; calls += base
                pages.append({"kw": c["keyword"], "vol": c["volume"],
                              "pRank": a["pRank"], "grade": a["grade"]})
                time.sleep(0.4)
            if not pages:
                continue
            gross = lo_t * max(0, HORIZON - 9)
            cost = BUILD + RUN_MO * HORIZON
            board.append({
                "metro": metro, "trade": trade, "pages": pages,
                "payLo": round(pay_lo), "payHi": round(pay_hi),
                "vol": sum(pg["vol"] for pg in pages),
                "calls": calls, "lo": lo_t, "hi": hi_t,
                "roi": (gross - cost) / cost,
                "thin": calls < CALLS_FLOOR,
            })
            print(f"    {metro:14s} {trade:16s} {sum(pg['vol'] for pg in pages):>6}/mo  "
                  f"${round(pay_lo):>5}/call  {calls:>4.1f} calls/mo  ${lo_t:>6.0f}-${hi_t:>6.0f}/mo",
                  file=sys.stderr)
    board.sort(key=lambda r: -r["lo"])
    return board


if __name__ == "__main__":
    b = run()
    os.makedirs(os.path.join(HERE, "out"), exist_ok=True)
    json.dump(b, open(os.path.join(HERE, "out", "final-all.json"), "w"), indent=1)
    print(f"\n  spent ${BUDGET.spent:.2f}  -> scout/out/final-all.json")
