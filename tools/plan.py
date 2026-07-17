#!/usr/bin/env python
"""
PAGE PLAN — the contract between the SCOUT and the FACTORY.

    python tools/plan.py <scout/out/site-*.json> <business-profile.json>  [-o site-spec.json]

The sitemap is NOT chosen by hand. It is DERIVED from the scout's verdict.

Rules (CONTENT_RULES.md §1, PIPELINE.md §1) -- all enforced here, not by good intentions:

  1. A city the scout DROPPED never becomes a page. Not at any volume.
     (Husher failed Gate 4 -- no government, no utility, nothing true to say. Building it
      would produce a template with the town name swapped, i.e. a doorway page.)

  2. Same-intent keywords are CLUSTERED onto ONE page.
     One page per keyword MANUFACTURES the near-duplicate doorway pattern. This is how
     procedural generators kill themselves.

  3. Every page carries its provenance: which keyword, which volume, which gates it
     passed, and what EV it is expected to produce. If a page cannot name why it exists,
     it does not exist.

  4. Gate 4's fact sources become the SHOPPING LIST for fact acquisition -- the scout
     already worked out what makes this town distinctive; the factory goes and gets it.
"""
import json, os, re, sys, io
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import factory_policy
from stylekit import style_for
from shorts import default_short

if __name__ == "__main__":          # a LIBRARY must never rewrap stdout
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

STOP = {"wi", "wisconsin", "near", "me", "in", "the", "a", "best", "top", "local"}


def slugify(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def intent_key(kw, city_names):
    """Two keywords share an intent if they reduce to the same content words.
    'plumber sturtevant wi' / 'sturtevant plumber' / 'plumber near me sturtevant'
    are ONE page. Splitting them into three is the doorway pattern."""
    t = kw.lower()
    for c in city_names:
        t = t.replace(c.lower(), " CITY ")
    toks = [w for w in re.findall(r"[a-z]+", t) if w not in STOP]
    return " ".join(sorted(set(toks)))


def build(scout, biz):
    cities = [p["city"] for p in scout["pages"]]
    city_names = [c.split(",")[0] for c in cities]
    dropped = {d["city"] for d in scout.get("dropped", [])}

    services = biz["services"]
    pages = []

    # --- HOME: the hub. Owns the head term; covers every service. -----------------
    pages.append({
        "slug": "index", "type": "home",
        "focusKeyword": biz.get("headKeyword", f"{biz['niche']['noun']} {biz['primaryCity'].split(',')[0].lower()}"),
        "why": "hub — owns the head term, routes to every service and city",
        "factSubjects": ["business", "region", biz["niche"]["plural"]],
    })

    # --- SERVICE pages: one per service, no city facts (they'd cannibalise) --------
    for s in services:
        pages.append({
            "slug": s["slug"], "type": "service",
            "focusKeyword": s["focusKeyword"],
            "why": f"service page — deep on {s['name']}, distinct intent from the hub",
            "factSubjects": ["business", "region", biz["niche"]["plural"]],
        })

    # --- CITY pages: ONLY those the scout cleared. Keywords CLUSTERED. -------------
    #
    # THE PRIMARY CITY GETS NO CITY PAGE. The homepage IS the primary city's page.
    # Building /racine alongside an index that owns "plumber racine wi" is textbook
    # keyword cannibalisation -- two pages, one intent, which is the doorway pattern.
    # Its keywords and its facts fold into the hub instead.
    primary = biz["primaryCity"].split(",")[0].strip().lower()
    service_kws = {s["focusKeyword"].lower() for s in services}

    for p in scout["pages"]:
        city = p["city"]
        short = city.split(",")[0]
        if short.strip().lower() == primary:
            hub = pages[0]
            hub["clusteredKeywords"] = sorted(set(p.get("keywords", [])) - service_kws)
            hub["scout"] = {"volume": p["volume"], "position": p["position"],
                            "beatableSlots": p["beatableSlots"], "truthScore": p["truthScore"],
                            "evLow": p["evLow"], "evHigh": p["evHigh"]}
            hub["factSubjects"].append(slugify(short))
            hub["why"] += f" | absorbs the {short} city page (primary city — no separate page)"
            continue
        kws = p.get("keywords") or [p["keyword"]]
        clusters = defaultdict(list)
        for k in kws:
            if k.lower() in service_kws:      # the SERVICE page owns this intent
                continue
            clusters[intent_key(k, city_names)].append(k)

        # every cluster for a city collapses onto that city's ONE page
        allkw = sorted({k for ks in clusters.values() for k in ks})
        pages.append({
            "slug": slugify(short), "type": "city",
            "focusKeyword": p["keyword"],
            "clusteredKeywords": allkw,
            "why": (f"scout GO — {p['beatableSlots']:g} beatable slots, reachable #{p['position']}, "
                    f"truth {p['truthScore']}, est ${p['evLow']}-${p['evHigh']}/mo"),
            "scout": {"volume": p["volume"], "position": p["position"],
                      "beatableSlots": p["beatableSlots"], "truthScore": p["truthScore"],
                      "evLow": p["evLow"], "evHigh": p["evHigh"]},
            "factSubjects": ["business", "region", biz["niche"]["plural"], slugify(short)],
            "requiredFacts": ["sewer", "permit", "housing", "water", "geo"],
        })

    # --- ABOUT / CONTACT: short, honest, no city facts ----------------------------
    # These are NOT money pages. They get DISTINCT navigational keywords -- giving them
    # the same one makes them compete with each other for no gain.
    brand = biz.get("brandKeyword", biz["spec"]["business"]["name"].lower())
    for slug, typ, kw, why in [
            ("about",   "about",   f"about {brand}",   "trust/E-E-A-T — competence SHOWN, not claimed"),
            ("contact", "contact", f"contact {brand}", "the conversion destination")]:
        pages.append({"slug": slug, "type": typ, "focusKeyword": kw, "why": why,
                      "factSubjects": ["business", "region", biz["niche"]["plural"]]})

    spec = factory_policy.normalize_spec(biz["spec"])
    spec["niche"] = biz["niche"]
    # FLOOR: every service card needs a one-line descriptor. A writer (tools/shorts.py accept) may
    # improve on it later, but no site ships with a blank card or a dangling "— " on its links.
    # Deterministic and claim-free, so scaffolding can never introduce an unbacked claim.
    for s in services:
        if not (s.get("short") or "").strip():
            s["short"] = default_short(s["name"])
    spec["services"] = services
    spec["cities"] = [{"name": c.split(",")[0], "slug": slugify(c.split(",")[0]),
                       "state": c.split(",")[-1].strip()} for c in cities]

    # --- ART DIRECTION: the factory picks the look, and we WRITE it into the spec ----
    # Resolved from the shared trade registry (engine/src/lib/stylekit.json) and seeded by this
    # site's own domain, so two sites in the same trade are never twins. It is written in rather
    # than left to render-time for two reasons:
    #   1. every consumer -- renderer, ledger charts (images.py), scorer -- then reads ONE
    #      explicit palette, so none of them can disagree about what colour this site is;
    #   2. it PINS the site's identity: editing the shared registry later must never silently
    #      restyle a site that is already live.
    # A business profile that already states colours/theme wins; we only fill what is missing.
    art = style_for(spec.get("niche", {}),
                    spec.get("business", {}).get("domain") or spec.get("business", {}).get("name", ""))
    brand = spec.setdefault("brand", {})
    if not brand.get("colors"):
        brand["colors"] = art["palette"]
        brand["$comment_colors"] = (
            "Auto art-direction from the trade registry (engine/src/lib/stylekit.json): "
            + art["why"] + ". Seeded by domain so two sites in this trade differ. "
            "Edit freely — an explicit palette always wins.")
    if not brand.get("theme"):
        brand["theme"] = art["theme"]

    spec["pages"] = pages
    spec["_scout"] = {
        "verdict": scout["verdict"],
        "evMonthly": [scout["evLow"], scout["evHigh"]],
        "cost": scout["cost"],
        "droppedCities": [{"city": d["city"], "failed": d["failed"]} for d in scout.get("dropped", [])],
        "$comment": "The sitemap is DERIVED from these gates, not chosen. A dropped city "
                    "never becomes a page -- at any volume.",
    }
    return spec, dropped


def main():
    if len(sys.argv) < 3:
        print(__doc__); sys.exit(1)
    scout = json.load(open(sys.argv[1], encoding="utf-8"))
    biz = json.load(open(sys.argv[2], encoding="utf-8"))
    spec, dropped = build(scout, biz)

    bar = "=" * 84
    print(bar)
    print(f"  PAGE PLAN — derived from the scout, not chosen")
    print(bar)
    by = defaultdict(list)
    for p in spec["pages"]:
        by[p["type"]].append(p)
    for typ in ("home", "service", "city", "about", "contact"):
        for p in by.get(typ, []):
            print(f"  /{p['slug']:<18s} {typ:8s}  kw: {p['focusKeyword']}")
            print(f"   {'':19s}           {p['why']}")
            if p.get("clusteredKeywords") and len(p["clusteredKeywords"]) > 1:
                print(f"   {'':19s}           clustered: {', '.join(p['clusteredKeywords'])}")
    print()
    if dropped:
        print("  NOT BUILT (the scout dropped these -- they never become pages):")
        for d in scout.get("dropped", []):
            print(f"    X /{slugify(d['city'].split(',')[0]):<16s} failed {', '.join(d['failed'])}")
    print()
    print(f"  {len(spec['pages'])} pages   |   scout says {scout['verdict']}: "
          f"${scout['evLow']}-${scout['evHigh']}/mo vs ${scout['cost']}/mo")
    print(bar)

    out = "-o" in sys.argv and sys.argv[sys.argv.index("-o") + 1]
    if out:
        json.dump(spec, open(out, "w", encoding="utf-8"), indent=2, ensure_ascii=False)
        print(f"\n  -> {out}")
    # A NO-GO scout must not silently produce a buildable spec.
    sys.exit(0 if scout["verdict"] in ("GO", "GO-EXPERIMENT") else 1)


if __name__ == "__main__":
    main()
