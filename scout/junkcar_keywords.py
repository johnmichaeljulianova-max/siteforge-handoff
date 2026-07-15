#!/usr/bin/env python
"""
WHAT DO PEOPLE ACTUALLY TYPE? (keyword discovery, before we grade another market)

The town scan graded every market on "cash for junk cars {city}" / "sell my junk car
{city}" -- two phrasings we MADE UP. It returned 973 dead towns, and that result is only
trustworthy if those two strings are how junk-car intent really surfaces. Two ways it
could be a lie:

  1. WRONG PHRASING. "scrap my car", "we buy junk cars", "who buys cars that don't run"
     are different strings with their own volume. Guessing one phrasing and calling the
     rest of the market dead measures our vocabulary, not the demand.

  2. WRONG SHAPE -- the dangerous one. Nobody in a 40k town types their town's name.
     They type "junk car buyers NEAR ME" and Google resolves the geo. If that is where
     local intent lives, then a zero on "cash for junk cars Sturtevant" says nothing at
     all about whether Sturtevant has sellers, and the whole "999 dead towns" finding is
     an artifact of keyword shape.

So: ask Google Ads for the real related-keyword set (with volumes) instead of inventing
one. $0.09.
"""
import os, sys, io, json, re

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

for line in open(os.path.join(os.path.dirname(HERE), ".env"), encoding="utf-8"):
    line = line.strip()
    if line and not line.startswith("#") and "=" in line:
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip())

from providers import provider  # noqa: E402

SEEDS = ["junk car", "sell my junk car", "cash for junk cars", "scrap my car",
         "we buy junk cars", "junk car removal", "sell car for scrap"]
OUT = os.path.join(HERE, "out", "junkcar_keywords.json")


def main():
    prov = provider()
    ideas = prov.ideas(SEEDS, "United States", limit=700)
    total = sum(k["volume"] for k in ideas)
    print(f"\n  {len(ideas)} related keywords, {total:,} combined US searches/mo\n")

    print("  TOP 35 KEYWORDS PEOPLE ACTUALLY TYPE")
    print(f"  {'KEYWORD':44s} {'VOL':>7s} {'CPC':>7s}")
    print("  " + "-" * 62)
    for k in ideas[:35]:
        print(f"  {k['keyword'][:44]:44s} {k['volume']:>7,} ${k['cpc']:>6.2f}")

    # How does local intent actually surface? Bucket every keyword by SHAPE.
    near = re.compile(r"\bnear me\b|\bnearby\b|\baround me\b", re.I)
    # a city/state name in the keyword: any capitalized-ish token that is not a stopword
    # is unreliable, so instead test against the real place list we already have
    places = json.load(open(os.path.join(HERE, "out", "junkcar_places.json"),
                            encoding="utf-8"))
    names = set()
    for p in places:
        n = p["name"].split(",")[0]
        for suf in (" city", " town", " village", " CDP", " borough", " municipality"):
            if n.endswith(suf):
                n = n[: -len(suf)]
        names.add(n.strip().lower())
    STATES = {"alabama", "alaska", "arizona", "arkansas", "california", "colorado",
              "connecticut", "delaware", "florida", "georgia", "hawaii", "idaho",
              "illinois", "indiana", "iowa", "kansas", "kentucky", "louisiana", "maine",
              "maryland", "massachusetts", "michigan", "minnesota", "mississippi",
              "missouri", "montana", "nebraska", "nevada", "ohio", "oklahoma", "oregon",
              "pennsylvania", "tennessee", "texas", "utah", "vermont", "virginia",
              "washington", "wisconsin", "wyoming"}

    def has_place(kw):
        low = kw.lower()
        return any(f" {n}" in f" {low}" for n in names if len(n) > 4) or \
            any(s in low for s in STATES)

    buckets = {"near me": [], "place-named": [], "bare / no geo": []}
    for k in ideas:
        if near.search(k["keyword"]):
            buckets["near me"].append(k)
        elif has_place(k["keyword"]):
            buckets["place-named"].append(k)
        else:
            buckets["bare / no geo"].append(k)

    print("\n  HOW LOCAL INTENT ACTUALLY SURFACES -- volume by keyword SHAPE")
    print(f"  {'SHAPE':16s} {'KEYWORDS':>9s} {'VOLUME/MO':>11s} {'SHARE':>7s}")
    print("  " + "-" * 48)
    for name, ks in sorted(buckets.items(), key=lambda x: -sum(k["volume"] for k in x[1])):
        v = sum(k["volume"] for k in ks)
        print(f"  {name:16s} {len(ks):>9,} {v:>11,} {v / max(total, 1):>6.0%}")

    print("\n  biggest 'near me' terms (these carry local intent WITHOUT a town name):")
    for k in buckets["near me"][:10]:
        print(f"    {k['keyword'][:44]:44s} {k['volume']:>7,} ${k['cpc']:>6.2f}")

    print("\n  biggest place-named terms (the shape our town scan assumed):")
    for k in buckets["place-named"][:10]:
        print(f"    {k['keyword'][:44]:44s} {k['volume']:>7,} ${k['cpc']:>6.2f}")

    json.dump({"ideas": ideas, "buckets": {k: v for k, v in buckets.items()}},
              open(OUT, "w", encoding="utf-8"), indent=2, ensure_ascii=False)
    print(f"\n  -> scout/out/junkcar_keywords.json")


if __name__ == "__main__":
    main()
