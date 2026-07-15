#!/usr/bin/env python
"""
JUNK-CAR WINNABILITY PROBE (Filter 2).

For the top candidate metros (from junkcar_candidates.py), pull the real page-1
SERP for the money keywords and DECIDE whether a zero-link site can take a slot --
the same assess() that graded the 12 home-service winners.

SERP via DataForSEO ($0.002/call), authority via OpenPageRank (FREE). ~40 SERP
calls + 1 volume call ~= $0.17. Provider = Split (default; do NOT set
SCOUT_PROVIDER=dataforseo, that would route authority to the $0.024 backlinks API).
"""
import os, sys, io, json
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from providers import provider
from serp import assess, authority_map

CITIES = [
    ("New York", "New York,New York,United States"),
    ("Los Angeles", "Los Angeles,California,United States"),
    ("Chicago", "Chicago,Illinois,United States"),
    ("Houston", "Houston,Texas,United States"),
    ("Dallas", "Dallas,Texas,United States"),
    ("Philadelphia", "Philadelphia,Pennsylvania,United States"),
    ("Atlanta", "Atlanta,Georgia,United States"),
    ("Miami", "Miami,Florida,United States"),
    ("Detroit", "Detroit,Michigan,United States"),
    ("Pittsburgh", "Pittsburgh,Pennsylvania,United States"),
    ("St. Louis", "St. Louis,Missouri,United States"),
    ("Cleveland", "Cleveland,Ohio,United States"),
    ("Cincinnati", "Cincinnati,Ohio,United States"),
    ("Milwaukee", "Milwaukee,Wisconsin,United States"),
    ("Kansas City", "Kansas City,Missouri,United States"),
    ("Indianapolis", "Indianapolis,Indiana,United States"),
    ("Columbus", "Columbus,Ohio,United States"),
    ("San Antonio", "San Antonio,Texas,United States"),
    ("Charlotte", "Charlotte,North Carolina,United States"),
    ("Tampa", "Tampa,Florida,United States"),
]
KW = ["cash for junk cars {c}", "sell my junk car {c}"]


def main():
    prov = provider()
    rows, all_kw = [], []
    for city, loc in CITIES:
        for tmpl in KW:
            kw = tmpl.format(c=city)
            all_kw.append(kw)
            try:
                s = prov.serp(kw, loc)
                auth = authority_map(s, prov)
                a = assess(s, "junk cars", auth)
                feats = s.get("features", {})
                top = [r["url"].split("/")[2].replace("www.", "") for r in s.get("results", [])[:3]]
                rows.append({"city": city, "kw": kw, "grade": a["grade"], "p": a["pRank"],
                             "beatable": a["beatableSlots"], "blocked": a["counts"]["blocked"],
                             "mapPack": feats.get("mapPack"), "ads": feats.get("ads", 0),
                             "cov": a["authorityCoverage"], "top3": top})
            except Exception as e:
                rows.append({"city": city, "kw": kw, "grade": "ERR", "p": 0,
                             "beatable": 0, "blocked": 0, "mapPack": None, "ads": 0,
                             "cov": 0, "top3": [str(e)[:40]]})

    vol = {}
    try:
        vol = prov.volume(all_kw, "United States")
    except Exception as e:
        print(f"  ! volume lookup failed: {e}", file=sys.stderr)

    rows.sort(key=lambda r: r["p"], reverse=True)
    print(f"\n  JUNK-CAR WINNABILITY -- {len(CITIES)} metros x {len(KW)} keywords\n")
    print(f"  {'CITY':13s} {'KEYWORD':26s} {'VOL':>5s} {'CPC':>6s} {'GRADE':11s} "
          f"{'P':>4s} {'BEAT':>4s} {'BLK':>3s} {'MAP':>3s} {'ADS':>3s}")
    print("  " + "-" * 96)
    for r in rows:
        v = vol.get(r["kw"], {})
        vv = v.get("volume", 0) or 0
        cpc = v.get("cpc", 0) or 0
        mp = "Y" if r["mapPack"] else "-"
        print(f"  {r['city']:13s} {r['kw'][:26]:26s} {vv:>5} ${cpc:>5.2f} {r['grade']:11s} "
              f"{r['p']:>4.0%} {r['beatable']:>4} {r['blocked']:>3} {mp:>3} {r['ads']:>3}")

    win = [r for r in rows if r["p"] >= 0.6]
    fight = [r for r in rows if 0.3 <= r["p"] < 0.6]
    print("\n  " + "-" * 96)
    print(f"  WINNABLE/WALKOVER (P>=60%): {len(win)}   HARD FIGHT (30-60%): {len(fight)}   "
          f"BRUTAL/WALL (<30%): {len(rows) - len(win) - len(fight)}")
    out = os.path.join(HERE, "out", "junkcar_winnable.json")
    json.dump({"rows": rows, "volume": vol}, open(out, "w", encoding="utf-8"), indent=2, ensure_ascii=False)
    print(f"  -> scout/out/junkcar_winnable.json")


if __name__ == "__main__":
    main()
