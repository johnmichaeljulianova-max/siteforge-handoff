#!/usr/bin/env python
"""
JUNK-CAR BUILDABLE PLACE UNIVERSE.

Every US place (city/town/CDP) with population in [30k, 500k], excluding AK/HI.
This is the town list a junk-car site targets one-per-place. Free ACS call.
Floor 30k = enough search volume; ceiling 500k = skip over-competitive big cities.
"""
import os, sys, io, json, urllib.request, urllib.parse
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
KEY = os.environ["CENSUS_API_KEY"]
LO, HI = 30000, 500000
SKIP = {"02", "15"}   # AK, HI
FIPS = {"01":"AL","04":"AZ","05":"AR","06":"CA","08":"CO","09":"CT","10":"DE","11":"DC",
        "12":"FL","13":"GA","16":"ID","17":"IL","18":"IN","19":"IA","20":"KS","21":"KY",
        "22":"LA","23":"ME","24":"MD","25":"MA","26":"MI","27":"MN","28":"MS","29":"MO",
        "30":"MT","31":"NE","32":"NV","33":"NH","34":"NJ","35":"NM","36":"NY","37":"NC",
        "38":"ND","39":"OH","40":"OK","41":"OR","42":"PA","44":"RI","45":"SC","46":"SD",
        "47":"TN","48":"TX","49":"UT","50":"VT","51":"VA","53":"WA","54":"WV","55":"WI",
        "56":"WY","72":"PR"}
# Rust Belt / older-fleet winnable region from the Scout probe
WINREGION = {"MI","OH","PA","WI","IN","MO","IL","KY","TN","NC","WV","IA","KS","MN"}

url = ("https://api.census.gov/data/2023/acs/acs5?get=NAME,B01003_001E&for=place:*&key=" + KEY)
rows = json.loads(urllib.request.urlopen(url, timeout=180).read().decode())
hdr = rows[0]
places = []
for r in rows[1:]:
    name, pop, st = r[0], int(r[1] or 0), r[-2]
    if st in SKIP or not (LO <= pop <= HI):
        continue
    places.append({"name": name, "pop": pop, "state": FIPS.get(st, st)})

places.sort(key=lambda p: p["pop"], reverse=True)
n = len(places)
win = [p for p in places if p["state"] in WINREGION]

# population-band histogram
bands = [(30000,50000),(50000,100000),(100000,200000),(200000,500000)]
print(f"\n  US places 30k-500k, ex-AK/HI:  {n:,} towns  ({len(win):,} in winnable Rust Belt/Midwest states)\n")
print("  by population band:")
for lo, hi in bands:
    c = sum(1 for p in places if lo <= p["pop"] < hi)
    print(f"    {lo//1000:>3}k - {hi//1000:>3}k : {c:>5,}")
print("\n  top states by town count (30k-500k):")
from collections import Counter
cnt = Counter(p["state"] for p in places)
for st, c in cnt.most_common(15):
    tag = " <- winnable region" if st in WINREGION else ""
    print(f"    {st}: {c:>4}{tag}")

out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out", "junkcar_places.json")
os.makedirs(os.path.dirname(out), exist_ok=True)
json.dump(places, open(out, "w", encoding="utf-8"), indent=2, ensure_ascii=False)
print(f"\n  full list -> scout/out/junkcar_places.json ({n:,} places)")
