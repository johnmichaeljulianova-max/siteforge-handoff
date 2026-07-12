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
sys.path.insert(0, HERE)
DB = json.load(open(os.path.join(HERE, "competitors.json"), encoding="utf-8"))
from providers import provider, authority_tier

# --- verdict classes, and whether a new zero-link site can take that slot ---
BEATABLE   = "BEATABLE"      # thin / EMD / templated lead-gen -- we out-execute these
CONTESTED  = "CONTESTED"     # unknown local business -- needs an authority lookup
BLOCKED    = "BLOCKED"       # national brand / aggregator / big box -- forget it
NEUTRAL    = "NEUTRAL"       # .gov, wikipedia -- occupies a slot, isn't a rival

MIN_BEATABLE_SLOTS = 2       # fewer than this and we're fighting for scraps


def domain(url):
    d = urlparse(url).netloc.lower()
    return d[4:] if d.startswith("www.") else d


def root_domain(d):
    """The registrable domain -- the thing that actually CARRIES authority.
    A junk city subdomain inherits its parent's strength, so we must size the
    PARENT: sturtevant-wi.peoplesplumbinghouston.com -> peoplesplumbinghouston.com"""
    labels = d.split(".")
    return ".".join(labels[-2:]) if len(labels) > 2 else d


def classify_shape(url, title, niche):
    """SHAPE ONLY -- what the URL looks like. This is what we had, and on its own it
    is a guess: it cannot tell a thin page on a JUNK domain from a thin page on a
    STRONG one. apply_authority() below is what turns the guess into a measurement."""
    d, path = domain(url), urlparse(url).path.lower()

    # MATCH ON THE REGISTRABLE DOMAIN, NOT THE HOSTNAME.
    # Caught on live data: "milwaukee.pauldavis.com/service-area/racine" never matched
    # the brand list (which holds "pauldavis.com"), so it FELL THROUGH to the
    # programmatic-city-subdomain rule and came back BEATABLE -- a national restoration
    # franchise scored as a free win. Two bugs compounding in the same direction.
    # A brand on a city subdomain is still that brand.
    root = root_domain(d)

    if any(d.endswith(s) for s in DB["informational"]["suffixes"]) or \
       any(d == x or d.endswith("." + x) for x in DB["informational"]["domains"]):
        return NEUTRAL, "informational (not a rival for the lead)"

    if d in DB["aggregators"] or root in DB["aggregators"]:
        return BLOCKED, f"aggregator ({d})"
    if d in DB["directories"] or root in DB["directories"]:
        return BLOCKED, f"directory ({d})"
    if d in DB["bigbox"] or root in DB["bigbox"]:
        return BLOCKED, f"big box ({d})"

    for n, brands in DB["nationalBrands"].items():
        if n.startswith("$"):
            continue
        if d in brands or root in brands:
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


# --------------------------------------------------------------------------------
# THE FIX.
#
# Shape alone called infinityroofing.com/wi/service-areas/waukesha/windows BEATABLE --
# purely because the URL is a templated city page. But Infinity Exteriors is a real,
# established company with a real link profile. A thin PAGE on a STRONG DOMAIN is
# nothing like a thin page on sturtevant-wi.peoplesplumbinghouston.com.
#
# Shape tells us how much EFFORT the page took. Authority tells us how much WEIGHT is
# behind it. Only the second one decides whether a zero-link site can displace it --
# because in local SERPs, links are what bind, and we start with none.
#
# So authority moves verdicts in BOTH directions, and both directions matter:
#   thin page  + strong domain  ->  we were WRONG to call this a free win
#   real biz   + weak domain    ->  we were WRONG to be afraid of it
# The second one is where the money is. Most "unknown local business" slots are held
# by somebody with 4 backlinks and a Wix site, and we were pricing them at half a slot.
# --------------------------------------------------------------------------------
def apply_authority(cls, why, d, auth):
    tier = authority_tier(auth)
    if cls in (NEUTRAL, BLOCKED) or tier == "UNKNOWN":
        # UNKNOWN keeps the shape verdict AND its fail-closed half-slot. We never
        # promote a domain to BEATABLE on missing data -- absence of evidence is not
        # evidence of weakness.
        return cls, why

    # Report the metric the tier was ACTUALLY decided on. This printed "DR 0" for every
    # OpenPageRank record (it was reading DataForSEO's `rank` field), which made a
    # correctly-tiered STRONG domain look like a zero. A wrong number in a log becomes a
    # wrong number in a decision.
    rd = auth.get("referringDomains") or 0
    if auth.get("provider") == "openpagerank":
        sig = f"OPR {auth.get('opr')}, {rd} ref domains"
    else:
        sig = f"DR {auth.get('rank') or 0}, {rd} ref domains"

    if tier == "STRONG":
        return BLOCKED, (f"{why.split(' (')[0]} BUT STRONG DOMAIN ({d}: {sig}) -- "
                         f"a thin page backed by real authority. Zero links does not take this.")
    if tier == "MEDIUM":
        return CONTESTED, f"established domain ({d}: {sig}) -- a real fight"
    # WEAK
    if cls == CONTESTED:
        return BEATABLE, f"local business but WEAK domain ({d}: {sig}) -- this is who we beat"
    return BEATABLE, f"{why.split(' (')[0]} on a weak domain ({d}: {sig})"


def authority_map(serp, prov=None):
    """Look up every domain on the page that we cannot size from shape alone.
    Cached in providers.py, so a repeat hunt over the same metro costs nothing."""
    prov = prov or provider()
    results = serp if isinstance(serp, list) else serp.get("results", [])
    out = {}
    for r in results:
        d = domain(r["url"])
        root = root_domain(d)
        if root not in out:
            try:
                out[root] = prov.authority(root)
            except Exception as e:              # never let a lookup failure fake a win
                out[root] = None
                print(f"  ! authority lookup failed for {root}: {e}", file=sys.stderr)
    return out


def assess(serp, niche, auth=None):
    results = serp if isinstance(serp, list) else serp.get("results", [])
    features = {} if isinstance(serp, list) else serp.get("features", {})
    auth = auth or {}

    rows = []
    for i, r in enumerate(results, 1):
        d = domain(r["url"])
        a = auth.get(root_domain(d))
        cls, why = classify_shape(r["url"], r.get("title", ""), niche)
        cls, why = apply_authority(cls, why, d, a)
        # 5th field: was this slot MEASURED, or is the verdict a shape guess? An
        # unmeasured BEATABLE is a hypothesis and gets priced as one downstream.
        sized = bool(a) and authority_tier(a) != "UNKNOWN"
        rows.append((i, cls, why, d, sized))

    n = lambda c: sum(1 for r in rows if r[1] == c)
    beatable, contested, blocked = n(BEATABLE), n(CONTESTED), n(BLOCKED)

    # An unknown local business is not a free win. Half a slot until an authority
    # lookup says otherwise. FAIL CLOSED: uncertainty counts AGAINST us.
    slots = beatable + contested * 0.5

    # ---- POSITION IS THE DIMENSION THAT ACTUALLY DECIDES TRAFFIC ----
    # Taking "a slot" is worthless if the slot is #8. What matters is: how HIGH can we
    # realistically climb? The best position we can reach is the highest-ranked slot
    # currently held by someone we can displace. If everything above ~#3 is locked, we
    # are pinned below the fold and the clicks are gone -- especially under a map pack.
    takeable = [r[0] for r in rows if r[1] in (BEATABLE, CONTESTED)]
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
    # Pass `rows` -- the POSITIONAL classification. Counts alone cannot tell #1/#2/#3
    # from #8/#9/#10, and that difference is the entire commercial question.
    p = p_rank(beatable, contested, blocked, best_pos, rows)
    passed = p > 0.05                      # a wall, and nothing else, is fatal here

    blockers = [r[2] for r in rows if r[1] == BLOCKED]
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

    # HOW MUCH OF THIS VERDICT IS MEASURED, AND HOW MUCH IS STILL A GUESS?
    # A verdict built on 2/10 authority lookups is a shape-guess wearing a number.
    # Say so, out loud, in the output -- do not let it pass as measurement.
    sized = sum(1 for r in rows if r[4])
    coverage = sized / len(rows) if rows else 0.0

    return {"pass": passed, "beatableSlots": round(slots, 1), "bestPosition": best_pos,
            "top3Takeable": top3_takeable, "why": why, "rows": rows, "pRank": p, "grade": grade,
            "authorityCoverage": round(coverage, 2),
            "needsAuthorityLookup": [r[3] for r in rows if not r[4]],
            "counts": {"beatable": beatable, "contested": contested, "blocked": blocked}}


classify = classify_shape          # back-compat for hunt.py / site.py / fixtures


def main():
    if len(sys.argv) < 2:
        print(__doc__); sys.exit(1)
    serp = json.load(open(sys.argv[1], encoding="utf-8"))
    niche = serp.get("niche", "") if isinstance(serp, dict) else ""
    kw = serp.get("keyword", sys.argv[1]) if isinstance(serp, dict) else sys.argv[1]

    auth = authority_map(serp) if "--authority" in sys.argv else {}
    v = assess(serp, niche, auth)

    print("=" * 78)
    print(f"  GATE 2 — WINNABLE?   \"{kw}\"")
    print("=" * 78)
    icon = {BEATABLE: "[+]", CONTESTED: "[?]", BLOCKED: "[X]", NEUTRAL: "[ ]"}
    for i, cls, why, d, sized in v["rows"]:
        print(f"  {i:2d}. {icon[cls]} {cls:9s} {why}")
    print()
    print(f"  beatable slots      : {v['beatableSlots']}   (need >= {MIN_BEATABLE_SLOTS})")
    bp = v['bestPosition']
    print(f"  best position we could reach: {('#' + str(bp)) if bp else 'NONE'}   (need top 3 -- below that the clicks are gone)")

    cov = v["authorityCoverage"]
    if cov == 0:
        print(f"  authority data      : NONE — this verdict is a SHAPE GUESS, not a measurement.")
        print(f"                        (run with --authority, SCOUT_PROVIDER=dataforseo)")
    else:
        print(f"  authority data      : {cov:.0%} of page 1 sized by real link data")
    if v['needsAuthorityLookup']:
        print(f"  still unsized       : {', '.join(v['needsAuthorityLookup'])}")
    print()
    print("=" * 78)
    print(f"  VERDICT: {'GO -- winnable' if v['pass'] else 'NO-GO -- not winnable'}")
    print(f"  {v['why']}")
    print("=" * 78)
    sys.exit(0 if v["pass"] else 1)


if __name__ == "__main__":
    main()
