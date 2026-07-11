#!/usr/bin/env python
"""
SCOUT — GATE 2: WINNABLE.
"Can a brand-new site with ZERO backlinks plausibly take an organic slot here?"

This is the gate Niche Hunter didn't have. Its computeDifficulty() counted SERP
FEATURES (packs, aggregators, directories) and had no authority signal at all --
so Home Depot, classified as "a local business", scored as the WEAKEST possible
competitor, and "window installation waukesha" came back as "0 competitors".

We don't score. We DECIDE, and we say why in a sentence you can go and check.

    python scout/serp.py <serp.json>

serp.json = [{"url": "...", "title": "..."}, ...]  (page-one organic, in order)
plus optional {"features": {"mapPack": true, "aiOverview": false, "ads": 3}}
"""
import json, os, re, sys, io
from urllib.parse import urlparse

if __name__ == "__main__":          # a LIBRARY must never rewrap stdout
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
DB = json.load(open(os.path.join(HERE, "competitors.json"), encoding="utf-8"))

# --- verdict classes, and whether a new zero-link site can take that slot ---
BEATABLE   = "BEATABLE"      # thin / EMD / templated lead-gen -- we out-execute these
CONTESTED  = "CONTESTED"     # unknown local business -- needs an authority lookup
BLOCKED    = "BLOCKED"       # national brand / aggregator / big box -- forget it
NEUTRAL    = "NEUTRAL"       # .gov, wikipedia -- occupies a slot, isn't a rival

MIN_BEATABLE_SLOTS = 2       # fewer than this and we're fighting for scraps


def domain(url):
    d = urlparse(url).netloc.lower()
    return d[4:] if d.startswith("www.") else d


def classify(url, title, niche):
    d, path = domain(url), urlparse(url).path.lower()

    if any(d.endswith(s) for s in DB["informational"]["suffixes"]) or \
       any(d == x or d.endswith("." + x) for x in DB["informational"]["domains"]):
        return NEUTRAL, "informational (not a rival for the lead)"

    if d in DB["aggregators"]:
        return BLOCKED, f"aggregator ({d})"
    if d in DB["directories"]:
        return BLOCKED, f"directory ({d})"
    if d in DB["bigbox"]:
        return BLOCKED, f"big box ({d})"

    for n, brands in DB["nationalBrands"].items():
        if n.startswith("$"):
            continue
        if d in brands:
            return BLOCKED, f"national brand ({d})"

    # ---- PROGRAMMATIC CITY SUBDOMAIN: "sturtevant-wi.somedomain.com" ----
    # The strongest beatable signal there is. Somebody spun a city subdomain off a
    # generic (often out-of-state) plumbing domain -- e.g. a Houston plumber serving
    # Sturtevant, Wisconsin. Pure template, zero local truth. This is who we beat.
    labels = d.split(".")
    if len(labels) >= 3:
        sub = labels[0]
        if re.search(r"-(wi|il|mn|ia|mi|[a-z]{2})$", sub) or re.search(r"^[a-z]+-[a-z]+$", sub):
            return BEATABLE, f"programmatic city subdomain ({d})"

    # Templated city/service-area PATH -- someone doing exactly our trick.
    # Beatable: we out-execute them with grounded local facts they don't have.
    if any(re.search(p, path) for p in DB["leadGenPatterns"]["pathPatterns"]):
        return BEATABLE, f"templated city page ({d}{path[:26]})"
    if re.search(r"/[a-z]+-(wi|il|mn|ia|mi)/?$", path):
        return BEATABLE, f"templated city page ({d}{path[:26]})"

    # Exact-match / keyword-stuffed domain -> a lead-gen play, thin.
    root = labels[0] if len(labels) < 3 else labels[-2]
    if len(root) > 20 and root.isalpha():
        return BEATABLE, f"keyword-stuffed domain ({d})"

    # Everything else: a real business we cannot size for free. Say so honestly.
    return CONTESTED, f"unknown local business ({d}) -- needs authority lookup"


def assess(serp, niche):
    results = serp if isinstance(serp, list) else serp.get("results", [])
    features = {} if isinstance(serp, list) else serp.get("features", {})

    rows = []
    for i, r in enumerate(results, 1):
        cls, why = classify(r["url"], r.get("title", ""), niche)
        rows.append((i, cls, why, domain(r["url"])))

    n = lambda c: sum(1 for _, cl, _, _ in rows if cl == c)
    beatable, contested, blocked = n(BEATABLE), n(CONTESTED), n(BLOCKED)

    # An unknown local business is not a free win. Half a slot until an authority
    # lookup says otherwise. FAIL CLOSED: uncertainty counts AGAINST us.
    slots = beatable + contested * 0.5

    # ---- POSITION IS THE DIMENSION THAT ACTUALLY DECIDES TRAFFIC ----
    # Taking "a slot" is worthless if the slot is #8. What matters is: how HIGH can we
    # realistically climb? The best position we can reach is the highest-ranked slot
    # currently held by someone we can displace. If everything above ~#3 is locked, we
    # are pinned below the fold and the clicks are gone -- especially under a map pack.
    takeable = [i for i, cl, _, _ in rows if cl in (BEATABLE, CONTESTED)]
    best_pos = min(takeable) if takeable else None
    top3_takeable = sum(1 for i in takeable if i <= 3)

    # SERP layout. Same-position CTR swings 3.4x on layout; an organic #1 sitting under
    # a map pack is worth far less than any benchmark table promises.
    penalties = []
    if features.get("mapPack"):
        penalties.append("map pack present (we are GBP-ineligible -- locked out of it entirely)")
        slots -= 0.5
    if features.get("aiOverview"):
        penalties.append("AI Overview present (~58% fewer clicks to the top organic result)")
        slots -= 0.5
    if features.get("ads", 0) >= 3:
        penalties.append(f"{features['ads']} ads above the fold")
    slots = max(0, slots)

    # THE GATE ONLY STOPS WALLS.
    # Difficulty is a PRICE, not a wall -- it gets scored downstream (rank.py), not gated.
    # A $400 call in a hard fight can be the best bet on the board; a $10 call in a
    # walkover can be worthless. Only one thing is genuinely binary: a page 1 owned by
    # Home Depot / Roto-Rooter / Angi. A zero-link domain does not have "a chance" there
    # at ANY payout -- in strong SERPs LINKS bind, and we have zero. You cannot pay
    # your way past it.
    from rank import p_rank
    p = p_rank(beatable, contested, blocked, best_pos)
    passed = p > 0.05                      # a wall, and nothing else, is fatal here

    blockers = [w for _, cl, w, _ in rows if cl == BLOCKED]
    grade = ("WALKOVER" if p >= 0.8 else "WINNABLE" if p >= 0.6 else
             "HARD FIGHT" if p >= 0.3 else "BRUTAL" if p > 0.05 else "WALL")
    bits = [f"[{grade}, P(rank) {p:.0%}] Page 1: {beatable} thin/templated, "
            f"{contested} unknown local, {blocked} blocked"
            + (f" ({', '.join(blockers)})" if blockers else "")]
    if best_pos:
        bits.append(f"Best reachable: #{best_pos} ({top3_takeable} of the top 3 displaceable).")
    else:
        bits.append("NOTHING on page 1 is displaceable by a zero-link domain.")
    if not passed:
        bits.append("WALL: page 1 is owned by brands we cannot displace. No payout fixes this.")
    if penalties:
        bits.append("; ".join(penalties) + ".")
    why = "  ".join(bits)

    return {"pass": passed, "beatableSlots": round(slots, 1), "bestPosition": best_pos,
            "top3Takeable": top3_takeable, "why": why, "rows": rows, "pRank": p, "grade": grade,
            "needsAuthorityLookup": [d for _, cl, _, d in rows if cl == CONTESTED],
            "counts": {"beatable": beatable, "contested": contested, "blocked": blocked}}


def main():
    if len(sys.argv) < 2:
        print(__doc__); sys.exit(1)
    serp = json.load(open(sys.argv[1], encoding="utf-8"))
    niche = serp.get("niche", "") if isinstance(serp, dict) else ""
    kw = serp.get("keyword", sys.argv[1]) if isinstance(serp, dict) else sys.argv[1]
    v = assess(serp, niche)

    print("=" * 78)
    print(f"  GATE 2 — WINNABLE?   \"{kw}\"")
    print("=" * 78)
    icon = {BEATABLE: "[+]", CONTESTED: "[?]", BLOCKED: "[X]", NEUTRAL: "[ ]"}
    for i, cls, why, d in v["rows"]:
        print(f"  {i:2d}. {icon[cls]} {cls:9s} {why}")
    print()
    print(f"  beatable slots      : {v['beatableSlots']}   (need >= {MIN_BEATABLE_SLOTS})")
    bp = v['bestPosition']
    print(f"  best position we could reach: {('#' + str(bp)) if bp else 'NONE'}   (need top 3 -- below that the clicks are gone)")
    if v['needsAuthorityLookup']:
        print(f"  needs authority lookup: {', '.join(v['needsAuthorityLookup'])}")
    print()
    print("=" * 78)
    print(f"  VERDICT: {'GO -- winnable' if v['pass'] else 'NO-GO -- not winnable'}")
    print(f"  {v['why']}")
    print("=" * 78)
    sys.exit(0 if v["pass"] else 1)


if __name__ == "__main__":
    main()
