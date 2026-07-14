#!/usr/bin/env python
"""
SCOUT — Gates 1, 3 and 4.  (Gate 2, WINNABLE, lives in serp.py)

  GATE 1  BUYER     Is there anyone to sell the call to?      -> else the call earns $0
  GATE 3  VALUABLE  Does the money work?                      -> expected value, honestly
  GATE 4  TRUTHFUL  Can we say anything TRUE about this town? -> else it IS a doorway page

All four must pass. Any failure is fatal and names itself.
"""
import json, os, sys, io



# ===========================================================================
# GATE 1 — BUYER
# ===========================================================================
def gate_buyer(niche, city, buyers=None, book=None, monetization_model="lead_sale"):
    """
    TWO QUESTIONS, AND THEY ARE NOT THE SAME QUESTION.

      (a) IS THERE A DUMP?     Will anyone take this call in this geo?   -> BINARY.
                               No buyer = the call earns $0 = nothing else matters.
      (b) WHAT DO THEY PAY?    -> A PRICE, and a price has PROVENANCE.

    We used to answer both with one invented number, which let a figure I made up walk
    straight into an ROI and out the other side as a build decision. Now (a) gates, and
    (b) is reported with its provenance attached so the ranker can refuse to rank on a
    guess. A market can absolutely pass this gate and still be UNPRICEABLE -- that is a
    real and useful state, and it means "go ask a rep", not "assume $40".
    """
    if monetization_model == "owned_operator":
        return {"pass": True, "priced": False, "payout": None, "notApplicable": True,
                "why": "Owned operator: calls route to this business, so no external call buyer is required."}

    from payouts import load_book, covers, best_buyer, CAN_GATE

    book = book if book is not None else load_book()
    entries = [e for e in book if covers(e, niche, city)]

    # Fixture fallback: candidate files still carry an inline `buyers` list.
    if not entries and buyers:
        entries = [{**b, "buyer": "Service Direct", "payoutPerCall": b["payoutPerCall"],
                    "provenance": "assumed", "source": ""} for b in buyers
                   if covers({"niche": b["niche"], "geos": b["geos"]}, niche, city)]

    # (a) THE GATE — is there anyone to sell to at all?
    if not entries:
        if monetization_model == "hybrid":
            return {"pass": True, "payout": None, "priced": False, "notApplicable": True,
                    "why": "Hybrid operator: no external buyer is configured, so this market is evaluated on direct-service economics."}
        return {"pass": False, "payout": 0, "priced": False, "provenance": None,
                "why": f"NO BUYER for {niche} in {city}. Lead-sale monetization cannot route this call."}

    # (b) THE PRICE — and how much do we actually believe it?
    bid = best_buyer(niche, city, entries, require_gateable=False)
    priced = bid and bid["usable"] and bid["provenance"] in CAN_GATE

    if not priced:
        # A buyer exists. We just have no idea what they pay. Say exactly that, and do
        # NOT hand back a dollar figure that will get multiplied into an ROI.
        return {"pass": True, "payout": 0, "priced": False,
                "provenance": bid["provenance"] if bid else "assumed",
                "unpricedPayout": bid["payout"] if bid else 0,
                "why": f"Buyer exists for {niche} in {city}, but its payout is "
                       f"UNSOURCED. We do not know what this call is worth."}

    return {"pass": True, "payout": bid["payout"], "priced": True,
            "effectivePayout": bid["effectivePayout"], "buyer": bid["buyer"],
            "provenance": bid["provenance"], "source": bid.get("source", ""),
            "alternates": bid.get("alternates", []), "why": bid["why"]}


# ===========================================================================
# GATE 3 — VALUABLE
# ===========================================================================
# HONESTY NOTE, and it matters:
# Our own research REFUTED every public CTR-by-position table (Backlinko, FirstPageSage,
# AWR, Zyppy -- all 0-3). And SISTRIX showed same-position CTR swings 3.4x on SERP layout
# alone. So a point estimate here would be FALSE PRECISION dressed up as analysis.
#
# Instead: state the assumption openly, compute a RANGE, and gate on the LOW end.
# Replace these bands with our OWN Search Console data the moment we have a live site --
# that is the only trustworthy CTR data we will ever have for our own market.
CTR_BANDS = {           # position -> (pessimistic, optimistic).  ASSUMPTION, NOT MEASURED.
    1: (0.15, 0.30),
    2: (0.08, 0.18),
    3: (0.05, 0.12),
    4: (0.03, 0.08),
    5: (0.02, 0.06),
}
LAYOUT_MULT = {         # SERP furniture pushes organic down the page
    "mapPack":    0.55,   # we are GBP-ineligible; the pack eats the top
    "aiOverview": 0.42,   # Ahrefs: ~58% fewer clicks to top organic
    "adsHeavy":   0.80,   # 3+ ads above the fold
}
VISITOR_TO_CALL = (0.10, 0.15)   # Service Direct's own published benchmark
BILLABLE_RATE   = 0.60           # SD: ~60% of calls are monetizable


def gate_valuable(volume, cpc, position, features, payout, build_cost_monthly=25,
                  visitor_to_action=VISITOR_TO_CALL, realization_rate=BILLABLE_RATE,
                  map_pack_multiplier=LAYOUT_MULT["mapPack"]):
    """Expected monthly revenue, as a RANGE. Gate on the pessimistic end."""
    lo_ctr, hi_ctr = CTR_BANDS.get(position, (0.01, 0.03))
    mult = 1.0
    applied = []
    if features.get("mapPack") and map_pack_multiplier is not None:
        mult *= map_pack_multiplier; applied.append("map pack")
    if features.get("aiOverview"):
        mult *= LAYOUT_MULT["aiOverview"]; applied.append("AI Overview")
    if features.get("ads", 0) >= 3:
        mult *= LAYOUT_MULT["adsHeavy"]; applied.append("ads")

    def rev(ctr, conv):
        return volume * ctr * mult * conv * realization_rate * payout

    lo = rev(lo_ctr, visitor_to_action[0])
    hi = rev(hi_ctr, visitor_to_action[1])
    passed = lo >= build_cost_monthly

    why = (f"vol {volume}/mo x CTR@#{position} {lo_ctr:.0%}-{hi_ctr:.0%}"
           + (f" x layout {mult:.2f} ({', '.join(applied)})" if applied else "")
           + f" x action-rate {visitor_to_action[0]:.0%}-{visitor_to_action[1]:.0%}"
             f" x realization {realization_rate:.0%} x USD {payout} "
           + f"=> ${lo:.0f}-${hi:.0f}/mo")
    if not passed:
        why += f".  REJECTED: pessimistic case (${lo:.0f}) does not clear build cost (${build_cost_monthly})."
    if cpc:
        why += f"  [CPC ${cpc} -- advertisers are paying real money here, which the volume tool cannot see]"

    return {"pass": passed, "evLow": round(lo), "evHigh": round(hi), "why": why,
            "assumption": "CTR bands are an ASSUMPTION -- every public CTR table failed "
                          "verification. Replace with our own Search Console data once live."}


# ===========================================================================
# GATE 4 — TRUTHFUL   <- nobody else has this gate
# ===========================================================================
# "Can we acquire enough LOCAL TRUTH to make a page worth reading?"
# If a town has nothing distinctive, the page WILL be a doorway page -- and by Google's
# own policy (and CONTENT_ENGINE.md) we should not build it AT ANY VOLUME.
#
# Cheap probe first: does the town have its own SOURCES of distinctive fact?
# The full fact acquisition (the expensive part) only runs once this passes.
FACT_SOURCES = {
    "ownGovernment":  {"weight": 2, "why": "own village/city .gov -- ordinances, departments"},
    "ownPermitDept":  {"weight": 3, "why": "own building/permit dept -- THE most valuable local fact class"},
    "ownUtility":     {"weight": 3, "why": "own water/sewer utility -- distinct rules, contacts, service map"},
    "septicOrWells":  {"weight": 3, "why": "unsewered areas -- an entirely different trade reality"},
    "censusPlace":    {"weight": 1, "why": "Census place -- housing age, stock, ownership"},
    "distinctGeo":    {"weight": 1, "why": "named neighborhoods / roads / landmarks"},
}
MIN_TRUTH_SCORE = 6


def gate_truthful(city, probe):
    """probe = {"ownGovernment": true, "ownPermitDept": true, ...}"""
    score, have, missing = 0, [], []
    for k, meta in FACT_SOURCES.items():
        if probe.get(k):
            score += meta["weight"]; have.append(f"{k} (+{meta['weight']})")
        else:
            missing.append(k)
    passed = score >= MIN_TRUTH_SCORE
    if passed:
        why = (f"Truth score {score}/{MIN_TRUTH_SCORE} needed. Distinct sources: {', '.join(have)}. "
               f"Enough to write a page that CANNOT be swapped to another town.")
    else:
        why = (f"Truth score {score}, need {MIN_TRUTH_SCORE}. Missing: {', '.join(missing)}. "
               f"REJECTED: too little distinctive local fact -- any page we build here would be "
               f"a template with the town name swapped, i.e. a DOORWAY PAGE. Do not build at any volume.")
    return {"pass": passed, "truthScore": score, "why": why}
