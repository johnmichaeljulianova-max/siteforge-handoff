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
import re
import json, os, sys, io, glob

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
# NOTE: ledger already rewraps sys.stdout for UTF-8; doing it again closes the file.
from ledger import load_ledger, USABLE_IN_CLAIMS

# Editable prompt overrides (Pipeline UI). Repo root = engine/tools -> up 3. Fail-safe: if the
# store can't be imported, prompts fall back to their in-code defaults.
try:
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
    import prompt_store
except Exception:
    prompt_store = None

def _prompt(key, default):
    return prompt_store.get(key, default) if prompt_store else default

# ROOT = the SITE this tool operates on. Shared from engine/tools, so it is told which
# site via SITEFORGE_SITE; falls back to two-levels-up for the legacy copied-in layout.
ROOT = os.environ.get("SITEFORGE_SITE") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _slugify(s):
    """Census names a place 'Las Vegas city, NV' / 'Paradise CDP, NV'. Our page slugs are
    'las-vegas' / 'paradise'. Without this they NEVER match, and every city page silently
    gets ZERO local facts -- which is the one thing that makes the pages non-duplicate."""
    s = re.sub(r",.*$", "", s or "")                      # drop ", NV"
    s = re.sub(r"\s+(city|village|town|CDP)$", "", s, flags=re.I)
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def relevant_facts(facts, spec, slug):
    """
    Which facts may this page use? Everything else is WITHHELD -- the model cannot
    invent what it was never given (GROUNDING.md Layer 0).

    THE PRIMARY CITY IS THE HOMEPAGE. There is no /las-vegas page, because it would
    compete with the homepage for the same keyword. So `index` must be treated as the
    primary city's page, or the single most relevant fact on a Las Vegas HVAC site --
    78 days a year over 100F -- gets withheld from the page that needs it most.
    """
    city_slugs = {c["slug"] for c in spec["cities"]}
    svc_slugs = {s["slug"] for s in spec["services"]}
    niche = spec["niche"]["plural"].split()[0].lower()          # 'hvac'
    primary = _slugify(spec["business"]["address"]["city"])     # 'las-vegas'

    # The homepage IS the primary city page.
    want_city = primary if slug == "index" else (slug if slug in city_slugs else None)

    keep = []
    for f in facts:
        # NEVER hand the writer an unverified fact. It cannot repeat what it never saw.
        if f["provenance"] not in USABLE_IN_CLAIMS:
            continue
        subj = f["subject"]
        ssub = _slugify(subj)
        if subj in ("business", "region"):
            keep.append(f)                       # true on every page
        elif ssub == niche or subj.lower() == niche:
            keep.append(f)                       # the trade itself
        elif want_city and ssub == want_city:
            keep.append(f)                       # this page's OWN city only
        elif slug in svc_slugs and ssub not in {c for c in city_slugs} | {primary}:
            keep.append(f)                       # a service page: niche + business, no city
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

3b. WE ARE NOT THE CONTRACTOR. THIS IS THE RULE THAT MATTERS MOST HERE.
   This site is a REFERRAL SERVICE. We hold no licence, own no trucks, employ no
   technicians, and have never repaired an air conditioner. The visitor calls, the call
   routes to a LICENSED CONTRACTOR who bought the lead, and THEY do the work.
   So you may NEVER write:
     "our technicians"     "we'll fix"        "we install"      "we've served"
     "our trucks"          "we're licensed"   "we're insured"   "call us out"
     "we repaired"         "our team"         "our crew"        "we arrive"
   Every "we" on this page refers to a website that CONNECTS people, not one that
   does HVAC work. Write "the contractor", "a licensed contractor", "they".
   Service Direct's own ToS forbids "implying we ARE the contractor if we aren't",
   and the FTC prices a fabricated credential at up to $53,088 per violation, with the
   liability reaching the SITE BUILDER. This is contractual and statutory, not a style note.

3c. THE TRUST PLAY IS THE OPPOSITE OF A BADGE.
   Every competitor stamps "Licensed & Insured" on the header. We cannot — and that is an
   ADVANTAGE, so use it. Instead of CLAIMING credentials, TEACH THE HOMEOWNER TO DEMAND
   THEM: Nevada law, the licence class, how to check it. Being genuinely useful about
   Las Vegas air conditioning is more persuasive than a badge anyone can fake, and it is
   the only trust we are entitled to.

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
  "title": "<= 60 chars, front-load service + city. NO superlatives/claims (#1, best, top-rated, award-winning, guaranteed, 5-star, licensed & insured) -- the scorer BLOCKS them.",
  "description": "110-160 chars (aim ~150). MUST contain the focus keyword phrase verbatim. NO superlatives/claims (same banned list as the title).",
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
    # Was hardcoded to "plumber {city} wi" -- a leftover from the racine fixture. On an
    # HVAC site in Nevada that would have handed the writer a Wisconsin plumbing keyword.
    st = spec["business"]["address"]["state"].lower()
    noun = spec["niche"]["noun"].lower()
    kw = ((svc or {}).get("keyword")
          or (f"{noun} {name.lower()}" if city
              else f"{noun} {spec['business']['address']['city'].lower()}"))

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
    out.append(_prompt("cage:rules", CAGE_RULES))
    out.append(f"=================== FACT LIST ({len(keep)} facts — THIS IS ALL YOU HAVE) ===================")
    by_subject = {}
    for f in keep:
        by_subject.setdefault(f["subject"], []).append(f)
    for subj in sorted(by_subject, key=lambda s: (s != (city or {}).get("slug"), s)):
        out.append(f"\n--- {subj.upper()} ---")
        for f in by_subject[subj]:
            # THE NOTE IS THE FACT. A bare "[F-HVAC-01] 1000" tells a writer nothing --
            # it does not say that 1,000 is the DOLLAR THRESHOLD above which Nevada
            # requires a contractor's licence. Handing over a naked number and expecting
            # correct prose is an invitation to guess, which is the one thing the cage
            # exists to prevent. Ship the meaning with the value.
            out.append(f"  [{f['id']}] {f['value']}")
            if f.get("note"):
                out.append(f"           MEANS: {f['note']}")
            if f.get("quote"):
                out.append(f"           VERBATIM: \"{f['quote']}\"")
            out.append(f"           source: {f.get('sourceName','?')}")
    out.append("\n=================== END OF FACTS ===================")
    out.append("If it is not above, it does not exist. Write less rather than invent.")
    return "\n".join(out), keep


def page_slugs(spec):
    """Every page a site needs — the writer works through this list. The primary city is
    the homepage (index), so it is NOT also a city page (that would cannibalize the head
    keyword). about + contact are hand-shaped trust pages, still generated in the cage."""
    slugs = ["index"]
    slugs += [c["slug"] for c in spec["cities"]]
    slugs += [s["slug"] for s in spec["services"]]
    slugs += ["about", "contact"]
    return slugs


def accept(slug, jsonfile):
    """Oracle-gate a writer subagent's output, then install it. This is the checker that
    makes caged generation safe: the writer proposes, the ledger disposes. Every number and
    proper noun must trace to a fact, and it may never claim to be the contractor."""
    facts, spec = load_ledger()
    try:
        pg = json.load(open(jsonfile, encoding="utf-8"))
    except Exception as e:
        return False, f"not valid JSON: {e}"
    for k in ("h1", "heroSub", "title", "description", "blocks"):
        if k not in pg:
            return False, f"missing required key: {k}"
    pg.setdefault("slug", slug)

    from ledger import check_prose
    parts = [pg["h1"], pg["heroSub"], pg["title"], pg["description"]]
    for b in pg["blocks"]:
        parts.append(b.get("heading", ""))
        for it in b.get("items", []):
            parts.append(it.get("text") or (it.get("q", "") + "\n" + it.get("a", "")))
    text = "\n".join(x for x in parts if x)

    bad_n, bad_p = check_prose(text, facts, spec)
    # finditer + group(0) so we report the ACTUAL matched phrase. (findall on a pattern with
    # one capture group returned '' for every no-group branch -- a misleading false hit.) And
    # the old "we(?:'| a)?re" matched the bare word "were"; require an apostrophe or " are".
    # The rule is "WE are not the contractor" -- so every branch is anchored to a FIRST-PERSON
    # subject (we/our/us). A blanket ban on "licensed and insured" also blocked legitimate
    # copy: describing the LAW ("Nevada requires contractors to be licensed and insured") and
    # DEBUNKING a competitor's badge ('every rival stamps "Licensed & Insured" -- anyone can
    # type that'). Those aren't the site claiming the credential; they're the opposite. The
    # violation is the site asserting it holds the licence or does the work, in first person.
    _banned_re = re.compile(
        r"\bour (?:technicians?|techs?|crews?|teams?|trucks?|plumbers?|electricians?)\b"
        r"|\bwe(?:'re| are)\b[^.]{0,20}\b(?:licensed|insured|bonded|certified)\b"
        r"|\bour (?:company|business|team|crew|shop)\b[^.]{0,20}\b(?:is|are)\b[^.]{0,15}\b(?:licensed|insured|bonded)\b"
        r"|\bwe (?:install|repair|fix|service|replace|arrive|serve)\b"
        r"|\bwe've (?:served|repaired|fixed|installed|serviced)\b"
        r"|\bwe'll (?:fix|install|repair|arrive|be there)\b"
        r"|\bcall us out\b", re.I)
    banned = [m.group(0) for m in _banned_re.finditer(text)]
    if bad_n or bad_p or banned:
        return False, (f"REJECTED — ungrounded numbers: {bad_n or 'none'}; "
                       f"ungrounded proper nouns: {bad_p or 'none'}; "
                       f"contractor-claims: {sorted(set(banned)) or 'none'}")

    dst = os.path.join(ROOT, "content", "pages", slug + ".json")
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    json.dump(pg, open(dst, "w", encoding="utf-8"), indent=2, ensure_ascii=False)
    return True, f"installed content/pages/{slug}.json ({len(text.split())} words, grounded)"


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "pages":
        _, spec = load_ledger()
        print("\n".join(page_slugs(spec)))
    elif cmd == "brief" and len(sys.argv) >= 3:
        slug = sys.argv[2]
        text, keep = brief(slug)
        path = os.path.join(ROOT, f"cage-{slug}.txt")
        open(path, "w", encoding="utf-8").write(text)
        print(f"CAGE for /{slug}: {len(keep)} facts allowed. -> {os.path.basename(path)}")
    elif cmd == "accept" and len(sys.argv) >= 4:
        ok, msg = accept(sys.argv[2], sys.argv[3])
        print(("  OK  " if ok else "  X   ") + msg)
        sys.exit(0 if ok else 1)
    else:
        print("usage: generate.py [pages | brief <slug> | accept <slug> <json>]")
        sys.exit(1)
