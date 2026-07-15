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
    import factory_policy
except Exception:
    prompt_store = None
    factory_policy = None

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
    niche_full = _slugify(spec["niche"]["plural"])              # 'garage-door' (multi-word trades)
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
        elif ssub in (niche, niche_full) or subj.lower() in (niche, niche_full):
            keep.append(f)                       # the trade itself (single- or multi-word)
        elif want_city and ssub == want_city:
            keep.append(f)                       # this page's OWN city only
        elif slug in svc_slugs and ssub not in {c for c in city_slugs} | {primary}:
            keep.append(f)                       # a service page: niche + business, no city
    return keep


CAGE_STYLE = """
=================== EDITABLE WRITER STYLE ===================
Write for a homeowner with a problem, not for a search engine. Use plain language and
short sentences. There is no word-count target. Use the primary keyword naturally in
the H1, first paragraph, and a useful subhead or two, then stop. Be specific and useful.

RETURN STRICT JSON ONLY (no markdown fences):
{
  "h1": "...",
  "heroSub": "...",
  "title": "<= 60 chars; front-load service + city; no unsupported superlatives, ratings, guarantees, or credentials.",
  "description": "110-160 chars; include the focus keyword naturally; no unsupported claims.",
  "blocks": [
    {"type":"section","heading":"...","items":[{"type":"p","text":"... [F-XXX-000]"}]},
    {"type":"section","heading":"...","items":[{"type":"bullet","text":"... [F-XXX-000]"}]},
    {"type":"faq","heading":"Frequently Asked Questions",
     "items":[{"q":"...","a":"... [F-XXX-000]"}]}
  ]
}
=============================================================
"""

CAGE_INVARIANTS = """
=================== IMMUTABLE FACT + CLAIM RULES ===================
1. Use ONLY the FACT LIST below. Tag every factual statement with its supporting fact id.
2. Invent nothing: no locations, statistics, prices, dates, history, awards, staff,
   reviews, ratings, jobs, warranties, guarantees, availability, or credentials.
3. The owner has declared portfolio-wide licence coverage in factory-policy.json. A
   generic "licensed" statement is permitted only when the policy covers this site's
   niche, states, and localities. An exact licence number, certification, insurance, or
   bond claim requires its own matching fact in the FACT LIST.
4. Fail closed. If a sentence or section is unsupported, omit it. Never pad.
5. City pages must use city-specific facts. A page that stays true after swapping the
   city name is a doorway-page failure and will be blocked.
====================================================================
"""


def _operating_context(spec):
    model = factory_policy.operating_model(spec) if factory_policy else (
        "referral_service" if spec.get("business", {}).get("isReferralService") else "licensed_operator")
    business = spec.get("business", {})
    name = business.get("name", "the business")
    licence_declared = bool(factory_policy and factory_policy.license_declared_for_site(spec))
    if model == "referral_service":
        return f"""=================== OPERATING MODEL: REFERRAL SERVICE ===================
{name} connects visitors with providers and does not perform the listed trade services.
Never say "our technicians", "we install", "we repair", "we arrive", "we're licensed",
or "we're insured". Describe the connection accurately. Do not say a referred provider
is licensed unless a fact explicitly supports it.
=============================================================================="""
    if model == "hybrid":
        return f"""=================== OPERATING MODEL: HYBRID ===================
{name} may perform fact-listed services directly and refer others. State that boundary
clearly. First-person work language is allowed only for fact-listed direct services.
Generic licence status is {"DECLARED FOR THIS COVERAGE" if licence_declared else "NOT DECLARED"}.
Exact credential details still require their own fact.
===================================================================="""
    return f"""=================== OPERATING MODEL: LICENSED OPERATOR ===================
{name} is the service operator. First-person work language is allowed for services in
the FACT LIST. Portfolio licence coverage is {"DECLARED FOR THIS SITE" if licence_declared else "NOT DECLARED FOR THIS SITE"}.
Do not invent an exact licence number, insurance, bond, certification, staff member, job,
or other detail that is absent from the FACT LIST.
============================================================================="""


CAGE_RULES = CAGE_STYLE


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
            f"Lean hard on the {name}-specific facts below (local conditions, rules, infrastructure, and housing)."
        )
    style = _prompt("cage:style", CAGE_STYLE)
    out.append(style)
    out.append(_operating_context(spec))
    out.append(CAGE_INVARIANTS)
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
        with open(jsonfile, encoding="utf-8") as fh:
            pg = json.load(fh)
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
    # First-person performance claims are model-aware.
    _service_claim_re = re.compile(
        r"\bour (?:technicians?|techs?|crews?|teams?|trucks?|plumbers?|electricians?)\b"
        r"|\bwe (?:install|repair|fix|service|replace|arrive|serve)\b"
        r"|\bwe've (?:served|repaired|fixed|installed|serviced)\b"
        r"|\bwe'll (?:fix|install|repair|arrive|be there)\b"
        r"|\bcall us out\b", re.I)
    _credential_claims = {
        "license": re.compile(r"\b(?:we(?:'re| are)|our (?:company|business|team|crew|shop) (?:is|are))\b[^.]{0,30}\blicen[cs]ed\b", re.I),
        "insurance": re.compile(r"\b(?:we(?:'re| are)|our (?:company|business|team|crew|shop) (?:is|are))\b[^.]{0,30}\binsured\b", re.I),
        "bond": re.compile(r"\b(?:we(?:'re| are)|our (?:company|business|team|crew|shop) (?:is|are))\b[^.]{0,30}\bbonded\b", re.I),
        "certification": re.compile(r"\b(?:we(?:'re| are)|our (?:company|business|team|crew|shop) (?:is|are))\b[^.]{0,30}\bcertified\b", re.I),
    }
    model = factory_policy.operating_model(spec) if factory_policy else (
        "referral_service" if spec.get("business", {}).get("isReferralService") else "licensed_operator")
    banned = []
    if model == "referral_service":
        banned.extend(m.group(0) for m in _service_claim_re.finditer(text))
    for kind, pattern in _credential_claims.items():
        hits = [m.group(0) for m in pattern.finditer(text)]
        if not hits:
            continue
        if kind == "license":
            supported = bool(factory_policy and (
                factory_policy.license_declared_for_site(spec)
                or factory_policy.verified_credentials(spec, "license")))
        else:
            supported = bool(factory_policy and factory_policy.verified_credentials(spec, kind))
        if model == "referral_service" or not supported:
            banned.extend(hits)
    if bad_n or bad_p or banned:
        return False, (f"REJECTED — ungrounded numbers: {bad_n or 'none'}; "
                       f"ungrounded proper nouns: {bad_p or 'none'}; "
                       f"operating-model claims: {sorted(set(banned)) or 'none'}")

    dst = os.path.join(ROOT, "content", "pages", slug + ".json")
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    with open(dst, "w", encoding="utf-8") as fh:
        json.dump(pg, fh, indent=2, ensure_ascii=False)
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
