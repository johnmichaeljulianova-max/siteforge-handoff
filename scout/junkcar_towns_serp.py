#!/usr/bin/env python
"""
JUNK-CAR TOWN WINNABILITY (Filter 2 over the towns that actually have demand).

Stage 1 (junkcar_towns.py) proved most towns are DEAD: 973 of 1,246 unambiguous towns
get zero junk-car searches a month. So we only pay to grade the ones with a pulse.

Two pools:
  CLEAN      -- unambiguous name, real national volume. Demand is known.
  CONTESTED  -- name shared with another 25k+ place (Cleveland, Aurora, Lexington...).
                National volume is meaningless for these, but the SERP is GEO-LOCATED,
                so winnability is still perfectly measurable. Demand stays UNKNOWN and
                is resolved later, for finalists only, with a state-scoped volume call.

SERP $0.002 each. Authority OpenPageRank (free). ~300 SERPs ~= $0.60.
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

from providers import provider          # noqa: E402
from serp import assess, authority_map  # noqa: E402

KW = ["cash for junk cars {c}", "sell my junk car {c}"]
MIN_VOL = int(os.environ.get("JC_MINVOL", "20"))       # a real pulse, both keywords
MIN_POP_CONTESTED = int(os.environ.get("JC_MINPOP", "150000"))
DEMAND = os.path.join(HERE, "out", "junkcar_towns_demand.json")
OUT = os.path.join(HERE, "out", "junkcar_towns_serp.json")


def main():
    towns = json.load(open(DEMAND, encoding="utf-8"))["towns"]
    clean = [t for t in towns if not t["ambiguous"] and t["vol"] >= MIN_VOL]
    contested = [t for t in towns if t["ambiguous"] and t["pop"] >= MIN_POP_CONTESTED]
    for t in clean:
        t["pool"] = "clean"
    for t in contested:
        t["pool"] = "contested"
    cands = sorted(clean + contested, key=lambda t: (-t["vol"], -t["pop"]))

    n = len(cands) * len(KW)
    print(f"\n  CLEAN (vol>={MIN_VOL}): {len(clean)}   "
          f"CONTESTED (pop>={MIN_POP_CONTESTED:,}, demand unknown): {len(contested)}")
    print(f"  {len(cands)} towns x {len(KW)} kw = {n} SERPs @ $0.002 = ${n * 0.002:.2f}\n")

    prov = provider()
    rows = []
    for i, t in enumerate(cands, 1):
        loc = f"{t['city']},{t['stateLong']},United States"
        for tmpl in KW:
            kw = tmpl.format(c=t["city"])
            try:
                s = prov.serp(kw, loc)
            except Exception as e:
                # not every 30k town is a DataForSEO location; the state SERP still
                # reflects who ranks for that town's keyword, so fall back rather than
                # silently drop a live market
                if "location" in str(e).lower():
                    try:
                        s = prov.serp(kw, f"{t['stateLong']},United States")
                    except Exception as e2:
                        rows.append({**_base(t, kw), "grade": "ERR", "note": str(e2)[:60]})
                        continue
                else:
                    rows.append({**_base(t, kw), "grade": "ERR", "note": str(e)[:60]})
                    continue
            auth = authority_map(s, prov)
            a = assess(s, "junk cars", auth)
            f = s.get("features", {})
            rows.append({**_base(t, kw), "grade": a["grade"], "p": a["pRank"],
                         "beatable": a["beatableSlots"], "blocked": a["counts"]["blocked"],
                         "mapPack": f.get("mapPack"), "ads": f.get("ads", 0),
                         "cov": a["authorityCoverage"],
                         "top3": [r["url"].split("/")[2].replace("www.", "")
                                  for r in s.get("results", [])[:3]]})
        if i % 20 == 0:
            print(f"    ... {i}/{len(cands)} towns", flush=True)

    # a town is only a BUILD if BOTH its keywords are winnable -- one lucky keyword on a
    # page otherwise locked up is not a market, it is a coin flip
    by_town = {}
    for r in rows:
        if r["grade"] == "ERR":
            continue
        by_town.setdefault((r["city"], r["state"]), []).append(r)
    towns_scored = []
    for (city, st), rs in by_town.items():
        t = next(x for x in cands if x["city"] == city and x["state"] == st)
        ps = [r["p"] for r in rs]
        towns_scored.append({
            "city": city, "state": st, "pop": t["pop"], "pool": t["pool"],
            "vol": t["vol"] if t["pool"] == "clean" else None,
            "cpc": t["cpc"], "pMin": min(ps), "pAvg": sum(ps) / len(ps),
            "beatable": min(r["beatable"] for r in rs),
            "mapPack": any(r["mapPack"] for r in rs),
            "ads": max(r["ads"] for r in rs),
            "top3": rs[0]["top3"]})

    build = [t for t in towns_scored if t["pMin"] >= 0.6]
    build.sort(key=lambda t: (-(t["vol"] or 0), -t["pAvg"]))
    print(f"\n  {'TOWN':22s} {'ST':2s} {'POP':>8s} {'VOL':>5s} {'CPC':>7s} "
          f"{'Pmin':>5s} {'Pavg':>5s} {'BEAT':>4s} {'MAP':>3s}")
    print("  " + "-" * 72)
    for t in build:
        v = f"{t['vol']}" if t["vol"] is not None else "  ?"
        print(f"  {t['city'][:22]:22s} {t['state']:2s} {t['pop']:>8,} {v:>5s} "
              f"${t['cpc']:>6.2f} {t['pMin']:>5.0%} {t['pAvg']:>5.0%} "
              f"{t['beatable']:>4.1f} {'Y' if t['mapPack'] else '-':>3s}")

    errs = [r for r in rows if r["grade"] == "ERR"]
    print(f"\n  BUILDABLE (both keywords P>=60%): {len(build)} of {len(towns_scored)} graded"
          + (f"   |  {len(errs)} SERP errors" if errs else ""))
    print(f"  contested finalists still need a state-scoped volume call to price demand: "
          f"{sum(1 for t in build if t['vol'] is None)}")
    json.dump({"towns": towns_scored, "rows": rows}, open(OUT, "w", encoding="utf-8"),
              indent=2, ensure_ascii=False)
    print(f"  -> scout/out/junkcar_towns_serp.json")


def _base(t, kw):
    return {"city": t["city"], "state": t["state"], "pop": t["pop"], "pool": t["pool"],
            "vol": t["vol"], "cpc": t["cpc"], "kw": kw, "p": 0.0, "beatable": 0,
            "blocked": 0, "mapPack": None, "ads": 0, "cov": 0, "top3": []}


if __name__ == "__main__":
    main()
