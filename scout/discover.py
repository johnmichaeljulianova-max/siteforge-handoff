#!/usr/bin/env python
"""
DISCOVER — stop validating my guesses; go FIND the market.

    python scout/discover.py "Phoenix,Arizona,United States" phoenix

THE GAP THIS CLOSES
-------------------
Everything on every board so far came from ME TYPING A KEYWORD IN. "plumber milwaukee".
"drain cleaning racine wi". If the best market in the country is "sewer line replacement
tampa" or "slab leak repair phoenix", we would never have found it -- because I never
thought of it. That is not a niche HUNTER. It is a niche GRADER, and it can only ever
be as good as my imagination, which has already been wrong about volume (10 vs 320),
about ServPro, and about Wisconsin.

Discovery costs $0.012 a request. We have been guessing to save a penny.

HOW IT WORKS
------------
  1. SEED with the verticals Service Direct ACTUALLY BUYS (their own published list --
     no point discovering a market with nobody to sell the call to).
  2. EXPAND each seed with DataForSEO Labs keyword_ideas -> hundreds of real keywords
     people actually type, with real volume and real CPC.
  3. FILTER to LOCAL COMMERCIAL INTENT. "how to unclog a drain" is a person with a
     coat hanger, not a person with a credit card. We want the ones about to dial.
  4. RANK by volume x CPC. CPC is the market's own estimate of what a click is worth,
     so volume x CPC is the closest free proxy for "how much money moves through this
     keyword" -- and it is exactly the axis I kept guessing at.

What comes out is a CANDIDATE UNIVERSE, not a decision. decide.py still has to gate it
on WINNABLE (SERP + authority), PAYS (buyer book) and TRUTHFUL (Census).
"""
import json, os, re, sys, io

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
if __name__ == "__main__":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

from providers import DataForSEO, BUDGET

# Service Direct's OWN published buy-list. Discovering a market they don't buy is a
# market that earns $0 no matter how good it looks.
# https://servicedirect.com/pay-per-lead-affiliate-program/
SD_VERTICALS = [
    "plumber", "drain cleaning", "water heater", "sewer repair",
    "hvac repair", "furnace repair", "air conditioning repair",
    "roofing", "roof repair", "electrician", "window replacement",
    "pest control", "siding", "mold remediation", "appliance repair",
    "locksmith", "flooring", "water damage restoration", "solar",
    "handyman", "remodeling", "towing", "auto glass",
]

# A person typing this is holding a phone, not a coat hanger.
BUYER_INTENT = re.compile(
    r"\b(near me|company|companies|service|services|contractor|contractors|repair|"
    r"replacement|install|installation|emergency|24 hour|same day|cost|price|quote|"
    r"estimate|professional|local|best|top)\b", re.I)

# A person typing this wants a YouTube video, not an invoice.
DIY_INTENT = re.compile(
    r"\b(how to|diy|yourself|homemade|home remedy|what is|why does|why is|vs|"
    r"meaning|definition|salary|jobs|hiring|career|school|training|license|"
    r"licence|reddit|youtube|free|cheap)\b", re.I)


class Labs(DataForSEO):
    # NOTE: DataForSEO Labs keyword_ideas is COUNTRY-LEVEL ONLY -- it rejects a city
    # location_code (40501). We need CITY volume, so we use the Google Ads Keyword
    # Planner endpoint instead. $0.09 a call, and it returns ~3,000 ideas.
    COST = {**DataForSEO.COST, "keyword_ideas": 0.09}

    def keyword_ideas(self, seeds, location, limit=None):
        """Real keywords real people type -- not the ones I imagined."""
        ck = f"ideas:{','.join(sorted(seeds))}:{location}"
        from providers import _cache_get, _cache_put
        hit = _cache_get("ideas", ck)
        if hit:
            return hit["data"]
        res = self._post_all("/keywords_data/google_ads/keywords_for_keywords/live",
                             {"keywords": seeds, "location_name": location,
                              "language_code": "en", "sort_by": "search_volume"},
                             cost=self.COST["keyword_ideas"],
                             what=f"ideas:{len(seeds)} seeds")
        out = [{"keyword": x.get("keyword"),
                "volume": x.get("search_volume") or 0,
                "cpc": x.get("cpc") or 0.0,
                "competition": x.get("competition")}
               for x in res if x.get("keyword")]
        return _cache_put("ideas", ck, out)["data"]


def classify_intent(kw):
    if DIY_INTENT.search(kw):
        return "DIY"
    if BUYER_INTENT.search(kw):
        return "BUYER"
    return "NEUTRAL"


def hunt(location, city_token, min_vol=100, seeds=None):
    p = Labs()
    seeds = seeds or SD_VERTICALS
    found = []
    # keyword_ideas takes a handful of seeds per call; batch them.
    for i in range(0, len(seeds), 6):
        batch = seeds[i:i + 6]
        try:
            found += p.keyword_ideas(batch, location)
        except Exception as e:
            print(f"  ! seeds {batch[0]}...: {e}", file=sys.stderr)

    # dedupe, filter, score
    seen, rows = set(), []
    for k in found:
        kw = (k["keyword"] or "").lower()
        if not kw or kw in seen:
            continue
        seen.add(kw)
        if k["volume"] < min_vol:
            continue
        intent = classify_intent(kw)
        if intent == "DIY":
            continue
        # LOCAL. The request is already location-scoped, so a BARE "plumber" here means
        # "people in Phoenix searching 'plumber'" -- which is a local query Google
        # localises, and it turned out to be BIGGER than the city-qualified one I had
        # been hand-typing. Do not throw those away.
        local = (city_token.lower() in kw or "near me" in kw
                 or any(v.split()[0] in kw for v in SD_VERTICALS))
        rows.append({**k, "intent": intent, "local": local,
                     "money": k["volume"] * (k["cpc"] or 0)})
    rows.sort(key=lambda r: -r["money"])

    # CLUSTER. Google Ads reports one underlying query under many aliases:
    #   "ac repair near me" / "air conditioner repair near me" / "repair air conditioner
    #    near me" / "aircon repair near me"  -- all 2,400/mo, all $97.75 CPC.
    # They are ONE cluster, not eight keywords. Summing them would 8x-overcount the
    # volume of the single most valuable market in Phoenix, and we would have "found"
    # a market four times bigger than it is. Key on (volume, cpc) -- identical numbers
    # to the cent means Google is describing the same demand.
    clusters = {}
    for r in rows:
        k = (r["volume"], round(r["cpc"], 2))
        if k not in clusters:
            clusters[k] = {**r, "aliases": []}
        else:
            clusters[k]["aliases"].append(r["keyword"])
    out = sorted(clusters.values(), key=lambda r: -r["money"])
    return out


def main():
    if len(sys.argv) < 3:
        print(__doc__); sys.exit(1)
    loc, tok = sys.argv[1], sys.argv[2]
    rows = hunt(loc, tok)
    localr = [r for r in rows if r["local"]]

    bar = "=" * 92
    print(bar)
    print(f"  DISCOVERED — {loc.split(',')[0]}   (keywords I never would have typed)")
    print(bar)
    print(f"  {len(rows)} commercial keywords >=100/mo   |   {len(localr)} explicitly local\n")
    print(f"  {'KEYWORD':40s} {'VOL/MO':>7s} {'CPC':>8s} {'VOL x CPC':>10s}")
    print("  " + "-" * 88)
    for r in localr[:22]:
        n = len(r.get("aliases", []))
        tag = f"  (+{n} aliases)" if n else ""
        print(f"  {r['keyword'][:40]:40s} {r['volume']:>7,} ${r['cpc']:>7.2f} "
              f"${r['money']:>9,.0f}{tag}")
    print("  " + "-" * 88)
    print(f"\n  spent: ${BUDGET.spent:.3f}")
    os.makedirs(os.path.join(HERE, "out"), exist_ok=True)
    out = os.path.join(HERE, "out", f"discovered-{tok}.json")
    json.dump(rows, open(out, "w", encoding="utf-8"), indent=1)
    print(f"  -> {out}")
    print(bar)


if __name__ == "__main__":
    main()
