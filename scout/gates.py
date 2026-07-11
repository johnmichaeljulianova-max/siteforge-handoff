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
def gate_buyer(niche, city, buyers):
    """Service Direct must have a buyer for this service in this geo.
    Run this FIRST: it is the cheapest gate, and without it nothing else matters."""
    for b in buyers:
        if b["niche"].lower() == niche.lower() and city.lower() in [c.lower() for c in b["geos"]]:
            return {"pass": True, "payout": b["payoutPerCall"],
                    "why": f"SD buyer active for {b['niche']} in {city} (${b['payoutPerCall']}/call)"}
    return {"pass": False, "payout": 0,
            "why": f"NO Service Direct buyer for {niche} in {city}. "
                   f"Every call we generate earns $0. Nothing else matters."}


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


def gate_valuable(volume, cpc, position, features, payout, build_cost_monthly=25):
    """Expected monthly revenue, as a RANGE. Gate on the pessimistic end."""
    lo_ctr, hi_ctr = CTR_BANDS.get(position, (0.01, 0.03))
    mult = 1.0
    applied = []
    if features.get("mapPack"):
        mult *= LAYOUT_MULT["mapPack"]; applied.append("map pack")
    if features.get("aiOverview"):
        mult *= LAYOUT_MULT["aiOverview"]; applied.append("AI Overview")
    if features.get("ads", 0) >= 3:
        mult *= LAYOUT_MULT["adsHeavy"]; applied.append("ads")

    def rev(ctr, conv):
        return volume * ctr * mult * conv * BILLABLE_RATE * payout

    lo = rev(lo_ctr, VISITOR_TO_CALL[0])
    hi = rev(hi_ctr, VISITOR_TO_CALL[1])
    passed = lo >= build_cost_monthly

    why = (f"vol {volume}/mo x CTR@#{position} {lo_ctr:.0%}-{hi_ctr:.0%}"
           + (f" x layout {mult:.2f} ({', '.join(applied)})" if applied else "")
           + f" x call-rate {VISITOR_TO_CALL[0]:.0%}-{VISITOR_TO_CALL[1]:.0%}"
             f" x billable {BILLABLE_RATE:.0%} x ${payout} "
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
