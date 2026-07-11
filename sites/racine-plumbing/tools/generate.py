#!/usr/bin/env python
"""
SiteForge CAGED GENERATOR — builds the "cage" a writer agent must work inside.

GROUNDING.md Layer 0: "the model cannot invent what it was never given."

This does NOT write prose. It assembles the ONLY material the writer is allowed
to see — the relevant, claim-usable facts — plus the hard rules. Prose is written
by an LLM inside that cage; its output is then checked by the oracles
(ledger.py check) and gated by the scorer.

The cage is the product. The prose is the cheap part.

    python tools/generate.py brief <page-slug>   # emit the cage for one page
"""
import json, os, sys, io, glob

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
# NOTE: ledger already rewraps sys.stdout for UTF-8; doing it again closes the file.
from ledger import load_ledger, USABLE_IN_CLAIMS

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def relevant_facts(facts, spec, slug):
    """Which facts may this page use? Everything else is withheld."""
    city_slugs = {c["slug"] for c in spec["cities"]}
    svc_slugs = {s["slug"] for s in spec["services"]}
    niche_subject = spec["niche"]["plural"].split()[0].lower()  # 'plumbing'

    keep = []
    for f in facts:
        # NEVER hand the writer an unverified/default fact. It cannot repeat what it never saw.
        if f["provenance"] not in USABLE_IN_CLAIMS:
            continue
        subj = f["subject"]
        if subj in ("business", "region"):
            keep.append(f)          # region facts are true for every page
        elif subj == niche_subject or subj == "plumbing":
            keep.append(f)
        elif slug in city_slugs and subj == slug:
            keep.append(f)          # a city page sees ONLY its own city's facts
        elif slug in svc_slugs and subj not in city_slugs:
            keep.append(f)          # a service page sees niche + business, no city specifics
    return keep


CAGE_RULES = """
=================== HARD RULES — THE CAGE ===================
You are writing copy for a local-service website. You may use ONLY the FACTS listed
below. Nothing else. These rules are absolute:

1. EVERY factual statement you write MUST come from a fact in the FACT LIST, and you
   MUST tag it with that fact's id, like this:  ...roots cause over half of all sewer
   blockages [F-PLUMB-015].
2. DO NOT invent ANYTHING. No street names, no neighborhoods, no subdivisions, no
   statistics, no prices, no percentages, no years, no company history, no awards.
   If a detail is not in the FACT LIST, it does not exist. An automated oracle checks
   every number and every proper noun against the ledger and BLOCKS the build if it
   finds one that isn't there.
3. NEVER write any of these — they are legally dangerous and NOT in your fact list:
   reviews, testimonials, star ratings, "customers say", licenses/certifications not
   given to you, years in business not given to you, jobs completed, prices, warranty
   terms, guarantees, "#1", "best in", "award-winning", "top-rated", named staff.
4. FAIL CLOSED. If you don't have a fact to support a section, WRITE LESS. Omission is
   always safe. A plausible-sounding sentence with no fact behind it is a liability.
   Do not pad. Do not smooth over gaps.
5. Write for a homeowner with a problem, not for a search engine. Plain language.
   Short sentences. No word-count target (Google explicitly says there is none, and
   padding buries the phone number). Length is an OUTPUT of having something to say.
6. Use the primary keyword naturally in the H1, the first paragraph, and a subhead or
   two. Then stop. There is no density target — that is folklore.
7. The goal is a phone call. Be useful and be honest; that is what makes people call.
   Telling someone when they DON'T need us is the strongest trust signal we have.

RETURN STRICT JSON ONLY (no markdown fences):
{
  "h1": "...",
  "heroSub": "...",
  "title": "<= 60 chars, front-load service + city",
  "description": "140-160 chars, contains the focus keyword",
  "blocks": [
    {"type":"section","heading":"...","items":[{"type":"p","text":"... [F-XXX-000]"}]},
    {"type":"section","heading":"...","items":[{"type":"bullet","text":"... [F-XXX-000]"}]},
    {"type":"faq","heading":"Frequently Asked Questions",
     "items":[{"q":"...","a":"... [F-XXX-000]"}]}
  ]
}
============================================================
"""


def brief(slug):
    facts, spec = load_ledger()
    keep = relevant_facts(facts, spec, slug)

    city = next((c for c in spec["cities"] if c["slug"] == slug), None)
    svc = next((s for s in spec["services"] if s["slug"] == slug), None)
    kind = "CITY page" if city else ("SERVICE page" if svc else "page")
    name = city["name"] if city else (svc["name"] if svc else slug)
    kw = (svc or {}).get("focusKeyword") or (f"plumber {name.lower()} wi" if city else "")

    out = []
    out.append(f"WRITE: the {kind} for {name}.")
    out.append(f"BUSINESS: {spec['business']['name']}  |  PHONE: {spec['business']['phone']['display']}")
    out.append(f"NICHE: {spec['niche']['noun']}  |  SERVICES: {', '.join(s['name'] for s in spec['services'])}")
    out.append(f"FOCUS KEYWORD: {kw}")
    if city:
        out.append(
            f"\nThis page must be about {name} SPECIFICALLY. It must be impossible to swap the town "
            f"name and still have the page be true — that is how we stay out of Google's doorway policy. "
            f"Lean hard on the {name}-specific facts below (sewer/septic, permits, housing age)."
        )
    out.append(CAGE_RULES)
    out.append(f"=================== FACT LIST ({len(keep)} facts — THIS IS ALL YOU HAVE) ===================")
    by_subject = {}
    for f in keep:
        by_subject.setdefault(f["subject"], []).append(f)
    for subj in sorted(by_subject, key=lambda s: (s != (city or {}).get("slug"), s)):
        out.append(f"\n--- {subj.upper()} ---")
        for f in by_subject[subj]:
            out.append(f"  [{f['id']}] {f['value']}")
            out.append(f"           source: {f.get('sourceName','?')}")
    out.append("\n=================== END OF FACTS ===================")
    out.append("If it is not above, it does not exist. Write less rather than invent.")
    return "\n".join(out), keep


if __name__ == "__main__":
    if len(sys.argv) < 3 or sys.argv[1] != "brief":
        print(__doc__); sys.exit(1)
    slug = sys.argv[2]
    text, keep = brief(slug)
    path = os.path.join(ROOT, f"cage-{slug}.txt")
    open(path, "w", encoding="utf-8").write(text)
    print(f"CAGE for /{slug}: {len(keep)} facts allowed, everything else withheld")
    print(f"written to {os.path.basename(path)}\n")
    print(text[:1400])
    print("\n... [truncated]")
