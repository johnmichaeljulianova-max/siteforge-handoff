#!/usr/bin/env python
"""
FACT HARVESTER — the factory's bottleneck, automated.

    python tools/harvest.py wi racine caledonia sturtevant "mount pleasant"
    python tools/harvest.py wi --all-over 5000        # every WI place over 5k people

THE PROBLEM IT SOLVES
---------------------
batch.py's FACTS stage emits a WORK ORDER: "go research this town." An agent then spends
twenty minutes finding things that are true about Sturtevant. At 100 sites x ~5 towns that
is a research project, not a factory -- and it is exactly the kind of work that dies on a
rate limit halfway through.

The US Census gives us the same class of fact for EVERY PLACE IN A STATE IN ONE CALL,
with a citation. 807 Wisconsin places, one request.

WHY *THESE* FACTS
-----------------
Median year a town's homes were built is close to a perfect fact for home services:

    Racine city             1953        cast iron drains, galvanised supply
    Mount Pleasant village  1981        PVC, copper

A 28-year gap between two towns eight miles apart. That is not decoration -- it changes
what actually breaks, and therefore what the page should honestly say. It also means the
two pages CANNOT be near-duplicates, because they are describing different housing stock.
That is the doorway defence working at the SOURCE rather than being policed after the fact.

PROVENANCE
----------
Every harvested fact is `researched-cited` with a real source URL, so it may back a claim
(ledger.py: USABLE_IN_CLAIMS). Derived facts (housing age = this year - median year built)
are marked `derived` and name the fact they came from. Nothing here is invented, and the
harvester will not emit a fact for a value the Census suppressed.
"""
import json, os, re, sys, io, urllib.request, datetime

if __name__ == "__main__":          # a LIBRARY must never rewrap stdout
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FACTS = os.path.join(ROOT, "facts")
YEAR = 2023                      # ACS 5-year vintage we pull
TODAY = datetime.date.today().isoformat()

STATE_FIPS = {"al":"01","ak":"02","az":"04","ar":"05","ca":"06","co":"08","ct":"09",
              "de":"10","dc":"11","fl":"12","ga":"13","hi":"15","id":"16","il":"17",
              "in":"18","ia":"19","ks":"20","ky":"21","la":"22","me":"23","md":"24",
              "ma":"25","mi":"26","mn":"27","ms":"28","mo":"29","mt":"30","ne":"31",
              "nv":"32","nh":"33","nj":"34","nm":"35","ny":"36","nc":"37","nd":"38",
              "oh":"39","ok":"40","or":"41","pa":"42","ri":"44","sc":"45","sd":"46",
              "tn":"47","tx":"48","ut":"49","vt":"50","va":"51","wa":"53","wv":"54",
              "wi":"55","wy":"56"}

# ACS variables -> what they actually mean for a trade.
VARS = {
    "B01003_001E": ("population",        "people",      "how big is the market"),
    "B25035_001E": ("medianYearBuilt",   "year",        "WHAT BREAKS, and when it was installed"),
    "B25077_001E": ("medianHomeValue",   "usd",         "can they afford the job"),
    "B25003_001E": ("occupiedUnits",     "count",       "denominator"),
    "B25003_002E": ("ownerOccupied",     "count",       "OWNERS buy service; renters call a landlord"),
    "B25024_001E": ("housingUnits",      "count",       "how many roofs/boilers exist"),
    "B19013_001E": ("medianIncome",      "usd",         "affordability"),
}
SRC = f"https://api.census.gov/data/{YEAR}/acs/acs5"
SRC_HUMAN = f"U.S. Census Bureau, American Community Survey {YEAR} 5-Year Estimates"


def _get(url):
    return json.loads(urllib.request.urlopen(url, timeout=90).read().decode())


def fetch_state(state):
    """Every place in a state, in ONE call. This is the whole trick."""
    key = os.environ.get("CENSUS_API_KEY")
    if not key:
        sys.exit("CENSUS_API_KEY not set (free: https://api.census.gov/data/key_signup.html)")
    fips = STATE_FIPS.get(state.lower())
    if not fips:
        sys.exit(f"unknown state '{state}' -- add its FIPS code to STATE_FIPS")
    cols = "NAME," + ",".join(VARS)
    raw = _get(f"{SRC}?get={cols}&for=place:*&in=state:{fips}&key={key}")
    hdr, out = raw[0], {}
    for row in raw[1:]:
        rec = dict(zip(hdr, row))
        # "Waukesha city, Wisconsin" -> base "Waukesha", type "city"
        full = re.sub(r",.*$", "", rec["NAME"])
        m = re.match(r"^(.*?)\s+(city|village|town|CDP)$", full)
        base, kind = (m.group(1), m.group(2)) if m else (full, "")

        # DISAMBIGUATE. "Waukesha city" (pop 70,779) and "Waukesha town" (pop 8,479) are
        # DIFFERENT PLACES that share a name. Keying on the bare name let the town silently
        # overwrite the city -- and we would have published a town of 8k as a city of 71k.
        # Census facts are the ones that end up printed on the page as truth, so a name
        # collision here is not a nuisance, it is a false statement about a real town.
        # Keep every variant; pick deliberately, and SAY when it was ambiguous.
        out.setdefault(base.lower(), []).append(
            {"name": base, "kind": kind, "fullName": full, "raw": rec,
             "pop": _num(rec.get("B01003_001E")) or 0})
    return out


# Which variant does a plain name like "waukesha" mean? The incorporated CITY, then the
# village, then the town. Population breaks any remaining tie. Ambiguity is REPORTED.
KIND_RANK = {"city": 0, "village": 1, "town": 2, "CDP": 3, "": 4}


def pick(variants):
    best = sorted(variants, key=lambda v: (KIND_RANK.get(v["kind"], 9), -v["pop"]))[0]
    others = [v for v in variants if v is not best]
    return best, others


def _num(v):
    """Census suppresses/annotates with negatives and nulls. A suppressed value is NOT a
    fact -- we emit nothing rather than a zero that would later read as truth."""
    try:
        n = int(v)
    except (TypeError, ValueError):
        return None
    return None if n < 0 else n


def facts_for(city, state, rec):
    """Census row -> ledger facts. Every one carries its source."""
    r, out = rec["raw"], []
    # subject is the FULL census name so a fact can never be silently attached to the
    # wrong same-named place downstream.
    slug = re.sub(r"[^a-z0-9]+", "-", city.lower()).strip("-")
    up = state.upper()
    n = 0

    def f(key, value, typ, note=""):  # noqa
        nonlocal n
        n += 1
        out.append({
            "id": f"F-{slug.upper()[:12]}-{n:02d}",
            "value": str(value), "type": typ, "subject": f"{rec['fullName']}, {up}",
            "provenance": "researched-cited",
            "source": f"{SRC}?get=NAME,{key}&for=place:*&in=state:{STATE_FIPS[state.lower()]}",
            "sourceName": SRC_HUMAN, "retrieved": TODAY, "confidence": "high",
            "note": note,
        })

    pop = _num(r.get("B01003_001E"))
    if pop: f("B01003_001E", pop, "demographic", "population")

    yr = _num(r.get("B25035_001E"))
    if yr:
        f("B25035_001E", yr, "housing", "median year the town's homes were built")
        # DERIVED: arithmetic on a cited fact. Named as derived, and it names its parent.
        age = datetime.date.today().year - yr
        out.append({
            "id": f"F-{slug.upper()[:12]}-{n+1:02d}",
            "value": str(age), "type": "housing", "subject": f"{rec['fullName']}, {up}",
            "provenance": "derived",
            "source": f"derived: {datetime.date.today().year} - F-{slug.upper()[:12]}-02 (median year built {yr})",
            "sourceName": "arithmetic on " + SRC_HUMAN, "retrieved": TODAY,
            "confidence": "high",
            "note": "age in years of the median home -- THE fact for what breaks",
        })
        n += 1

    val = _num(r.get("B25077_001E"))
    if val: f("B25077_001E", val, "housing", "median owner-occupied home value (USD)")

    occ, own = _num(r.get("B25003_001E")), _num(r.get("B25003_002E"))
    if occ and own:
        f("B25003_002E", f"{own/occ*100:.0f}", "housing",
          "percent of occupied homes that are OWNER-occupied (owners buy service; renters call a landlord)")

    units = _num(r.get("B25024_001E"))
    if units: f("B25024_001E", units, "housing", "total housing units")

    inc = _num(r.get("B19013_001E"))
    if inc: f("B19013_001E", inc, "demographic", "median household income (USD)")

    return out


def merge(path, new):
    """Never clobber hand-researched facts. Census facts are ADDITIVE."""
    old = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else []
    keep = [f for f in old if not f.get("sourceName", "").startswith("U.S. Census")
            and not f.get("sourceName", "").startswith("arithmetic on U.S. Census")]
    return keep + new


def main():
    if len(sys.argv) < 3:
        print(__doc__); sys.exit(1)
    state, args = sys.argv[1], sys.argv[2:]
    places = fetch_state(state)
    print(f"  Census {YEAR} ACS5: {len(places)} places in {state.upper()} (one API call)\n")

    if args[0] == "--all-over":
        floor = int(args[1])
        want = [k for k, vs in places.items() if pick(vs)[0]["pop"] >= floor]
        print(f"  {len(want)} places over {floor:,} people\n")
    else:
        want = [a.lower() for a in args]

    outdir = os.path.join(FACTS, "city", state.lower())
    os.makedirs(outdir, exist_ok=True)
    total = 0
    print(f"  {'CITY':22s} {'POP':>8s} {'MED YR':>7s} {'AGE':>4s} {'VALUE':>9s} {'OWN':>4s} {'FACTS':>6s}")
    print("  " + "-" * 72)
    ambiguous = []
    for c in want:
        variants = places.get(c)
        if not variants:
            print(f"  {c:22s} NOT FOUND in {state.upper()}")
            continue
        rec, others = pick(variants)
        if others:
            ambiguous.append((rec, others))
        fs = facts_for(c, state, rec)
        path = os.path.join(outdir, re.sub(r"[^a-z0-9]+", "-", c).strip("-") + ".json")
        json.dump(merge(path, fs), open(path, "w", encoding="utf-8"), indent=2, ensure_ascii=False)
        r = rec["raw"]
        pop, yr = _num(r.get("B01003_001E")), _num(r.get("B25035_001E"))
        val, occ, own = _num(r.get("B25077_001E")), _num(r.get("B25003_001E")), _num(r.get("B25003_002E"))
        age = (datetime.date.today().year - yr) if yr else None
        print(f"  {rec['fullName']:22s} {pop or 0:>8,} {yr or '—':>7} {age or '—':>4} "
              f"{('$'+format(val,',')) if val else '—':>9s} "
              f"{(f'{own/occ*100:.0f}%') if occ and own else '—':>4s} {len(fs):>6d}")
        total += len(fs)

    print("  " + "-" * 72)
    if ambiguous:
        print()
        print("  ! NAME COLLISIONS — these names mean more than one real place. Picked the")
        print("    incorporated CITY (then village, then town). Say so out loud rather than")
        print("    letting the wrong town quietly become the page:")
        for rec, others in ambiguous:
            alts = ", ".join(f"{o['fullName']} ({o['pop']:,})" for o in others)
            print(f"      \"{rec['name']}\" -> USED {rec['fullName']} ({rec['pop']:,});  also exists: {alts}")
    print(f"\n  {total} facts harvested -> facts/city/{state.lower()}/")
    print(f"  Every one is 'researched-cited' with a live source URL, so it may back a claim.")
    print(f"  Source: {SRC_HUMAN}")


if __name__ == "__main__":
    main()
