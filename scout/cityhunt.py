#!/usr/bin/env python
"""
CITY HUNT — every (city x trade) in America where Service Direct has a live buyer.

    python scout/cityhunt.py

THE UNIT IS THE SITE. One city, one trade -- "mesaplumber.com". That is the thing we
actually build, and it is also exactly how Service Direct's data is shaped.

WHY A FUNNEL AND NOT A SWEEP
----------------------------
57,186 (city x vertical) markets have a live advertiser. SERPing all of them costs $114
and takes days. But the three gates have wildly different prices:

    BUYER    FREE       Service Direct's own per-zip data
    VOLUME   ~$0.0001   ~1,000 keywords per $0.09 call (national location)
    SERP     $0.002     one at a time, and it is the expensive one

So we let the cheap gates do the killing. Buyer first (free), then volume (nearly free),
and we only pay for a SERP on markets that already have a buyer AND real demand.

WHAT WE ALREADY KNOW GOES WRONG, AND IS GUARDED AGAINST
------------------------------------------------------
  * NO BUYER IS SILENT. Spokane has 4,470 searches/mo and ZERO Service Direct advertisers.
    Green Bay too. Waukesha plumbing too. Rank #1, earn $0. This gate runs FIRST.
  * SMALL TOWNS ARE NOT EASIER. Measured: Boise plumber 31% P(rank), LA garage door pages
    35-56%. The "nobody competes in small towns" theory is false. We measure, not assume.
  * THE TRADE PICKS THE CITY. "plumber <city>" holds 480-2,400/mo everywhere. "hvac <city>"
    only exists in hot climates -- Waukesha HVAC is 60/mo. Do not seed a trade into a
    climate that does not want it; let volume kill it.
  * PRICE OFF THE FLOOR. Advertiser CPL x 0.43 (the low end of the spread solved from
    Service Direct's own two published plumbing numbers). We are a new publisher with no
    call history: we get the bad Tuesday, not the Los Angeles moment.
"""
import json, os, re, sys, io, time, statistics, csv, glob
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
if __name__ == "__main__":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

from providers import DataForSEO, provider, BUDGET, BudgetExceeded
from serp import assess, authority_map

SPREAD_LO = 0.43
BILLABLE, CTR, MAP, CALL = 0.60, 0.15, 0.55, 0.10
BUILD, RUN_MO, HORIZON = 200, 5, 24

# SD vertical file -> (our trade, the keyword head we would actually target)
TRADES = {
    "Plumbing":                 ("plumbing",     "plumber"),
    "Air Conditioning":         ("hvac",         "ac repair"),
    "Heating":                  ("heating",      "furnace repair"),
    "Roofing":                  ("roofing",      "roof repair"),
    "Garage Doors":             ("garage door",  "garage door repair"),
    "Water Damage Restoration": ("water damage", "water damage restoration"),
    "Mold Removal":             ("mold",         "mold removal"),
    "Pest Control":             ("pest",         "pest control"),
    "Electrician":              ("electrician",  "electrician"),
    "Appliance Repair":         ("appliance",    "appliance repair"),
    "Locksmith":                ("locksmith",    "locksmith"),
    "Fire Damage Restoration":  ("fire damage",  "fire damage restoration"),
}

MIN_ZIPS = 3        # a single stray zip is not a market
# Volume floor. Lower it to reach the LONG TAIL: smaller markets have weaker page-1
# incumbents, which is exactly where "winnable" lives (env-tunable for a wider hunt).
MIN_VOL  = int(os.environ.get("CITYHUNT_MINVOL", "300"))
MIN_PAY  = 15       # a $9 locksmith call is not worth a website


def sd_markets():
    """Every (city, trade) Service Direct has a live advertiser in. FREE."""
    z2c = json.load(open(os.path.join(HERE, "geo", "zip2city.json"), encoding="utf-8"))
    out = defaultdict(lambda: defaultdict(list))
    for f in glob.glob(os.path.join(HERE, "sd-demand", "*.csv")):
        vert = os.path.basename(f)[:-4]
        if vert not in TRADES:
            continue
        for r in csv.DictReader(open(f, encoding="utf-8-sig")):
            z = (r.get("Zip Code") or "").strip()
            c = (r.get("Max Cost Per Lead") or "").replace("$", "").replace(",", "").strip()
            cc = z2c.get(z)
            if not (z and c and cc):
                continue
            try:
                out[f"{cc[0]}, {cc[1]}"][vert].append(float(c))
            except ValueError:
                pass
    return out


def main():
    p, prov = DataForSEO(), provider()
    cities = json.load(open(os.path.join(HERE, "geo", "dfs_cities.json"), encoding="utf-8"))
    sd = sd_markets()

    # ---- GATE 1: BUYER (free) --------------------------------------------------------
    cands = []
    for city, verts in sd.items():
        loc = cities.get(city)
        if not loc:                       # not a SERP-able city in DataForSEO
            continue
        for vert, cpls in verts.items():
            if len(cpls) < MIN_ZIPS:
                continue
            pay = statistics.median(cpls) * SPREAD_LO
            if pay < MIN_PAY:
                continue
            trade, head = TRADES[vert]
            cands.append({"city": city, "loc": loc["name"], "trade": trade,
                          "kw": f"{head} {city.split(',')[0].lower()}",
                          "pay": pay, "zips": len(cpls)})
    print(f"  GATE 1 BUYER (free)    : {len(cands):,} (city x trade) markets with a live advertiser",
          file=sys.stderr)

    # ---- GATE 2: VOLUME (~$0.09 per 1,000 keywords) -----------------------------------
    vols = {}
    B = 700
    for i in range(0, len(cands), B):
        batch = cands[i:i + B]
        try:
            v = p.volume([c["kw"] for c in batch], "United States")
            vols.update(v)
        except BudgetExceeded as e:
            print(f"  ! {e}", file=sys.stderr); break
        except Exception as e:
            print(f"  ! volume batch {i}: {e}", file=sys.stderr)
        print(f"    volume {min(i+B, len(cands)):,}/{len(cands):,}  (${BUDGET.spent:.2f})",
              file=sys.stderr)

    live = []
    for c in cands:
        d = vols.get(c["kw"]) or {}
        c["vol"] = d.get("volume", 0)
        c["cpc"] = d.get("cpc", 0) or 0
        if c["vol"] >= MIN_VOL:
            # provisional EV, before we know if we can rank. Ranks the SERP spend.
            c["prov"] = c["vol"] * CTR * MAP * CALL * BILLABLE * c["pay"]
            live.append(c)
    # Optional TRADE FILTER: spend the (expensive) winnability scan only on the trades where
    # winnable actually lives -- fragmented local trades (locksmith, garage door, pest) beat
    # franchise-owned ones (water damage, hvac). Comma-separated trade slugs.
    frag = os.environ.get("CITYHUNT_TRADES")
    if frag:
        keep = {t.strip().lower() for t in frag.split(",")}
        live = [c for c in live if c["trade"].lower() in keep]
    live.sort(key=lambda c: -c["prov"])
    print(f"  GATE 2 VOLUME (${BUDGET.spent:.2f}) : {len(live):,} survive >={MIN_VOL}/mo",
          file=sys.stderr)

    # ---- GATE 3: WINNABLE (the expensive one -- only on survivors) ---------------------
    TOP = int(os.environ.get("CITYHUNT_SERPS", "400"))
    board = []
    for i, c in enumerate(live[:TOP]):
        try:
            s = p.serp(c["kw"], c["loc"])
        except BudgetExceeded as e:
            print(f"  ! {e}", file=sys.stderr); break
        except Exception:
            continue
        a = assess(s, c["trade"], authority_map(s, prov))
        if not a["pass"]:
            continue
        mult = MAP if s["features"].get("mapPack") else 1.0
        calls = c["vol"] * CTR * mult * CALL * BILLABLE * a["pRank"]
        mo = calls * c["pay"]
        gross = mo * max(0, HORIZON - 9)
        cost = BUILD + RUN_MO * HORIZON
        board.append({**c, "pRank": a["pRank"], "grade": a["grade"],
                      "calls": calls, "mo": mo, "roi": (gross - cost) / cost,
                      "cov": a["authorityCoverage"]})
        if i % 25 == 0:
            print(f"    serp {i}/{min(TOP,len(live))}  ${BUDGET.spent:.2f}", file=sys.stderr)
        time.sleep(0.25)

    board.sort(key=lambda r: -r["mo"])
    os.makedirs(os.path.join(HERE, "out"), exist_ok=True)
    out_path = os.environ.get("CITYHUNT_OUT") or os.path.join(HERE, "out", "cityhunt.json")
    json.dump(board, open(out_path, "w"), indent=1)
    print(f"\n  {len(board):,} scored  |  spent ${BUDGET.spent:.2f}  -> scout/out/cityhunt.json",
          file=sys.stderr)


if __name__ == "__main__":
    main()
