#!/usr/bin/env python
"""
JUNK-CAR CANDIDATE METROS — free economics filter (Filter 1).

Ranks US metros by junk-car market strength using ONLY free Census data:
  * vehicles + population   (ACS 2023 5yr, B25046 + B01003)  -> demand / how many junk cars
  * scrap-yard establishments (CBP 2022, NAICS 423930 recyclers + 423140 used auto parts)
                                                             -> is there a live buyer market
Drops AK/HI. Keeps metros >= 200k people (density gate). Output feeds the paid
winnability pass (Filter 2). We do NOT need scrap $/ton -- the buyer prices the car;
yard COUNT is the better "will a deal close here" signal.
"""
import os, json, urllib.request, urllib.parse, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

KEY = os.environ["CENSUS_API_KEY"]
GEO = "metropolitan statistical area/micropolitan statistical area:*"


def get(base, params):
    q = "&".join(f"{k}={urllib.parse.quote(str(v), safe='/:*')}" for k, v in params.items())
    url = f"{base}?{q}&key={KEY}"
    return json.loads(urllib.request.urlopen(url, timeout=180).read().decode())


def cbp_estab(naics, year=2022):
    """establishments per CBSA for one NAICS code; missing metro => 0."""
    rows = get(f"https://api.census.gov/data/{year}/cbp",
               {"get": "ESTAB,NAME", "for": GEO, "NAICS2017": naics})
    hdr = rows[0]
    ei, ci = hdr.index("ESTAB"), hdr.index(hdr[-1])
    out = {}
    for r in rows[1:]:
        out[r[-1]] = out.get(r[-1], 0) + int(r[ei] or 0)
    return out


def acs():
    rows = get("https://api.census.gov/data/2023/acs/acs5",
               {"get": "NAME,B01003_001E,B25046_001E", "for": GEO})
    hdr = rows[0]
    out = {}
    for r in rows[1:]:
        code = r[-1]
        out[code] = {"name": r[0], "pop": int(r[1] or 0), "veh": int(r[2] or 0)}
    return out


def main():
    print("fetching CBP scrap yards (NAICS 423930) ...", file=sys.stderr)
    y1 = cbp_estab("423930")
    print("fetching CBP used-auto-parts (NAICS 423140) ...", file=sys.stderr)
    y2 = cbp_estab("423140")
    print("fetching ACS population + vehicles ...", file=sys.stderr)
    a = acs()

    rows = []
    for code, d in a.items():
        name = d["name"]
        if name.rstrip().endswith((", AK", ", HI")) or ", AK-" in name or ", HI-" in name:
            continue
        if "Micro Area" in name:      # some ACS names tag micros; density gate also drops them
            continue
        if d["pop"] < 200000:
            continue
        yards = y1.get(code, 0) + y2.get(code, 0)
        pop = d["pop"]
        rows.append({
            "name": name, "pop": pop, "veh": d["veh"], "yards": yards,
            "yards_per_100k": round(yards / (pop / 100000), 2) if pop else 0,
        })

    # Demand is the primary lever (vehicle count); yards gates "is it a live market".
    rows.sort(key=lambda r: r["veh"], reverse=True)

    print(f"\n  {len(rows)} candidate metros (>=200k pop, ex-AK/HI). Top 45 by vehicle count:\n")
    print(f"  {'#':>3} {'METRO':50s} {'POP':>10s} {'VEHICLES':>10s} {'YARDS':>6s} {'YD/100k':>8s}")
    print("  " + "-" * 92)
    for i, r in enumerate(rows[:45], 1):
        nm = r["name"][:48]
        print(f"  {i:>3} {nm:50s} {r['pop']:>10,} {r['veh']:>10,} {r['yards']:>6} {r['yards_per_100k']:>8}")

    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out", "junkcar_candidates.json")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    json.dump(rows, open(out, "w", encoding="utf-8"), indent=2, ensure_ascii=False)
    print(f"\n  full ranked list ({len(rows)} metros) -> scout/out/junkcar_candidates.json")


if __name__ == "__main__":
    main()
