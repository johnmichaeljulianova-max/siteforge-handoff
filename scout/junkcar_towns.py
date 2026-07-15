#!/usr/bin/env python
"""
JUNK-CAR TOWN DEMAND SCAN (Filter 1 over the TOWN universe).

The metro probe (junkcar_winnable.py) said the big cities are the HARD ones. So the
real question is which of the 1,479 towns (30k-500k, from junkcar_places.py) actually
have people searching. This is the cheap cut: real Google monthly volume for both money
keywords in every town, then a demand floor, and only the survivors are worth paying
$0.002 a SERP to grade in junkcar_towns_serp.py.

Volume is priced PER CALL ($0.09), not per keyword, and DataForSEO takes 1,000 keywords
per task -- so all ~2,958 keywords cost 3 calls = $0.27. Batch big or burn money.

THE SHARED-NAME TRAP: keyword volume is attributed to the STRING, not the town. There
are 30+ Springfields; "cash for junk cars Springfield" pools every one of them into one
number. Handing that whole number to Springfield, MO would invent demand that isn't
there. Any name used by >1 town is marked ambiguous and is NOT ranked on raw volume --
the geo-located SERP in stage 2 is what settles those.
"""
import os, sys, io, json, re
from collections import Counter, defaultdict

# only wrap if we are not already on utf-8 -- re-wrapping a stdout another module already
# wrapped closes the first wrapper's buffer and every later print() dies on a closed file
if (sys.stdout.encoding or "").lower() != "utf-8":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

# .env lives at the repo root and is gitignored; load it so this run is reproducible
# without a hand-exported shell.
for line in open(os.path.join(os.path.dirname(HERE), ".env"), encoding="utf-8"):
    line = line.strip()
    if line and not line.startswith("#") and "=" in line:
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip())

from providers import provider  # noqa: E402  (must follow .env load)

KW = ["cash for junk cars {c}", "sell my junk car {c}"]
BATCH = 1000                      # DataForSEO search_volume hard cap per task
PLACES = os.path.join(HERE, "out", "junkcar_places.json")
OUT = os.path.join(HERE, "out", "junkcar_towns_demand.json")
ALL_PLACES = os.path.join(HERE, "cache", "acs_all_places.json")

STATE_NAMES = {
    "Alabama", "Alaska", "Arizona", "Arkansas", "California", "Colorado", "Connecticut",
    "Delaware", "Florida", "Georgia", "Hawaii", "Idaho", "Illinois", "Indiana", "Iowa",
    "Kansas", "Kentucky", "Louisiana", "Maine", "Maryland", "Massachusetts", "Michigan",
    "Minnesota", "Mississippi", "Missouri", "Montana", "Nebraska", "Nevada", "New Jersey",
    "New Mexico", "New York", "Ohio", "Oklahoma", "Oregon", "Utah", "Vermont", "Virginia",
    "Washington", "Wisconsin", "Wyoming"}


def all_places():
    """EVERY US place with a population, at any size -- the namesake test needs the big
    cities our build universe deliberately excluded. Free ACS call, cached to disk."""
    if os.path.exists(ALL_PLACES):
        return json.load(open(ALL_PLACES, encoding="utf-8"))
    url = ("https://api.census.gov/data/2023/acs/acs5?get=NAME,B01003_001E&for=place:*"
           "&key=" + os.environ["CENSUS_API_KEY"])
    import urllib.request
    rows = json.loads(urllib.request.urlopen(url, timeout=180).read().decode())
    out = [{"name": r[0], "pop": int(r[1] or 0)} for r in rows[1:]]
    os.makedirs(os.path.dirname(ALL_PLACES), exist_ok=True)
    json.dump(out, open(ALL_PLACES, "w", encoding="utf-8"), ensure_ascii=False)
    return out

# ACS place names carry a legal-status suffix that nobody types into Google. The suffix
# is CASE-SENSITIVE and stripped ONCE, and both of those matter enormously:
#
#   ACS lowercases the legal type and capitalizes the real name, so "Jersey City city"
#   is the city of Jersey City, while "Carson City" is just Carson City. Match
#   case-insensitively and you turn Jersey City into "Jersey". Strip in a loop and you
#   turn "Kansas City city" into "Kansas" and "Salt Lake City city" into "Salt Lake".
#   Every one of those queries a name nobody searches, returns ~0, and reads exactly
#   like a dead market -- so we would silently drop Kansas City, Jersey City, Salt Lake
#   City, Atlantic City, Iowa City and Panama City from the build list and never know.
SUFFIX = re.compile(
    r"\s+(city and borough|consolidated government|metropolitan government|"
    r"unified government|urban county government|metro government|charter township|"
    r"metro township|township|municipality|borough|village|town|city)$")   # NOT re.I
CDP = re.compile(r"\s+CDP$")
# ACS renders New England towns as "Weymouth Town city"; the searched name drops "Town".
# "Watertown" is one word and is untouched, "Elk Grove Village" keeps its real Village.
NE_TOWN = re.compile(r"\s+Town$")
# A city-county merger is named "City-County" ("Lexington-Fayette", "Macon-Bibb County");
# the half people search is the first. A plain hyphenated name ("Winston-Salem",
# "Butte-Silver Bow") is NOT a merger and must survive intact -- so split only on the
# merger evidence, never on the bare hyphen.
MERGER = re.compile(r"consolidated|metropolitan gov|unified gov|urban county|metro gov|"
                    r"\sCounty\b", re.I)
# ACS legal names that simply are not what anyone types.
ALIAS = {"Boise City": "Boise"}


def short(name):
    """'Sterling Heights city, Michigan' -> ('Sterling Heights', 'Michigan')

    Also unwraps the ACS's parenthetical alias, which is sometimes the ONLY name anyone
    searches: 'San Buenaventura (Ventura)' is just Ventura, and 'El Paso de Robles
    (Paso Robles)' is Paso Robles. Querying the legal name instead would return a real
    zero for a real market -- a silent, plausible, wrong answer.
    """
    place, _, state = name.partition(",")

    alias = re.search(r"\((.+?)\)", place)
    if alias and not re.search(r"county|balance", alias.group(1), re.I):
        place = alias.group(1)               # the parenthetical IS the common name
    else:
        place = re.sub(r"\s*\(.*?\)", "", place)   # '(balance)', '(Orange County)'

    merged = bool(MERGER.search(place))      # judged on the legal name, before cleanup
    place = place.split("/")[0]              # 'Louisville/Jefferson County metro gov'
    place = SUFFIX.sub("", CDP.sub("", place.strip()).strip()).strip()
    place = re.sub(r"\s+County$", "", place).strip()
    if merged and "-" in place:
        place = place.split("-")[0].strip()  # 'Augusta-Richmond' -> 'Augusta'
    place = NE_TOWN.sub("", place).strip()
    return ALIAS.get(place, place), state.strip()


def main():
    places = json.load(open(PLACES, encoding="utf-8"))
    towns = []
    for p in places:
        city, state_long = short(p["name"])
        towns.append({"city": city, "state": p["state"], "stateLong": state_long,
                      "pop": p["pop"], "acsName": p["name"]})

    # A name shared with ANY other real US place cannot be scored on national volume --
    # and the collision test has to run against EVERY place, not just our 30k-500k build
    # universe. Portland ME is in the universe and Portland OR (650k) is not, so testing
    # inside the universe alone declares "Portland" unique and hands Portland, Maine all
    # of Oregon's searches. Same for Jacksonville NC vs FL, Kansas City KS vs MO, and
    # Columbus GA vs OH. A namesake only counts if it is big enough (25k+) to generate
    # searches of its own -- Detroit, Texas (pop 700) does not contaminate Detroit.
    NAMESAKE_POP = 25000
    everyone = Counter()
    for p in all_places():
        if p["pop"] >= NAMESAKE_POP:
            everyone[short(p["name"])[0]] += 1
    for t in towns:
        # a town named for its state pools with the whole state ("junk cars Delaware")
        t["ambiguous"] = everyone[t["city"]] > 1 or t["city"] in STATE_NAMES

    # one keyword per unique NAME (not per town) -- 30 Springfields are one string, and
    # paying to look it up 30 times would be paying 30x for the same number
    names = sorted({t["city"] for t in towns})
    keywords = [tmpl.format(c=n) for n in names for tmpl in KW]
    calls = (len(keywords) + BATCH - 1) // BATCH
    print(f"\n  towns: {len(towns):,}   unique names: {len(names):,}   "
          f"shared/contaminated names: {sum(1 for t in towns if t['ambiguous']):,}")
    print(f"  keywords: {len(keywords):,}  ->  {calls} volume call(s) @ $0.09 = "
          f"${calls * 0.09:.2f}\n")

    prov = provider()
    vol = {}
    for i in range(0, len(keywords), BATCH):
        chunk = keywords[i:i + BATCH]
        print(f"  volume batch {i // BATCH + 1}/{calls} ({len(chunk)} kw) ...", flush=True)
        vol.update(prov.volume(chunk, "United States"))

    for t in towns:
        per = {}
        for tmpl in KW:
            v = vol.get(tmpl.format(c=t["city"]), {})
            per[tmpl] = {"volume": v.get("volume", 0) or 0, "cpc": v.get("cpc", 0) or 0.0}
        t["kw"] = per
        t["vol"] = sum(k["volume"] for k in per.values())
        t["cpc"] = max(k["cpc"] for k in per.values())

    clean = [t for t in towns if not t["ambiguous"]]
    bands = [(0, 1), (1, 20), (20, 50), (50, 100), (100, 300), (300, 10 ** 9)]
    print("\n  DEMAND (combined monthly volume, both keywords) -- unambiguous towns only:")
    for lo, hi in bands:
        c = sum(1 for t in clean if lo <= t["vol"] < hi)
        label = "0 (dead)" if hi == 1 else (f"{lo}+" if hi > 10 ** 8 else f"{lo}-{hi - 1}")
        print(f"    {label:>10} : {c:>5,}")

    clean.sort(key=lambda t: t["vol"], reverse=True)
    print(f"\n  TOP 40 TOWNS BY REAL DEMAND\n")
    print(f"  {'TOWN':24s} {'ST':2s} {'POP':>8s} {'VOL':>5s} {'CPC':>7s}")
    print("  " + "-" * 52)
    for t in clean[:40]:
        print(f"  {t['city'][:24]:24s} {t['state']:2s} {t['pop']:>8,} "
              f"{t['vol']:>5} ${t['cpc']:>6.2f}")

    amb = sorted([t for t in towns if t["ambiguous"]], key=lambda t: t["pop"], reverse=True)
    print(f"\n  {len(amb):,} towns held back as SHARED-NAME (volume pools across namesakes; "
          f"stage 2's geo SERP settles them). Biggest: "
          f"{', '.join(t['city'] + ',' + t['state'] for t in amb[:6])}")

    json.dump({"towns": towns, "volume": vol}, open(OUT, "w", encoding="utf-8"),
              indent=2, ensure_ascii=False)
    print(f"\n  -> scout/out/junkcar_towns_demand.json")


if __name__ == "__main__":
    main()
