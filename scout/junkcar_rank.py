#!/usr/bin/env python
"""
FINAL RANK: demand x winnability, on the CORRECTED keyword shape.

junkcar_scan.py measured what each market really searches. This asks the other half of
the question -- can a zero-link site actually take a page-1 slot there? -- and then
intersects the two, because a huge market we cannot rank in is worth exactly nothing and
a walkover SERP with no searchers is worth the same.

The SERP query is the fix that matters: we search the BARE term geo-located to the city
("cash for junk cars" AS SEEN FROM Gary, Indiana), NOT "cash for junk cars Gary". The old
run graded the city-modified string, which is 0.1% of real volume -- so it was grading a
page almost nobody lands on. This grades the page the money actually arrives on.

~45 markets x 3 keywords x $0.002 = ~$0.27.
"""
import os, sys, io, json

if (sys.stdout.encoding or "").lower() != "utf-8":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

for line in open(os.path.join(os.path.dirname(HERE), ".env"), encoding="utf-8"):
    line = line.strip()
    if line and not line.startswith("#") and "=" in line:
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip())

from providers import provider          # noqa: E402
from serp import assess, authority_map  # noqa: E402

KW = ["cash for junk cars", "sell my junk car", "junk car removal"]
TOP_BY_VOL = 40          # the biggest markets
TOP_BY_PER10K = 15       # plus the per-capita outliers population would hide
MIN_VOL = 150            # below this a #1 ranking cannot pay for a site
SCAN = os.path.join(HERE, "out", "junkcar_scan.json")
OUT = os.path.join(HERE, "out", "junkcar_rank.json")


def main():
    rows = json.load(open(SCAN, encoding="utf-8"))
    live = [r for r in rows if r["geoVol"] >= MIN_VOL]
    by_vol = sorted(live, key=lambda r: -r["geoVol"])[:TOP_BY_VOL]
    by_cap = sorted(live, key=lambda r: -r["per10k"])[:TOP_BY_PER10K]
    seen, cands = set(), []
    for r in by_vol + by_cap:
        k = (r["city"], r["state"])
        if k not in seen:
            seen.add(k)
            cands.append(r)

    n = len(cands) * len(KW)
    print(f"\n  {len(cands)} markets x {len(KW)} kw = {n} SERPs @ $0.002 = ${n * 0.002:.2f}\n")

    prov = provider()
    out = []
    for i, r in enumerate(cands, 1):
        loc = f"{r['city']},{r['state']},United States"
        grades = []
        for kw in KW:
            try:
                s = prov.serp(kw, loc)          # BARE keyword, geo-located
            except Exception as e:
                print(f"  ! {r['city']}: {str(e)[:50]}")
                continue
            auth = authority_map(s, prov)
            a = assess(s, "junk cars", auth)
            f = s.get("features", {})
            grades.append({"kw": kw, "p": a["pRank"], "beatable": a["beatableSlots"],
                           "blocked": a["counts"]["blocked"], "mapPack": f.get("mapPack"),
                           "ads": f.get("ads", 0),
                           "top3": [x["url"].split("/")[2].replace("www.", "")
                                    for x in s.get("results", [])[:3]]})
        if not grades:
            continue
        ps = [g["p"] for g in grades]
        out.append({**{k: r[k] for k in ("city", "state", "pop", "geoVol", "per10k",
                                         "cpc", "pool")},
                    "pMin": min(ps), "pAvg": sum(ps) / len(ps),
                    "beatable": min(g["beatable"] for g in grades),
                    "mapPack": any(g["mapPack"] for g in grades),
                    "ads": max(g["ads"] for g in grades),
                    "top3": grades[0]["top3"], "grades": grades})
        if i % 10 == 0:
            print(f"    ... {i}/{len(cands)}", flush=True)

    # A market is a BUILD only if BOTH halves hold: enough searchers to pay for the site,
    # AND every money keyword beatable. One winnable keyword on an otherwise locked page
    # is a coin flip, not a market -- so we gate on the WORST keyword, not the average.
    build = [r for r in out if r["pMin"] >= 0.6]
    build.sort(key=lambda r: -r["geoVol"])

    print(f"\n  BUILD LIST -- demand >= {MIN_VOL}/mo AND every keyword winnable (P>=60%)\n")
    print(f"  {'#':>2s} {'CITY':16s} {'ST':14s} {'VOL/MO':>6s} {'PER10K':>6s} {'Pmin':>5s} "
          f"{'BEAT':>4s} {'CPC':>7s} {'MAP':>3s}")
    print("  " + "-" * 76)
    for i, r in enumerate(build, 1):
        print(f"  {i:>2} {r['city'][:16]:16s} {r['state'][:14]:14s} {r['geoVol']:>6,} "
              f"{r['per10k']:>6.1f} {r['pMin']:>5.0%} {r['beatable']:>4.1f} "
              f"${r['cpc']:>6.2f} {'Y' if r['mapPack'] else '-':>3s}")

    hard = sorted([r for r in out if r["pMin"] < 0.6], key=lambda r: -r["geoVol"])
    print(f"\n  TOO HARD (a money keyword is locked up) -- {len(hard)} markets")
    for r in hard[:10]:
        print(f"     {r['city'][:16]:16s} {r['state'][:12]:12s} vol {r['geoVol']:>5,}  "
              f"Pmin {r['pMin']:>4.0%}   top: {', '.join(r['top3'][:2])}")

    print(f"\n  {len(build)} BUILDABLE of {len(out)} graded")
    json.dump({"build": build, "all": out}, open(OUT, "w", encoding="utf-8"),
              indent=2, ensure_ascii=False)
    print(f"  -> scout/out/junkcar_rank.json")


if __name__ == "__main__":
    main()
