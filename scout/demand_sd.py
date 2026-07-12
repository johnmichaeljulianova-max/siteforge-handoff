#!/usr/bin/env python
"""
SERVICE DIRECT DEMAND — their own advertiser bids, per ZIP, per vertical.

    python scout/demand_sd.py                 # what the board really looks like
    python scout/demand_sd.py Phoenix         # one metro

WHAT THIS FILE IS
-----------------
37 CSVs straight from Service Direct: "Max Cost Per Lead" for every zip they have an
advertiser in. It is the demand side of their marketplace, at the finest grain there is.

IT IS NOT OUR PAYOUT. The column is what an ADVERTISER will pay. Reading $650 as our
money is the eLocal error for the third time. What it gives us is two things nothing
else could:

  1. THE BUYER GATE, EXACTLY.  A zip that is not in the file has NO ADVERTISER. We can
     rank #1 there and earn $0. This is the gate that silently voids everything else,
     and until this file we were guessing at it.

  2. REAL PER-METRO VALUE.     Not a national average, not my bid-scaled guess.

WHAT IT KILLED
--------------
  MILWAUKEE PLUMBING  -- which I recommended all day -- has ZERO ZIPS. No advertiser.
                         No buyer. It earns $0 at any ranking. It was never a market.
  HOUSTON PLUMBING    -- my #1 pick at "26.8x" -- has a median CPL of $20, so it pays
                         us about $9/call. I had scored it at $25-55. The 26.8x was
                         built on a payout 3-6x too high.

AND IT INVERTED THE THING I WAS MOST CONFIDENT ABOUT:
  Phoenix is the AC capital of the country and has the CHEAPEST AC leads on the board
  ($25 CPL). Every contractor in the valley competes, so nobody has to bid up. Volume
  and payout are INVERSELY related there. Las Vegas AC is $160 -- 6.4x Phoenix.

THE SPREAD
----------
Service Direct publishes both sides for plumbing, so we can solve for their cut:
    LA plumbing advertiser CPL (this file):  $20 - $150, median $40
    LA plumbing PUBLISHER payout (their affiliate page): "$35 .. $100+"
    -> at the top: $100 / $150 = 0.67
We use a BAND, 0.43-0.67, and we GATE ON THE LOW END. A brand-new publisher with zero
call history does not get the top of anybody's range.
"""
import csv, glob, io, os, statistics, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SD = os.path.join(HERE, "sd-demand")
if __name__ == "__main__":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

# Derived from SD's own two published numbers for plumbing (see docstring). A BAND,
# because their pricing is a live auction, not a rate card. Gate on the low end.
SPREAD_LO, SPREAD_HI = 0.43, 0.67

# Metro -> zip prefixes.
METRO_ZIPS = {
    # Top ~35 US metros. Zip prefixes -> the metro a Service Direct advertiser sits in.
    "Atlanta":      ("300","301","303","310"),
    "Austin":       ("786","787"),
    "Baltimore":    ("210","211","212"),
    "Boston":       ("021","022","024"),
    "Charlotte":    ("282",),
    "Chicago":      ("606","604","601","600"),
    "Cincinnati":   ("452",),
    "Cleveland":    ("441",),
    "Columbus":     ("432",),
    "Dallas":       ("752","753","750","751"),
    "Denver":       ("800","801","802","803"),
    "Detroit":      ("482","480","481"),
    "Fort Worth":   ("761",),
    "Houston":      ("770","771","772","773","774","775"),
    "Indianapolis": ("462",),
    "Jacksonville": ("322",),
    "Kansas City":  ("641","640","661"),
    "Las Vegas":    ("889","891"),
    "Los Angeles":  ("900","901","902","903","904","905","906","907","908"),
    "Miami":        ("331","330"),
    "Milwaukee":    ("532",),
    "Minneapolis":  ("554","553","551"),
    "Nashville":    ("372",),
    "New Orleans":  ("701",),
    "Oklahoma City":("731","730"),
    "Orlando":      ("328","327","348"),
    "Philadelphia": ("191","190"),
    "Phoenix":      ("850","851","852","853"),
    "Pittsburgh":   ("152",),
    "Portland":     ("972","970"),
    "Raleigh":      ("276","275"),
    "Sacramento":   ("958","956"),
    "Salt Lake City":("841",),
    "San Antonio":  ("782","781"),
    "San Diego":    ("921","920"),
    "Seattle":      ("981","980"),
    "St Louis":     ("631","630"),
    "Tampa":        ("335","336","337"),
    "Tucson":       ("857",),
}

# Our keyword trades -> Service Direct's vertical file names.
TRADE_FILE = {
    "plumbing": "Plumbing",
    "hvac": "Air Conditioning",
    "heating": "Heating",
    "roofing": "Roofing",
    "pest": "Pest Control",
    "water damage": "Water Damage Restoration",
    "mold": "Mold Removal",
    "garage door": "Garage Doors",
    "locksmith": "Locksmith",
    "electrician": "Electrician",
    "fire damage": "Fire Damage Restoration",
    "appliance repair": "Appliance Repair",
}


def load(vertical):
    f = os.path.join(SD, vertical + ".csv")
    if not os.path.exists(f):
        return {}
    out = {}
    for r in csv.DictReader(open(f, encoding="utf-8-sig")):
        z = (r.get("Zip Code") or "").strip()
        c = (r.get("Max Cost Per Lead") or "").replace("$", "").replace(",", "").strip()
        if z and c:
            try:
                out[z] = float(c)
            except ValueError:
                pass
    return out


_CACHE = {}


def cpl(trade, metro):
    """Advertiser Max CPL in this metro. None = NO ADVERTISER = the market earns $0."""
    vert = TRADE_FILE.get(trade.lower())
    if not vert:
        return None
    if vert not in _CACHE:
        _CACHE[vert] = load(vert)
    d = _CACHE[vert]
    pre = METRO_ZIPS.get(metro)
    if not pre or not d:
        return None
    vals = [c for z, c in d.items() if z.startswith(pre)]
    if not vals:
        return None
    return {"median": statistics.median(vals), "min": min(vals), "max": max(vals),
            "zips": len(vals)}


def payout(trade, metro):
    """
    What WE would receive. Returns (lo, hi, why) or (None, None, why).
    GATE ON `lo`. We are a new publisher with no call history -- we get the bad Tuesday.
    """
    c = cpl(trade, metro)
    if not c:
        return None, None, (f"NO ADVERTISER for {trade} in {metro}. Zero zips in Service "
                            f"Direct's own data. We can rank #1 and earn $0.")
    lo = c["median"] * SPREAD_LO
    hi = c["median"] * SPREAD_HI
    return lo, hi, (f"SD advertiser CPL median ${c['median']:.0f} across {c['zips']} zips "
                    f"x spread {SPREAD_LO}-{SPREAD_HI}")


def main():
    only = sys.argv[1] if len(sys.argv) > 1 else None
    metros = [only] if only else list(METRO_ZIPS)
    bar = "=" * 96
    print(bar)
    print("  SERVICE DIRECT — REAL PUBLISHER PAYOUT BY METRO  (their advertiser bids x the spread)")
    print(bar)
    print(f"  gate on the LOW end. '—' = NO BUYER = the market earns $0 at any ranking.\n")
    print(f"  {'TRADE':16s} " + " ".join(f"{m[:10]:>11s}" for m in metros))
    print("  " + "-" * (16 + 12 * len(metros)))
    for t in TRADE_FILE:
        cells = []
        for m in metros:
            lo, hi, _ = payout(t, m)
            cells.append(f"{'$'+format(lo,'.0f')+'-'+format(hi,'.0f'):>11s}" if lo else f"{'—':>11s}")
        print(f"  {t:16s} " + " ".join(cells))
    print("  " + "-" * (16 + 12 * len(metros)))


if __name__ == "__main__":
    main()
