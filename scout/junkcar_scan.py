#!/usr/bin/env python
"""
THE REAL MARKET SCAN -- geo-scoped demand across 120 US cities.

Everything before this measured the wrong thing. junkcar_towns.py graded markets on
"cash for junk cars {city}", and junkcar_keywords.py then proved that keyword SHAPE is
0.1% of junk-car search volume: the other 99.9% is bare + "near me", which carries no
town name at all. The pilot (junkcar_geo.py) confirmed the damage -- Racine, Gary,
Youngstown and Kenosha all scored a flat ZERO on the place-named keyword and all have
real demand (120-370/mo). Nothing from that scan survives; this replaces it.

Method: hold the seller-intent KEYWORDS fixed, move the LOCATION, and let Google report
how many people search that term FROM each city. $0.09 per market.

The candidate set deliberately tests BOTH demand hypotheses instead of assuming one:
  BIG   -- the 80 largest cities. Absolute demand. The 500k ceiling from the old town
           universe is GONE; it was hiding Detroit, the best market we have measured.
  RUST  -- 40 smaller distressed cities (lowest median income). The pilot found demand
           per capita swings 4.5x and tracks fleet age, not population: Gary (68k pop)
           pulls 54/10k and Flint 43/10k, while Kenosha and Fort Wayne pull ~13. A
           population-ranked list alone would never surface them.
"""
import os, sys, io, json, urllib.request

if (sys.stdout.encoding or "").lower() != "utf-8":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

for line in open(os.path.join(os.path.dirname(HERE), ".env"), encoding="utf-8"):
    line = line.strip()
    if line and not line.startswith("#") and "=" in line:
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip())

from providers import provider   # noqa: E402
from junkcar_towns import short  # noqa: E402  (the ACS name cleaner, already verified)

KW = ["cash for junk cars", "sell my junk car", "we buy junk cars", "junk my car",
      "junk car removal", "cash for junk cars near me", "sell my car for cash",
      "junk car buyers near me", "who buys junk cars", "scrap my car"]
N_BIG, N_RUST = 80, 40
MIN_POP = 50000
ACS = os.path.join(HERE, "cache", "acs_pop_income.json")
OUT = os.path.join(HERE, "out", "junkcar_scan.json")
SKIP = {"02", "15", "72"}                       # AK, HI, PR
FIPS = {"01": "Alabama", "04": "Arizona", "05": "Arkansas", "06": "California",
        "08": "Colorado", "09": "Connecticut", "10": "Delaware",
        "11": "District of Columbia", "12": "Florida", "13": "Georgia", "16": "Idaho",
        "17": "Illinois", "18": "Indiana", "19": "Iowa", "20": "Kansas",
        "21": "Kentucky", "22": "Louisiana", "23": "Maine", "24": "Maryland",
        "25": "Massachusetts", "26": "Michigan", "27": "Minnesota", "28": "Mississippi",
        "29": "Missouri", "30": "Montana", "31": "Nebraska", "32": "Nevada",
        "33": "New Hampshire", "34": "New Jersey", "35": "New Mexico", "36": "New York",
        "37": "North Carolina", "38": "North Dakota", "39": "Ohio", "40": "Oklahoma",
        "41": "Oregon", "42": "Pennsylvania", "44": "Rhode Island",
        "45": "South Carolina", "46": "South Dakota", "47": "Tennessee", "48": "Texas",
        "49": "Utah", "50": "Vermont", "51": "Virginia", "53": "Washington",
        "54": "West Virginia", "55": "Wisconsin", "56": "Wyoming"}


def acs():
    """population + median household income for every US place. Free, cached."""
    if os.path.exists(ACS):
        return json.load(open(ACS, encoding="utf-8"))
    url = ("https://api.census.gov/data/2023/acs/acs5?get=NAME,B01003_001E,B19013_001E"
           "&for=place:*&key=" + os.environ["CENSUS_API_KEY"])
    rows = json.loads(urllib.request.urlopen(url, timeout=180).read().decode())
    out = []
    for r in rows[1:]:
        name, pop, inc, st = r[0], int(r[1] or 0), int(r[2] or 0), r[-2]
        if st in SKIP or st not in FIPS or pop < MIN_POP:
            continue
        city, _ = short(name)
        out.append({"city": city, "state": FIPS[st], "pop": pop,
                    "income": inc if inc > 0 else None})
    os.makedirs(os.path.dirname(ACS), exist_ok=True)
    json.dump(out, open(ACS, "w", encoding="utf-8"), ensure_ascii=False)
    return out


def main():
    places = acs()
    big = sorted(places, key=lambda p: -p["pop"])[:N_BIG]
    chosen = {(p["city"], p["state"]) for p in big}
    rest = [p for p in places if (p["city"], p["state"]) not in chosen and p["income"]]
    rust = sorted(rest, key=lambda p: p["income"])[:N_RUST]
    for p in big:
        p["pool"] = "big"
    for p in rust:
        p["pool"] = "rust"
    cands = big + rust

    print(f"\n  {len(places)} US cities >= {MIN_POP:,} pop")
    print(f"  candidates: {len(big)} BIG (by population) + {len(rust)} RUST "
          f"(lowest median income, pop {min(p['pop'] for p in rust):,}-"
          f"{max(p['pop'] for p in rust):,})")
    print(f"  {len(cands)} calls @ $0.09 = ${len(cands) * 0.09:.2f}\n")

    prov = provider()
    rows, errs = [], []
    for i, p in enumerate(cands, 1):
        loc = f"{p['city']},{p['state']},United States"
        try:
            v = prov.volume(KW, loc)
        except Exception as e:
            errs.append((p["city"], p["state"], str(e)[:70]))
            continue
        tot = sum(k["volume"] for k in v.values())
        rows.append({**p, "geoVol": tot,
                     "per10k": tot / (p["pop"] / 10000),
                     "cpc": max((k["cpc"] or 0) for k in v.values()),
                     "kw": {k: d["volume"] for k, d in v.items()}})
        if i % 20 == 0:
            print(f"    ... {i}/{len(cands)}", flush=True)

    rows.sort(key=lambda r: -r["geoVol"])
    print(f"\n  TOP 45 MARKETS BY REAL (GEO-SCOPED) SELLER DEMAND\n")
    print(f"  {'#':>2s} {'CITY':18s} {'ST':14s} {'POP':>9s} {'VOL/MO':>7s} "
          f"{'PER10K':>7s} {'CPC':>7s} {'POOL':>5s}")
    print("  " + "-" * 78)
    for i, r in enumerate(rows[:45], 1):
        print(f"  {i:>2} {r['city'][:18]:18s} {r['state'][:14]:14s} {r['pop']:>9,} "
              f"{r['geoVol']:>7,} {r['per10k']:>7.1f} ${r['cpc']:>6.2f} {r['pool']:>5s}")

    print("\n  HIGHEST DEMAND PER CAPITA (the markets population alone would hide)")
    print(f"  {'CITY':18s} {'ST':14s} {'POP':>9s} {'VOL/MO':>7s} {'PER10K':>7s}")
    print("  " + "-" * 62)
    for r in sorted(rows, key=lambda r: -r["per10k"])[:15]:
        print(f"  {r['city'][:18]:18s} {r['state'][:14]:14s} {r['pop']:>9,} "
              f"{r['geoVol']:>7,} {r['per10k']:>7.1f}")

    if errs:
        print(f"\n  {len(errs)} markets errored (no Google geo target):")
        for c, s, e in errs[:8]:
            print(f"    {c}, {s}: {e}")
    json.dump(rows, open(OUT, "w", encoding="utf-8"), indent=2, ensure_ascii=False)
    print(f"\n  -> scout/out/junkcar_scan.json  ({len(rows)} markets measured)")


if __name__ == "__main__":
    main()
