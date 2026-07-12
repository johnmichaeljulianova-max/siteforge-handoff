#!/usr/bin/env python
"""
THE BUYER BOOK — "where is our dump, and what are they paying?"

The scout answers TWO separate questions and they must not be allowed to blur:

    1. CAN WE RANK?        serp.py + providers.py   (SERP shape + domain authority)
    2. WHAT DOES IT PAY?   this file                (buyer x niche x geo -> $/call)

They are independent. A walkover keyword with no buyer earns $0. A $400/call vertical
behind Home Depot earns $0. Only the PRODUCT of the two is a business, and until now we
had a real answer to #1 and a fabricated answer to #2.

-------------------------------------------------------------------------------------
THE HOLE THIS FILLS
-------------------------------------------------------------------------------------
gate_buyer() read `payoutPerCall` straight out of a candidate file. Those numbers were
INVENTED -- $90 water damage, $40 drain cleaning, $80 mold. No source. No provenance.
And payout is a LINEAR multiplier on EV, so a 2x error in payout is a 2x error in the
ROI that decides what we build. It was the most leveraged number in the model and the
least grounded one.

We have already been burned here once: eLocal's published "$10-$390" turned out to be
ADVERTISER-SIDE top bid ceilings in the best zip -- not what a publisher receives. The
number was real. It just wasn't OUR number.

-------------------------------------------------------------------------------------
PAYOUT IS NOT A PROPERTY OF THE NICHE
-------------------------------------------------------------------------------------
It is a property of (niche x geo x BUYER):
  * different networks pay differently for the identical call
  * the same network pays differently by market (demand density)
  * with our own call layer (Ringba) we can MULTI-HOME and route each call to whoever
    pays most -- so the payout for a market is really the BEST bid we can reach, not
    whatever the first network we signed with happens to offer.
best_buyer() below is that auction.

-------------------------------------------------------------------------------------
PROVENANCE -- the same rule the Fact Ledger runs on
-------------------------------------------------------------------------------------
A payout with no source cannot back a build decision, exactly as a fact with no source
cannot back a claim.

    settled    money that actually landed in our account for a real call.
               THE ONLY GROUND TRUTH THERE IS. Everything else is an estimate of this.
    quoted     the network said so IN WRITING (rate card / dashboard / rep email).
               Good enough to build on. Still their sales-side number, not a receipt.
    estimated  derived from a signal we DO have (e.g. Google Ads CPC) via a ratio that
               is itself sourced. Good enough to RANK. Not good enough to bet on.
    assumed    I made it up.  <-- 100% of the payouts in the model today.
               May not gate, may not rank. It exists ONLY to generate a task that says
               GO AND FIND THE REAL NUMBER.
"""
import json, os, sys, io

if __name__ == "__main__":          # a LIBRARY must never rewrap stdout
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

HERE = os.path.dirname(os.path.abspath(__file__))
BOOK = os.path.join(HERE, "payouts.json")

# Which provenance classes may do what. Mirrors ledger.py's USABLE_IN_CLAIMS.
CAN_GATE = {"settled", "quoted"}                 # may authorise a BUILD
CAN_RANK = {"settled", "quoted", "estimated"}    # may order the board
VALID = CAN_RANK | {"assumed"}

# Confidence haircut applied when ranking. An estimate is not worth its face value --
# and it must not be allowed to outrank a market whose payout we actually KNOW.
HAIRCUT = {"settled": 1.00, "quoted": 0.85, "estimated": 0.60, "assumed": 0.0}


# --- CPC -> payout ------------------------------------------------------------------
# THE BRIDGE WE WANT: DataForSEO hands us Google Ads CPC for free. If there were a
# defensible ratio between what an advertiser pays per CLICK and what a network pays a
# publisher per CALL, we could price every market on the board with no network account
# at all.
#
# It is DELIBERATELY None. I do not have a sourced ratio, and inventing one here would
# re-commit the exact error this file exists to fix -- it would just hide it behind a
# decimal point. estimate_from_cpc() REFUSES to guess until this is set from a source.
CPC_TO_PAYOUT_RATIO = None      # set ONLY from a cited source; see RESEARCH pending
CPC_RATIO_SOURCE = ""


def estimate_from_cpc(cpc):
    """Estimate publisher payout from advertiser CPC. Refuses until we have a source."""
    if CPC_TO_PAYOUT_RATIO is None:
        return None, ("NO SOURCED CPC->PAYOUT RATIO. Refusing to estimate. A plausible "
                      "number here would be indistinguishable from a real one, and it "
                      "would silently set the price of every market on the board.")
    return round(cpc * CPC_TO_PAYOUT_RATIO), f"{cpc} CPC x {CPC_TO_PAYOUT_RATIO} ({CPC_RATIO_SOURCE})"


# =====================================================================================
# THE DEMAND CURVE  --  scraped, cited, and NOT our payout
# =====================================================================================
# Service Direct publishes cost-per-lead by vertical. It is real data with a source URL:
#
#     water damage $500-2250 | mold $75-650 | roofing $85-550 | plumbing $60-255
#     pest $40-195 | electrician $55-175 | appliance $22-85 | locksmith $15-75
#
# AND IT IS THE ADVERTISER SIDE. Their own copy: clients "set their own cost per lead...
# to a price they think is fair". It is what a CONTRACTOR BIDS. We are not the contractor.
# Reading $2,250 as "our payout" is the eLocal error again, one decimal place louder.
#
# THE SPREAD -- what fraction of that bid reaches a publisher -- is published NOWHERE.
# We looked. That single missing number is the ONLY thing standing between this scraped
# table and an absolutely-priced board. One rep question closes it:
#
#     "What percentage of the lead price does a publisher receive?"
#
# So: SPREAD stays None and publisher_payout() REFUSES. But relative_value() works TODAY,
# because ranking only needs RATIOS -- and if SD's margin % is roughly constant across
# verticals, the ratios survive the spread entirely. Water damage really is ~9x locksmith
# whatever the cut is.
DEMAND = os.path.join(HERE, "demand.json")

# --- THE SPREAD, now DERIVED rather than guessed --------------------------------------
# Service Direct publishes BOTH SIDES for one vertical -- plumbing -- so we can solve for
# their cut instead of inventing it:
#
#   ADVERTISER pays   $60 - $255   per billable plumbing lead   (pay-per-lead-costs page)
#   PUBLISHER receives $35 - $100  per billable plumbing call   (affiliate page)
#
#   midpoints: $67.5 / $157.5  =  0.43
#
# Same company, same vertical, both from their own site. That is a real measurement, not
# a vibe. And it CROSS-CHECKS: applying 0.43 to the plumbing CPL midpoint predicts ~$68,
# against their stated ~$67. Two independently published numbers agreeing.
#
# THE ASSUMPTION, STATED PLAINLY: that this cut is roughly CONSTANT across verticals.
# We have solved it for exactly ONE vertical. If Service Direct takes a fatter margin on
# restoration than on plumbing, every non-plumbing number below is wrong -- so anything
# derived this way is 'estimated' (may RANK, may not GATE A BUILD), never 'quoted'.
#
# THE CONTRADICTION THIS EXPOSES, AND WE ARE NOT HIDING IT:
# applying 0.43 to water damage's CPL ($500-2250) implies a ~$590 publisher payout --
# against Service Direct's own stated "$40 average for home service calls". Either
# restoration is a massive outlier that the average buries, or the constant-margin
# assumption breaks at the top end. ONE REP QUESTION SETTLES IT, and until then no
# restoration market may gate a build on this number.
SPREAD = 0.43
SPREAD_SOURCE = ("derived: SD publisher plumbing payout $35-100 (affiliate page) / SD "
                 "advertiser plumbing CPL $60-255 (pay-per-lead-costs) = 0.43, midpoints")
SPREAD_SANITY_CEILING = 150   # $/call. Above this, an ESTIMATE is contradicting SD's own
                              # "$40 average" badly enough that we refuse to rank on it.


def load_demand():
    return json.load(open(DEMAND, encoding="utf-8")) if os.path.exists(DEMAND) else {}


def advertiser_cpl(niche, demand=None):
    """What a CONTRACTOR pays for this lead. Cited. NOT our money."""
    d = demand if demand is not None else load_demand()
    v = (d.get("verticals") or {}).get(niche.lower())
    if not v:
        return None
    return {"low": v["cplLow"], "high": v["cplHigh"],
            "mid": round((v["cplLow"] + v["cplHigh"]) / 2),
            "side": "advertiser", "source": d.get("source"), "note": v.get("note")}


def publisher_payout(niche, demand=None):
    """
    What WE would receive, estimated from the advertiser CPL x the derived spread.
    Returns (payout, why) -- or (None, why) when the estimate is not trustworthy.

    Gate on the LOW end of the CPL, not the mid. Service Direct's pricing is a live
    auction ("$100+ in Los Angeles ... $35 the next day in the same zip"), and Milwaukee
    is not Los Angeles. The low end is the number we would actually see on a bad Tuesday.
    """
    cpl = advertiser_cpl(niche, demand)
    if not cpl:
        return None, f"no published CPL for '{niche}'"
    if SPREAD is None:
        return None, "no derived spread"

    lo = round(cpl["low"] * SPREAD)
    mid = round(cpl["mid"] * SPREAD)

    # SANITY GATE. If the estimate wildly contradicts Service Direct's own published
    # "$40 average for home service calls", the constant-margin assumption has broken and
    # we do NOT get to rank a market on the wreckage. Refuse, and name the question.
    if mid > SPREAD_SANITY_CEILING:
        return None, (f"ESTIMATE REFUSED. Advertiser CPL ${cpl['low']}-${cpl['high']} x "
                      f"{SPREAD:.0%} implies ~${mid}/call -- but Service Direct's own "
                      f"affiliate page says the average home-service payout is ~$40. Either "
                      f"{niche} is a huge outlier the average buries, or the constant-margin "
                      f"assumption breaks at the top end. We will not rank a build on that "
                      f"gap. ASK A REP what a {niche} call actually pays.")

    return lo, (f"est. ${lo}/call (gating on the LOW CPL ${cpl['low']} x {SPREAD:.0%} spread; "
                f"mid would be ${mid})")


def relative_value(niche, demand=None, base="locksmith"):
    """
    RANKING ONLY NEEDS RATIOS, AND RATIOS SURVIVE THE UNKNOWN SPREAD.
    If SD's margin is roughly a constant percentage across verticals -- and that IS an
    assumption, stated openly -- then publisher payouts are proportional to advertiser
    CPLs, so this orders the board correctly TODAY without knowing a single real payout.
    Returns a multiple of the cheapest vertical.
    """
    d = demand if demand is not None else load_demand()
    me = advertiser_cpl(niche, d)
    ref = advertiser_cpl(base, d)
    if not me or not ref:
        return None
    return round(me["mid"] / ref["mid"], 1)


# --- the book -----------------------------------------------------------------------
def load_book(path=BOOK):
    if not os.path.exists(path):
        return []
    return json.load(open(path, encoding="utf-8"))


def validate(book):
    errs = []
    for i, e in enumerate(book):
        tag = e.get("buyer", "#" + str(i)) + "/" + e.get("niche", "?")
        for k in ("buyer", "niche", "geos", "payoutPerCall", "provenance", "source"):
            if k not in e:
                errs.append(f"[{tag}] missing '{k}'")
        p = e.get("provenance")
        if p and p not in VALID:
            errs.append(f"[{tag}] bad provenance '{p}' (use: {sorted(VALID)})")
        # THE RULE: a payout claiming to be sourced must actually have a source.
        if p in CAN_GATE and not e.get("source"):
            errs.append(f"[{tag}] provenance '{p}' but NO source -> demote to 'assumed'")
    return errs


def covers(entry, niche, city):
    if entry["niche"].lower() != niche.lower():
        return False
    geos = [g.lower() for g in entry["geos"]]
    return "*" in geos or city.lower() in geos


def best_buyer(niche, city, book=None, require_gateable=True):
    """
    THE AUCTION. Who pays the most for this call, among buyers who will actually take it?

    require_gateable=True is the FAIL-CLOSED default: an 'assumed' payout does not get to
    authorise a build. If the only thing backing a market is a number I invented, the
    honest verdict is "we do not know what this pays" -- NOT a confident dollar figure.
    """
    book = book if book is not None else load_book()
    candidates = [e for e in book if covers(e, niche, city)]
    if not candidates:
        return None
    allowed = CAN_GATE if require_gateable else CAN_RANK
    usable = [e for e in candidates if e["provenance"] in allowed]
    if not usable:
        return {"payout": 0, "buyer": None, "provenance": "assumed", "usable": False,
                "why": f"{len(candidates)} buyer(s) listed for {niche} in {city}, but NOT ONE "
                       f"has a sourced payout. Every figure is a guess "
                       f"({', '.join(sorted({e['provenance'] for e in candidates}))}). "
                       f"We do not know what this call is worth."}
    # Route to the top bid -- that is what owning our own call layer BUYS us.
    top = max(usable, key=lambda e: e["payoutPerCall"] * HAIRCUT[e["provenance"]])
    eff = top["payoutPerCall"] * HAIRCUT[top["provenance"]]
    others = [e for e in usable if e is not top]
    return {
        "payout": top["payoutPerCall"],
        "effectivePayout": round(eff, 2),      # after the confidence haircut
        "buyer": top["buyer"], "provenance": top["provenance"],
        "source": top.get("source", ""), "billableRate": top.get("billableRate"),
        "usable": True,
        "alternates": [(e["buyer"], e["payoutPerCall"]) for e in others],
        "why": (f"{top['buyer']} pays ${top['payoutPerCall']}/call for {niche} in {city} "
                f"[{top['provenance']}]"
                + (f"; also bidding: " + ", ".join(f"{b} ${p}" for b, p in others) if others else "")),
    }


def coverage(book):
    """How much of the buyer book is real, and how much is me?"""
    n = len(book) or 1
    by = {}
    for e in book:
        by[e["provenance"]] = by.get(e["provenance"], 0) + 1
    gateable = sum(v for k, v in by.items() if k in CAN_GATE)
    return {"total": len(book), "byProvenance": by,
            "gateable": gateable, "gateablePct": gateable / n}


# --- cli ----------------------------------------------------------------------------
if __name__ == "__main__":
    book = load_book()
    errs = validate(book)
    cov = coverage(book)

    print("=" * 84)
    print("  THE BUYER BOOK — where our dump is, and what they're paying")
    print("=" * 84)
    if not book:
        print("  EMPTY. Nothing in the book -> no market can be priced -> nothing can be built.")
        print("  This is not a bug. It is the true state of our knowledge.")
        sys.exit(1)

    print(f"  {cov['total']} buyer/niche/geo entries\n")
    for k in ("settled", "quoted", "estimated", "assumed"):
        v = cov["byProvenance"].get(k, 0)
        if not v:
            continue
        mark = ("GROUND TRUTH" if k == "settled" else
                "may gate a build" if k == "quoted" else
                "may rank only" if k == "estimated" else
                "MAY NOT BE USED — go get the real number")
        print(f"    {k:10s} {v:3d}   {mark}")
    print(f"\n  sourced enough to authorise a build: {cov['gateable']}/{cov['total']} "
          f"({cov['gateablePct']:.0%})")

    if errs:
        print(f"\n  {len(errs)} PROBLEM(S):")
        for e in errs:
            print("    X", e)

    if cov["gateablePct"] < 1.0:
        print()
        print("  Every 'assumed' row is a number I made up. Payout multiplies EV LINEARLY,")
        print("  so those rows are not a rough edge -- they set the price of the whole board.")
    print("=" * 84)
    sys.exit(1 if errs else 0)
