#!/usr/bin/env python
"""
SiteForge GROUNDING AUDIT — runs every oracle across every generated page.

This is the checker that judges the caged generator's output BEFORE a human sees it
(PIPELINE.md 3.5). Nothing reaches review until it is mechanically clean.

  python tools/audit.py
"""
import json, re, sys, os, glob, itertools

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ledger import load_ledger, check_prose      # rewraps stdout for utf-8 itself

# ROOT = the SITE this tool operates on. Shared from engine/tools, so it is told which
# site via SITEFORGE_SITE; falls back to two-levels-up for the legacy copied-in layout.
ROOT = os.environ.get("SITEFORGE_SITE") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Customer-facing claims we NEVER generate (GROUNDING.md Layer 4).
# Deliberately narrow: "plan review" is not a customer review; "video inspection" is not a claim.
FORBIDDEN = re.compile(
    r"\b(customer reviews?|testimonials?|star rating|what our customers|"
    r"licensed and insured|award[- ]winning|top[- ]rated|#\s*1\b|voted best|"
    r"years of experience|thousands of (?:jobs|customers|homes|projects)|"
    r"we guarantee|our warranty|best in (?:town|the area|racine))\b", re.I)


def page_prose(p):
    parts = [p.get("h1", ""), p.get("heroSub", ""), p.get("title", ""), p.get("description", "")]
    for b in p.get("blocks", []):
        if b.get("heading"):
            parts.append(b["heading"])
        for it in b.get("items", []):
            for k in ("text", "q", "a"):
                if it.get(k):
                    parts.append(it[k])
    # Newline-separated, NOT space-separated. Joining with spaces made the first word of
    # every bullet / FAQ question stop looking sentence-initial, so the proper-noun oracle
    # flagged ordinary words ("My", "Some", "Go") as invented names.
    return "\n".join(parts)


def shingles(t, n=5):
    w = re.findall(r"[a-z]+", t.lower())
    return set(tuple(w[i:i + n]) for i in range(len(w) - n + 1))


def jac(a, b):
    return len(a & b) / len(a | b) if (a | b) else 0.0


def main():
    facts, spec = load_ledger()
    by_id = {f["id"]: f for f in facts}
    cities = {c["slug"] for c in spec["cities"]}

    pages = {}
    for fp in sorted(glob.glob(os.path.join(ROOT, "content", "pages", "*.json"))):
        p = json.load(open(fp, encoding="utf-8"))
        pages[p["slug"]] = p

    print("=" * 84)
    print("  GROUNDING AUDIT — every generated page vs the fact ledger")
    print("=" * 84)
    print(f"  {'PAGE':16s} {'WORDS':>6s} {'CITES':>6s} {'FACTS':>6s} {'BADID':>6s} {'NUM':>4s} {'NOUN':>5s} {'BAN':>4s}  {'VERDICT':>8s}")
    print("  " + "-" * 80)

    blocked, prose_by_slug = [], {}
    for slug, p in pages.items():
        prose = page_prose(p)
        clean = re.sub(r"\[F-[A-Z0-9-]+\]", " ", prose)
        prose_by_slug[slug] = clean

        cited = re.findall(r"\[(F-[A-Z0-9-]+)\]", prose)
        bad_ids = sorted({c for c in cited if c not in by_id})
        bad_n, bad_p = check_prose(clean, facts, spec)
        ban = sorted({m.lower() for m in FORBIDDEN.findall(clean)})

        fails = bool(bad_ids or bad_n or bad_p or ban)
        if fails:
            blocked.append((slug, bad_ids, bad_n, bad_p, ban))
        verdict = "BLOCK" if fails else "pass"
        print(f"  {slug:16s} {len(clean.split()):>6d} {len(cited):>6d} {len(set(cited)):>6d} "
              f"{len(bad_ids):>6d} {len(bad_n):>4d} {len(bad_p):>5d} {len(ban):>4d}  {verdict:>8s}")

    # --- doorway check: are the CITY pages genuinely different from each other? ---
    print()
    print("  DOORWAY CHECK — city-page prose similarity (city name neutralised)")
    city_pages = [s for s in pages if s in cities]
    worst = 0.0
    for a, b in itertools.combinations(sorted(city_pages), 2):
        ta, tb = prose_by_slug[a], prose_by_slug[b]
        for c in spec["cities"]:
            ta = ta.replace(c["name"], "CITY"); tb = tb.replace(c["name"], "CITY")
        j = jac(shingles(ta), shingles(tb))
        worst = max(worst, j)
        flag = "DOORWAY RISK" if j >= 0.60 else ("elevated" if j >= 0.40 else "ok")
        print(f"    {a:16s} ~ {b:16s} {j:6.1%}   {flag}")
    if city_pages:
        print(f"    worst: {worst:.1%}  (block at 60%)")

    print()
    print("=" * 84)
    if blocked:
        print(f"  RESULT: BLOCKED — {len(blocked)} page(s) failed grounding")
        for slug, bi, bn, bp, ban in blocked:
            print(f"    /{slug}:")
            if bi:  print(f"       non-existent fact ids : {bi}")
            if bn:  print(f"       UNGROUNDED NUMBERS    : {bn[:8]}")
            if bp:  print(f"       UNGROUNDED PROPER NOUNS: {bp[:8]}")
            if ban: print(f"       FORBIDDEN CLAIMS      : {ban}")
    else:
        print(f"  RESULT: PASS — {len(pages)} pages, every claim traces to a cited source")
    print("=" * 84)
    sys.exit(1 if blocked else 0)


if __name__ == "__main__":
    main()
