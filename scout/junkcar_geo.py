#!/usr/bin/env python
"""
GEO-SCOPED DEMAND -- the test that decides whether towns are real.

junkcar_keywords.py proved the town scan asked the wrong question. Place-named keywords
("cash for junk cars Racine") are 0.1% of all junk-car search volume. The other 99.9% is
bare and "near me" -- strings with NO town in them, which Google resolves to wherever the
searcher is standing. So a zero on "cash for junk cars Racine" never meant Racine has no
sellers; it meant Racine's sellers don't type "Racine".

This asks the right question: hold the KEYWORD fixed and move the LOCATION. Google Ads
reports volume for a term as searched FROM a given geo, so "cash for junk cars" scoped to
Racine, Wisconsin is Racine's actual demand -- the number the previous scan could not see.

Seller intent only. "junk yard near me" is the single biggest term (550k/mo) and it is
DELIBERATELY EXCLUDED: that is someone hunting a fender or an address to drive to, not
someone selling a dead car. We are paid for seller leads, so parts intent would drown the
ranking in the wrong buyers.

$0.09 per market (one call carries all the keywords).
"""
import os, sys, io, json

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

for line in open(os.path.join(os.path.dirname(HERE), ".env"), encoding="utf-8"):
    line = line.strip()
    if line and not line.startswith("#") and "=" in line:
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip())

from providers import provider  # noqa: E402

# seller-intent head terms, taken from the discovery run (not invented)
KW = ["cash for junk cars", "sell my junk car", "we buy junk cars", "junk my car",
      "junk car removal", "cash for junk cars near me", "sell my car for cash",
      "junk car buyers near me", "who buys junk cars", "scrap my car"]

# a ladder across the population bands the town scan called dead, plus live controls.
# (city, state, pop, what the PLACE-NAMED scan said its volume was)
MARKETS = [
    ("Racine",        "Wisconsin",  76000,  0),
    ("Janesville",    "Wisconsin",  65000,  0),
    ("Wauwatosa",     "Wisconsin",  48000,  0),
    ("Kenosha",       "Wisconsin",  99000,  0),
    ("Youngstown",    "Ohio",       60000,  0),
    ("Gary",          "Indiana",    68000,  0),
    ("Waukesha",      "Wisconsin",  70779, 100),
    ("Des Plaines",   "Illinois",   59408, 390),
    ("Flint",         "Michigan",   80835, 170),
    ("Toledo",        "Ohio",      268461, 170),
    ("Fort Wayne",    "Indiana",   266235, 210),
    ("Detroit",       "Michigan",  620000, None),   # control: the metro probe's best
]
OUT = os.path.join(HERE, "out", "junkcar_geo.json")


def main():
    prov = provider()
    print(f"\n  {len(MARKETS)} markets x {len(KW)} seller-intent keywords "
          f"= {len(MARKETS)} calls @ $0.09 = ${len(MARKETS) * 0.09:.2f}\n")
    print(f"  {'MARKET':16s} {'ST':2s} {'POP':>8s} {'PLACE-KW':>9s} {'GEO VOL':>8s} "
          f"{'PER 10K':>8s} {'TOP TERM':>28s}")
    print("  " + "-" * 90)

    rows = []
    for city, state, pop, oldvol in MARKETS:
        loc = f"{city},{state},United States"
        try:
            v = prov.volume(KW, loc)
        except Exception as e:
            print(f"  {city:16s} ! {str(e)[:60]}")
            continue
        tot = sum(k["volume"] for k in v.values())
        top = max(v.items(), key=lambda kv: kv[1]["volume"])
        cpc = max((k["cpc"] or 0) for k in v.values())
        per10k = tot / (pop / 10000)
        old = "-" if oldvol is None else str(oldvol)
        rows.append({"city": city, "state": state, "pop": pop, "placeKwVol": oldvol,
                     "geoVol": tot, "per10k": per10k, "cpc": cpc,
                     "top": top[0], "topVol": top[1]["volume"],
                     "kw": {k: d["volume"] for k, d in v.items()}})
        print(f"  {city:16s} {state[:2].upper():2s} {pop:>8,} {old:>9s} {tot:>8,} "
              f"{per10k:>8.1f} {top[0][:28]:>28s}")

    if rows:
        dead = [r for r in rows if not r["placeKwVol"]]
        live = [r for r in rows if r["placeKwVol"]]
        print("\n  " + "-" * 90)
        print(f"  Markets the place-named scan called DEAD (vol 0): {len(dead)}")
        print(f"    real geo-scoped demand: "
              f"{min(r['geoVol'] for r in dead):,} - {max(r['geoVol'] for r in dead):,}/mo "
              f"(median {sorted(r['geoVol'] for r in dead)[len(dead) // 2]:,})")
        if live:
            print(f"  Markets it called ALIVE: geo demand "
                  f"{min(r['geoVol'] for r in live):,} - {max(r['geoVol'] for r in live):,}/mo")
        print("\n  demand per 10k residents (is junk-car demand just population?):")
        for r in sorted(rows, key=lambda r: -r["per10k"]):
            print(f"    {r['city']:16s} {r['per10k']:>6.1f}")

    json.dump(rows, open(OUT, "w", encoding="utf-8"), indent=2, ensure_ascii=False)
    print(f"\n  -> scout/out/junkcar_geo.json")


if __name__ == "__main__":
    main()
