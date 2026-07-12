#!/usr/bin/env python
"""
DOMAIN PICKER — find a cheap, available, credible .com for a (city x trade) site.

    python scout/domains.py "Las Vegas, NV" hvac
    python scout/domains.py --board 10          # top 10 markets off the board

THE TWO TRAPS
-------------
1. THE RENEWAL TRAP. Niche TLDs look cheap and are not. Porkbun's own public pricing:

       .com        $11.08 register   $11.08 renew    <- flat, forever
       .repair      $7.72 register   $29.35 renew
       .plumbing    $8.24 register   $58.19 renew    <- 7x on renewal

   Across 100 sites held 3 years:  .com = $3,324   |   .plumbing = $12,462
   The cheap-looking TLD costs nearly 4x. .com is BOTH the most credible AND the
   cheapest long-run. We do not use anything else.

2. THE PREMIUM TRAP. A domain can read "available" and still cost $2,000 because the
   registry flagged it premium. Premium names are almost always SHORT and DICTIONARY --
   which our city+trade names are not. We still flag the risky shapes rather than let a
   surprise land at checkout.

WHAT MAKES A GOOD ONE (and what does not)
-----------------------------------------
Google's 2012 EMD update killed exact-match domains as a RANKING trick. So "vegashvac.com"
does not out-rank on the strength of the name. What the name still does is:
  * a human sees it in the SERP and believes it is a local HVAC company
  * it is easy to say on the phone
Both are CONVERSION, not ranking -- and conversion is the whole business. So we want
short, sayable, obviously-local. Not keyword soup.

HARD RULES:
  * NO hyphens, NO digits          -- reads as spam, kills trust
  * <= 22 chars before the dot      -- if you cannot say it, it does not convert
  * .com only
  * NEVER a real company's name     -- we are not impersonating anyone
"""
import json, os, re, sys, io, time, urllib.request, urllib.error

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
if __name__ == "__main__":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

CACHE = os.path.join(HERE, "cache", "rdap")

# What people actually call the trade. First entry is the strongest.
TRADE_WORDS = {
    "hvac":         ["hvac", "ac", "aircon", "cooling", "air"],
    "plumbing":     ["plumbing", "plumber", "plumbers", "drain"],
    "garage door":  ["garagedoor", "garagedoors", "doors"],
    "water damage": ["waterdamage", "restoration", "flood"],
    "roofing":      ["roofing", "roofers", "roof"],
    "pest":         ["pest", "pestcontrol", "exterminator"],
    "locksmith":    ["locksmith", "locks"],
    "electrician":  ["electric", "electrician", "electrical"],
    "heating":      ["heating", "furnace", "heat"],
    "mold":         ["mold", "moldremoval"],
    "appliance":    ["appliance", "appliancerepair"],
    "fire damage":  ["firedamage", "firerestoration"],
}
# Suffixes a real local company would plausibly use.
SUFFIX = ["pros", "co", "guys", "experts", "team", "hq", "now", "24", "care", "works"]
# Common short forms for cities. Only ones people actually say.
CITY_SHORT = {"las vegas": ["vegas", "lasvegas", "lv"], "los angeles": ["la", "losangeles"],
              "san francisco": ["sf", "sanfrancisco"], "san diego": ["sandiego", "sd"],
              "salt lake city": ["slc", "saltlake"], "fort worth": ["fortworth", "ftworth"],
              "kansas city": ["kansascity", "kc"], "oklahoma city": ["okc", "oklahomacity"],
              "new york": ["nyc", "newyork"]}

BAD = re.compile(r"[^a-z]")


def candidates(city, trade):
    base = city.split(",")[0].strip().lower()
    cities = CITY_SHORT.get(base, []) + [BAD.sub("", base)]
    words = TRADE_WORDS.get(trade.lower(), [BAD.sub("", trade)])
    out = []
    for c in dict.fromkeys(cities):
        for w in words:
            out.append(c + w)              # vegashvac
            out.append(w + c)              # hvacvegas
            for s in SUFFIX:
                out.append(c + w + s)      # vegashvacpros
                out.append(w + c + s)      # hvacvegaspros
    # HARD RULES
    seen, keep = set(), []
    for d in out:
        d = BAD.sub("", d)
        if not d or d in seen or len(d) > 22 or len(d) < 6:
            continue
        seen.add(d)
        keep.append(d + ".com")
    return keep


def rdap(domain):
    """FREE, authoritative registry lookup. 404 == not registered == available."""
    os.makedirs(CACHE, exist_ok=True)
    p = os.path.join(CACHE, domain + ".json")
    if os.path.exists(p):
        return json.load(open(p, encoding="utf-8"))["status"]
    try:
        urllib.request.urlopen(urllib.request.Request(
            f"https://rdap.verisign.com/com/v1/domain/{domain}",
            headers={"User-Agent": "Mozilla/5.0"}), timeout=12)
        st = "TAKEN"
    except urllib.error.HTTPError as e:
        st = "AVAILABLE" if e.code == 404 else f"HTTP{e.code}"
    except Exception:
        return "ERR"                        # do NOT cache a transient failure as truth
    json.dump({"status": st}, open(p, "w"))
    return st


def premium_risk(domain):
    """Short + dictionary = the shape registries flag premium. Ours rarely are, but a
    $2,000 surprise at checkout is not something we discover at checkout."""
    n = domain.split(".")[0]
    if len(n) <= 8:
        return "CHECK — short names are the ones registries price as premium"
    return ""


def score(domain, city, trade):
    """Ranking is NOT the goal here -- Google's 2012 EMD update killed that. TRUST is.
    A human must read it in the SERP and believe it is a real local company."""
    n = domain.split(".")[0]
    s = 100
    s -= max(0, len(n) - 14) * 4            # long names do not get said out loud
    base = BAD.sub("", city.split(",")[0].lower())
    short = CITY_SHORT.get(city.split(",")[0].strip().lower(), [])
    if any(n.startswith(c) for c in short + [base]):
        s += 12                             # city first reads local, not like an ad
    if any(n.endswith(x) for x in SUFFIX):
        s += 6                              # sounds like a company, not a keyword string
    if n.startswith(TRADE_WORDS.get(trade, [""])[0]):
        s -= 6                              # "hvacvegas" reads like SEO bait
    return s


def find(city, trade, want=6, budget=60):
    cands = candidates(city, trade)
    cands.sort(key=lambda d: -score(d, city, trade))
    found, checked = [], 0
    for d in cands:
        if len(found) >= want or checked >= budget:
            break
        st = rdap(d)
        checked += 1
        if st == "AVAILABLE":
            found.append({"domain": d, "score": score(d, city, trade),
                          "risk": premium_risk(d)})
        time.sleep(0.25)                    # be polite to the registry
    return found, checked, len(cands)


def main():
    if len(sys.argv) >= 3 and sys.argv[1] != "--board":
        city, trade = sys.argv[1], sys.argv[2]
        markets = [(city, trade)]
    else:
        n = int(sys.argv[2]) if len(sys.argv) > 2 else 5
        b = json.load(open(os.path.join(HERE, "out", "cityhunt.json"), encoding="utf-8"))
        b = sorted([r for r in b if r["calls"] >= 5], key=lambda r: -r["mo"])[:n]
        markets = [(r["city"], r["trade"]) for r in b]

    bar = "=" * 78
    print(bar)
    print("  DOMAINS — .com only. $11.08 flat, forever. Nothing else is actually cheaper.")
    print(bar)
    for city, trade in markets:
        found, checked, total = find(city, trade)
        print(f"\n  {city} · {trade}   ({checked} of {total} candidates checked)")
        if not found:
            print("    nothing available — the squatters got here first. Widen the suffixes.")
        for f in found:
            risk = f"   ⚠ {f['risk']}" if f["risk"] else ""
            print(f"    ✓ {f['domain']:26s} score {f['score']:>3d}   $11.08/yr{risk}")
    print()
    print(bar)
    print("  Register at Cloudflare Registrar: AT COST, no markup, no renewal gouge —")
    print("  and you need the Cloudflare account for hosting anyway.")
    print(bar)


if __name__ == "__main__":
    main()
