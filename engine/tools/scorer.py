#!/usr/bin/env python
"""
SiteForge SCORER — the Oracle.

Runs against the BUILT dist/ HTML (what actually ships, not what we hope ships).

Four gates (see SCORER.md):
  1. COMPLIANCE  legal/contractual  -> HARD BLOCK
  2. INTEGRITY   anti-doorway/spam  -> HARD BLOCK   <- guards the existential risk
  3. SEO         crawl + relevance  -> block/warn   (evidence-backed checks ONLY)
  4. CONVERSION  does the phone ring-> block/warn

Plus a GROUNDING pass (see GROUNDING.md): extracts every number and every
credential/superlative claim so each one can be traced to a fact. With no fact
ledger yet (site #1 is client-authored prose), this runs in AUDIT mode and emits
the claims list a human must sign off on.

FOLKLORE IS DELIBERATELY ABSENT. No word-count floor, no keyword-density target,
no outbound-link quota, no CTR title tricks -- all were disproven. Gating on them
would actively degrade the page. See CONTENT_RULES.md §5.

Exit code 1 if any BLOCK. This gates the build.
"""
import json, os, re, sys, html, itertools, glob, io
from collections import defaultdict

if __name__ == "__main__":          # a LIBRARY must never rewrap stdout
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

# ROOT = the SITE this tool operates on. Shared from engine/tools, so it is told which
# site via SITEFORGE_SITE; falls back to two-levels-up for the legacy copied-in layout.
ROOT = os.environ.get("SITEFORGE_SITE") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIST = os.path.join(ROOT, "dist")
SPEC = json.load(open(os.path.join(ROOT, "site-spec.json"), encoding="utf-8"))
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, REPO_ROOT)
import factory_policy
OPERATING_MODEL = factory_policy.operating_model(SPEC)
MONETIZATION_MODEL = factory_policy.monetization_model(SPEC)
LICENSE_DECLARED = factory_policy.license_declared_for_site(SPEC)

# ---------- thresholds ----------
DUP_BLOCK = 0.60      # >=60% similar prose = doorway pages
DUP_WARN  = 0.40
TITLE_MAX = 60        # mobile truncation budget (convention, not Google-stated)
FORM_MAX_FIELDS = 4

BLOCK, WARN, INFO = "BLOCK", "WARN", "INFO"
findings = []
def add(gate, sev, page, check, msg):
    findings.append(dict(gate=gate, severity=sev, page=page, check=check, message=msg))

# ---------- helpers ----------
TAG = re.compile(r"<[^>]+>")
def strip_tags(s):
    s = re.sub(r"<(script|style)\b.*?</\1>", " ", s, flags=re.S | re.I)
    return html.unescape(re.sub(r"\s+", " ", TAG.sub(" ", s))).strip()

def main_html(h):
    # NOTE: Astro adds scoped attrs (data-astro-cid-*), so <main> is not bare.
    m = re.search(r"<main\b[^>]*>(.*?)</main>", h, re.S)
    return m.group(1) if m else h

def attr(tag_html, name):
    m = re.search(name + r'="([^"]*)"', tag_html)
    return m.group(1) if m else None

def shingles(text, n=5):
    w = re.findall(r"[a-z]+", text.lower())
    return set(tuple(w[i:i + n]) for i in range(len(w) - n + 1))

def jaccard(a, b):
    return len(a & b) / len(a | b) if (a | b) else 0.0

# ---------- load built pages ----------
pages = {}   # slug -> dict
for path in glob.glob(os.path.join(DIST, "**", "index.html"), recursive=True):
    rel = os.path.relpath(os.path.dirname(path), DIST).replace("\\", "/")
    slug = "index" if rel == "." else rel
    pages[slug] = {"path": path, "html": open(path, encoding="utf-8").read()}

if not pages:
    print("No built pages found. Run `npx astro build` first.")
    sys.exit(2)

# page meta from the content pipeline (focus keywords etc.)
meta = {}
for f in glob.glob(os.path.join(ROOT, "content", "pages", "*.json")):
    d = json.load(open(f, encoding="utf-8"))
    meta[d["slug"]] = d

CITY_SLUGS = {c["slug"] for c in SPEC["cities"]}
CITY_NAMES = [c["name"] for c in SPEC["cities"]]
SERVICE_SLUGS = {s["slug"] for s in SPEC["services"]}
ALL_TOWNS = SPEC["serviceArea"]
TRACKING = SPEC["business"]["phone"].get("trackingNumber")
DISPLAY_PHONE = SPEC["business"]["phone"]["display"]
HAS_REAL_REVIEWS = bool(SPEC.get("proof", {}).get("reviews"))

# ============================================================ 1. COMPLIANCE
# UNAMBIGUOUS rank/award claims -> hard block. These cannot be true without a
# verifiable source, and they are exactly what the FTC polices.
FORBIDDEN_CLAIM = re.compile(
    r"(#\s*1\b|\bnumber one\b|\btop[- ]rated\b|\baward[- ]winning\b|\bvoted best\b|"
    r"\bhighest[- ]rated\b|\bfive[- ]star\b|\b5[- ]star\b|\bbest (?:window|windows|"
    r"contractor|installer|company|choice) (?:in|of)\b)", re.I)
# AMBIGUOUS superlatives -> flag for the human, do NOT hard-block.
# ("windows perform best in our region" is fine; a naive regex blocking it teaches
#  people to ignore the oracle, which is worse than the claim.)
SOFT_SUPERLATIVE = re.compile(r"[^.]*\b(?:best|finest|premier|leading|exclusively)\b[^.]*\.", re.I)
REVIEW_WORDS = re.compile(r"\b(testimonial|what our customers say|customer reviews?|star rating)\b", re.I)
SD_TRADEMARK = re.compile(r"\bservice\s*direct\b", re.I)
BANNED_SOURCE = re.compile(r"\b(facebook marketplace|craigslist)\b", re.I)

if MONETIZATION_MODEL == "lead_sale" and not TRACKING:
    add("COMPLIANCE", BLOCK, "(site)", "tracking-number",
        "Lead-sale monetization requires a tracking number for attribution and routing.")
elif MONETIZATION_MODEL == "hybrid" and not TRACKING:
    add("COMPLIANCE", WARN, "(site)", "tracking-number",
        "Hybrid site has direct routing but no referral tracking number.")

for slug, p in pages.items():
    txt = strip_tags(main_html(p["html"]))
    h = p["html"]

    for m in set(FORBIDDEN_CLAIM.findall(txt)):
        add("COMPLIANCE", BLOCK, slug, "rank-award-claim",
            f'Unverifiable rank/award claim: "{m.strip()}". Must trace to a client-provided fact or be removed (FTC).')
    for s in set(SOFT_SUPERLATIVE.findall(txt)):
        add("COMPLIANCE", WARN, slug, "superlative-review",
            f'Superlative needs a human check: "{s.strip()[:90]}"')
    if REVIEW_WORDS.search(txt) and not HAS_REAL_REVIEWS:
        add("COMPLIANCE", BLOCK, slug, "reviews-without-source",
            "Page references reviews/testimonials but no real reviews exist in the spec (FTC 16 CFR 465).")
    if re.search(r'"@type"\s*:\s*"(AggregateRating|Review)"', h) and not HAS_REAL_REVIEWS:
        add("COMPLIANCE", BLOCK, slug, "fabricated-rating-schema",
            "JSON-LD emits AggregateRating/Review with no real reviews. Fabricated schema = fabricated claim.")
    if SD_TRADEMARK.search(txt):
        add("COMPLIANCE", BLOCK, slug, "sd-trademark", "Service Direct branding must not appear on the site (SD ToS).")
    if BANNED_SOURCE.search(h):
        add("COMPLIANCE", BLOCK, slug, "banned-source",
            "Facebook Marketplace / Craigslist reference. Prohibited SD traffic source + copyright risk.")

    # phone consistency: every tel: on the page must be the one configured number
    for tel in set(re.findall(r'href="tel:([^"]+)"', h)):
        digits = re.sub(r"\D", "", tel)
        configured = TRACKING if MONETIZATION_MODEL == "lead_sale" else (
            SPEC["business"]["phone"].get("tel") or SPEC["business"]["phone"].get("href", ""))
        want = re.sub(r"\D", "", configured)
        if digits != want:
            add("COMPLIANCE", BLOCK, slug, "phone-mismatch",
                f"tel: link {tel} does not match the configured number. Calls would be misattributed.")

    # TCPA consent required wherever a lead form exists
    if "<form" in h:
        if not re.search(r"consent", h, re.I) or not re.search(r"autodialed|prerecorded|message and data rates", h, re.I):
            add("COMPLIANCE", BLOCK, slug, "tcpa-consent",
                "Lead form present without a TCPA consent disclosure.")

# ============================================================ 2. INTEGRITY (anti-doorway)
# 2.1 near-duplicate detection -- THE existential check
prose, sh = {}, {}
for slug, p in pages.items():
    t = strip_tags(main_html(p["html"])).lower()
    # neutralize the city name so we measure the TEMPLATE, not the swap
    for cn in CITY_NAMES + ["waukesha"]:
        t = t.replace(cn.lower(), "CITY")
    prose[slug] = t
    sh[slug] = shingles(t)

dupe_matrix = []
for a, b in itertools.combinations(sorted(pages), 2):
    j = jaccard(sh[a], sh[b])
    dupe_matrix.append((j, a, b))
    if j >= DUP_BLOCK:
        add("INTEGRITY", BLOCK, f"{a} ~ {b}", "near-duplicate",
            f"Pages are {j:.0%} identical prose (city name neutralized). This IS a doorway page by Google's definition.")
    elif j >= DUP_WARN:
        add("INTEGRITY", WARN, f"{a} ~ {b}", "near-duplicate",
            f"Pages share {j:.0%} prose. Elevated doorway risk -- add page-specific local substance.")
dupe_matrix.sort(reverse=True)

# 2.2 city dump (Google bans "blocks of text listing cities/regions")
for slug, p in pages.items():
    body = main_html(p["html"])
    unlinked = re.sub(r"<a\b[^>]*>.*?</a>", " ", body, flags=re.S)
    for sent in re.split(r"[.!?]", strip_tags(unlinked)):
        n = sum(1 for t in ALL_TOWNS if re.search(r"\b" + re.escape(t) + r"\b", sent))
        if n >= 4:
            add("INTEGRITY", BLOCK, slug, "city-dump",
                f'Unlinked block listing {n} towns: "{sent.strip()[:70]}..." -- Google names this as keyword stuffing.')
            break

# 2.3 city pages must carry page-specific local substance — THE ANTI-DOORWAY GATE.
#
# Local-SEO research (2026) named this the existential lever: Google's doorway + scaled-
# content policies punish "many pages ... with little unique value" and pages that just
# funnel a town-swap. The only real defense is NON-OVERLAPPING TRUTH — each city page must
# stand on facts that are specific to THAT city. So we count, precisely, the distinct
# city-specific facts a page actually CITES (from the ledger tags), not a proper-noun
# proxy. A city page that leans only on shared niche facts is a template with the town
# swapped in — a doorway — and it must not build. Fail closed: no local substance, no page,
# and we don't take that market. (GROUNDING.md Layer 5, formalized as a build gate.)
# 2.3 moved below (it needs _src, the tagged content, which is built later).

# 2.4 keyword cannibalization
by_h1, by_kw = defaultdict(list), defaultdict(list)
for slug, p in pages.items():
    m = re.search(r"<h1[^>]*>(.*?)</h1>", p["html"], re.S)
    if m: by_h1[strip_tags(m.group(1)).lower()].append(slug)
    kw = (meta.get(slug) or {}).get("focusKeyword")
    if kw: by_kw[kw.lower().strip()].append(slug)
for h1, slugs in by_h1.items():
    if len(slugs) > 1:
        add("INTEGRITY", BLOCK, ", ".join(slugs), "duplicate-h1",
            f'Pages share the H1 "{h1}" -- two pages targeting one intent manufactures the doorway pattern.')
for kw, slugs in by_kw.items():
    if len(slugs) > 1:
        add("INTEGRITY", WARN, ", ".join(slugs), "keyword-cannibalization",
            f'Pages share focus keyword "{kw}". Cluster same-intent keywords onto ONE page.')

# ============================================================ 2.5 CROSS-PAGE CONSISTENCY
# THE hallucination detector. A fact stated with DIFFERENT VALUES on different pages
# is, by definition, fabricated -- at most one of them can be true. This is the exact
# signature of "vary the number per city so the pages look unique", which is both
# invented data (FTC) and doorway-flavoured (Google).
# It caught the $300-500 / $200-350 / $200-400 energy-savings fabrication in the
# client-authored content on the first run.
STOP = set("a an the of to in for and or with that this is are be by on as at from your our we "
           "you it its their can will may not have has had do does more most than when if into "
           "over up you're don't".split())
VALUE = re.compile(r"\$\s?\d[\d,]*(?:\s*[-–]\s*\$?\d[\d,]*)?|\b\d{1,3}(?:\s*[-–]\s*\d{1,3})?\s?%|\b\d\.\d{2}\b")
SAME_CLAIM = 0.45      # content-word Jaccard at which two sentences assert the same fact

def _norm_val(v):
    return v.replace(" ", "").replace("–", "-")

numeric_claims = []
for slug, p in pages.items():
    txt = strip_tags(main_html(p["html"]))
    for sent in re.split(r"(?<=[.!?])\s+", txt):
        vals = VALUE.findall(sent)
        if not vals or len(sent) > 240:
            continue
        masked = VALUE.sub(" ", sent.lower())
        # Keep the town name IN the key: a claim about Caledonia is not a claim about
        # Sturtevant. Neutralising it turned two true facts into a phantom contradiction.
        words = {w for w in re.findall(r"[a-z]+", masked) if w not in STOP and len(w) > 3}
        if len(words) < 4:
            continue
        numeric_claims.append((slug, sent.strip(), words, tuple(sorted(_norm_val(v) for v in vals))))

# ---------------------------------------------------------------------------
# GROUNDED mode vs HEURISTIC mode.
#
# The discriminator a word-bag CANNOT see:
#   "79% of Caledonia's homes are detached" vs "71% of Sturtevant's"  -> BOTH TRUE
#        (the statistic IS about the town: two different Census facts)
#   "windows save $300-500/yr in Brookfield" vs "$200-400 in Muskego" -> FABRICATED
#        (the statistic is about WINDOWS; the town is decoration)
# Naming a different town does not separate them. Citing a different FACT does.
#
# So: if the content carries fact ids, read the TAGGED SOURCE and group claims by the
# fact they cite. If it does not (ungrounded legacy content), fall back to the
# town-neutralised word-bag heuristic -- which correctly caught the windows site's
# invented numbers. The ledger is what makes the checker precise.
# ---------------------------------------------------------------------------
def _page_sentences(d):
    out = [d.get("h1", ""), d.get("heroSub", "")]
    for b in d.get("blocks", []):
        for it in b.get("items", []):
            for k in ("text", "q", "a"):
                if it.get(k):
                    out.append(it[k])
    return [x for x in out if x]

_src = {}
for _fp in glob.glob(os.path.join(ROOT, "content", "pages", "*.json")):
    _d = json.load(open(_fp, encoding="utf-8"))
    _src[_d["slug"]] = _page_sentences(_d)
GROUNDED = any(re.search(r"\[F-[A-Z0-9-]+\]", t) for ts in _src.values() for t in ts)

# ============================================================ 2.3 + GROUNDING (fact-tag integrity)
# These need _src (the tagged content), so they run here. Two gates keyed off the ledger:
#
#   PHANTOM CITATION — every [F-...] tag on every page must resolve to a real fact. A tag
#     that points at nothing is a broken audit trail: the number might be right, but the
#     claim is no longer traceable, which is the whole contract of the ledger. (This gate
#     was written the moment building the anti-doorway gate below EXPOSED it — three city
#     pages cited F-NORTH-LAS-V-* while the ledger held F-NORTH-LAS-VE-*, a truncation
#     mismatch between the content author and the harvester. Silent, and it would have
#     shipped on every city with a long name.)
#
#   NO LOCAL SUBSTANCE (anti-doorway) — each city page must cite >= CITY_MIN_FACTS facts
#     that are TRULY about that city (subject matches), not shared niche facts. A page that
#     leans only on the trade facts with the town swapped in is a doorway. Local-SEO
#     research (2026) named this the existential lever; GROUNDING.md Layer 5 as a gate.
CITY_MIN_FACTS = 3


def _subj_slug(s):
    s = re.sub(r",.*$", "", s or "")
    s = re.sub(r"\s+(city|village|town|cdp)$", "", s, flags=re.I)
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


try:
    from ledger import load_ledger
    _facts, _ = load_ledger()
    _fact_ids = {f["id"] for f in _facts}
    _city_fact_ids = defaultdict(set)
    for _f in _facts:
        _city_fact_ids[_subj_slug(_f.get("subject", ""))].add(_f["id"])

    # PHANTOM CITATION — any cited tag with no matching fact, on ANY page.
    for slug, sents in _src.items():
        phantom = sorted({m for m in re.findall(r"\[(F-[A-Z0-9-]+)\]", " ".join(sents))
                          if m not in _fact_ids})
        if phantom:
            add("GROUNDING", BLOCK, slug, "phantom-citation",
                f"Cites fact id(s) that do NOT exist in the ledger: {', '.join(phantom[:6])}"
                f"{' ...' if len(phantom) > 6 else ''}. A citation must resolve to a real fact.")

    # NO LOCAL SUBSTANCE — the anti-doorway gate.
    for slug in CITY_SLUGS & set(pages):
        cname = next(c["name"] for c in SPEC["cities"] if c["slug"] == slug)
        own = _city_fact_ids.get(_subj_slug(cname), set())
        cited_local = set(re.findall(r"\[(F-[A-Z0-9-]+)\]", " ".join(_src.get(slug, [])))) & own
        if len(cited_local) < CITY_MIN_FACTS:
            add("INTEGRITY", BLOCK, slug, "no-local-substance",
                f"City page cites only {len(cited_local)} fact(s) specific to {cname} "
                f"(need >={CITY_MIN_FACTS}). A page built on shared niche facts with the town "
                f"swapped in is a doorway page — it must stand on facts true of {cname}.")
except ImportError:
    pass          # ledger not importable (legacy layout) -> skip the precise gates

contradictions = []

if GROUNDED:
    # --- precise: two claims contradict only if they cite the SAME fact with DIFFERENT values
    # ATTRIBUTE EACH VALUE TO THE NEAREST FOLLOWING TAG, NOT TO EVERY TAG IN THE SENTENCE.
    #
    # The convention is that a tag TRAILS the claim it supports:
    #     "...work over $1,000 [F-HVAC-01]... penalties up to $10,000 [F-HVAC-03]."
    #
    # The old code harvested EVERY value in the sentence and pinned them to EVERY fact in
    # it. So F-HVAC-01 got ($1,000, $10,000) in that sentence and ($1,000) in a sentence
    # where it stood alone -- the sets differ, and the scorer called correctly-cited prose
    # "fabricated". It blocked 13 pages on a false positive.
    #
    # It is the worse kind of false positive too: the only way to satisfy it is to never
    # cite two facts in one sentence, which forces stilted one-fact-per-sentence writing.
    # A checker that punishes good prose gets routed around, and then it protects nothing.
    TAG = re.compile(r"\[(F-[A-Z0-9-]+)\]")
    by_fact = defaultdict(list)          # fact-id -> [(slug, sentence, values)]
    for slug, sents in _src.items():
        for sent in sents:
            cursor, seg = 0, []
            for m in TAG.finditer(sent):
                seg.append((m.group(1), sent[cursor:m.start()]))   # text since the last tag
                cursor = m.end()
            for fid, chunk in seg:
                vals = VALUE.findall(chunk)
                if not vals:
                    continue
                by_fact[fid].append((slug, sent, tuple(sorted(_norm_val(v) for v in vals))))
    for fid, claims in by_fact.items():
        vals = {c[2] for c in claims}
        pgs = {c[0] for c in claims}
        if len(vals) > 1 and len(pgs) > 1:
            contradictions.append(claims)
            detail = "; ".join(f"{c[0]}={'/'.join(c[2])}" for c in claims)
            add("GROUNDING", BLOCK, ", ".join(sorted(pgs)), "contradiction",
                f"Fact {fid} is cited with DIFFERENT values on different pages -> fabricated. [{detail}]")
else:
    # --- heuristic: ungrounded content. Neutralise the town, cluster by similarity.
    STOP = set("a an the of to in for and or with that this is are be by on as at from your our we "
               "you it its their can will may not have has had do does more most than when if into "
               "over up".split())
    claims = []
    for slug, p in pages.items():
        txt = strip_tags(main_html(p["html"]))
        for sent in re.split(r"(?<=[.!?])\s+", txt):
            vals = VALUE.findall(sent)
            if not vals or len(sent) > 240:
                continue
            masked = VALUE.sub(" ", sent.lower())
            for c in CITY_NAMES + ALL_TOWNS + ["wisconsin"]:
                masked = masked.replace(c.lower(), " ")
            words = {w for w in re.findall(r"[a-z]+", masked) if w not in STOP and len(w) > 3}
            if len(words) < 4:
                continue
            claims.append((slug, sent.strip(), words, tuple(sorted(_norm_val(v) for v in vals))))
    used = set()
    for i, c in enumerate(claims):
        if i in used:
            continue
        grp = [c]; used.add(i)
        for j in range(i + 1, len(claims)):
            if j in used:
                continue
            if jaccard(c[2], claims[j][2]) >= SAME_CLAIM:
                grp.append(claims[j]); used.add(j)
        vals = {g[3] for g in grp}; pgs = {g[0] for g in grp}
        if len(grp) > 1 and len(vals) > 1 and len(pgs) > 1:
            contradictions.append(grp)
            detail = "; ".join(f"{g[0]}={'/'.join(g[3])}" for g in grp)
            add("GROUNDING", BLOCK, ", ".join(sorted(pgs)), "contradiction",
                f"Same claim, different values across pages -> fabricated. [{detail}] "
                f'e.g. "{grp[0][1][:70]}..."')

# ============================================================ 3. SEO (evidence-backed only)
# META HONESTY GUARD. The <title> and meta description are the highest-stakes, most-visible
# copy on the page. Unsupported superlatives/guarantees always block; credential language
# is evaluated against the declared portfolio coverage and exact credential registry.
_META_HYPE = re.compile(
    r"#\s*1\b|\bnumber one\b|\btop[- ]?rated\b|\baward[- ]?winning\b|\bvoted\b"
    r"|\b5[- ]?star\b|[\u2605\u2b50]|\bbest\b|\bbest[- ]in[- ]class\b|\bunbeatable\b"
    r"|\bcheapest\b|\blowest[- ]price\b|\bguarantee(?:d|s)?\b|\b100%\b", re.I)
_META_CREDENTIAL = re.compile(r"\b(licensed|insured|bonded|certified)\b", re.I)

def _credential_supported(word, text=""):
    word = word.lower()
    if word == "licensed":
        if OPERATING_MODEL == "referral_service":
            return bool(re.search(r"\b(?:connect\w*.*licensed|licensed\s+(?:local\s+)?(?:contractor|provider))\b", text, re.I))
        return LICENSE_DECLARED or bool(factory_policy.verified_credentials(SPEC, "license"))
    kind = {"insured": "insurance", "bonded": "bond", "certified": "certification"}[word]
    return bool(factory_policy.verified_credentials(SPEC, kind))

DESC_MIN, DESC_MAX = 110, 160

_STOP_TOK = {"the", "and", "for", "you", "your", "get", "our", "with", "near", "llc", "inc"}
def _terms(s):
    """Significant lowercase word tokens (>=3 chars, minus stopwords). Google bolds query
    TERMS, not exact phrases, so relevance is measured by term presence, not substring."""
    return {t for t in re.findall(r"[a-z]+", (s or "").lower()) if len(t) >= 3 and t not in _STOP_TOK}

inbound = defaultdict(set)
for slug, p in pages.items():
    for href in re.findall(r'href="(/[^"#?]*)"', p["html"]):
        tgt = href.strip("/") or "index"
        if tgt in pages and tgt != slug:
            inbound[tgt].add(slug)

for slug, p in pages.items():
    h = p["html"]
    body = main_html(h)
    m = meta.get(slug, {})

    h1s = re.findall(r"<h1[^>]*>(.*?)</h1>", h, re.S)
    if len(h1s) != 1:
        add("SEO", BLOCK, slug, "h1-count", f"{len(h1s)} <h1> tags (must be exactly 1).")

    tm = re.search(r"<title>(.*?)</title>", h, re.S)
    title = strip_tags(tm.group(1)) if tm else ""
    if not title:
        add("SEO", BLOCK, slug, "title-missing", "No <title>.")
    else:
        if title.strip().lower() in ("home", "index"):
            add("SEO", BLOCK, slug, "title-boilerplate", 'Boilerplate title -- a documented Google rewrite trigger.')
        if len(title) > TITLE_MAX:
            add("SEO", WARN, slug, "title-length",
                f"Title {len(title)} chars -- will truncate on mobile, cutting the load-bearing words.")
        # H1 vs <title>: flag genuine divergence by shared significant TOKENS, not a 20-char
        # prefix (which "Drain Cleaning in Las Vegas" vs "Drain Cleaning Las Vegas" fails on
        # the word "in" alone). Same page -> they share the service/city tokens.
        if h1s:
            h1t, tt = _terms(strip_tags(h1s[0])), _terms(title)
            if h1t and tt and len(h1t & tt) < 2:
                add("SEO", WARN, slug, "h1-title-mismatch", "H1 and <title> share almost no terms (Google uses H1 as a rewrite source).")
        hype = _META_HYPE.search(title)
        if hype:
            add("SEO", BLOCK, slug, "title-hype",
                f'Title makes an unsupported superlative or guarantee ("{hype.group(0)}").')
        credential = _META_CREDENTIAL.search(title)
        if credential and not _credential_supported(credential.group(1), title):
            add("GROUNDING", BLOCK, slug, "title-credential",
                f'Title credential claim is not covered by policy/registry: "{credential.group(0)}".')

    dm = re.search(r'name="description" content="([^"]*)"', h)
    desc = html.unescape(dm.group(1)) if dm else ""
    if not desc:
        add("SEO", BLOCK, slug, "meta-description", "No meta description.")
    else:
        kw = m.get("focusKeyword")
        if kw:
            dterms = _terms(desc)
            missing = [t for t in re.findall(r"[a-z]+", kw.lower()) if len(t) >= 3 and t not in dterms]
            if missing:
                add("SEO", WARN, slug, "desc-keyword",
                    f'Meta description is missing focus-keyword term(s) {missing} from "{kw}" (Google bolds query terms in the snippet).')
        hype = _META_HYPE.search(desc)
        if hype:
            add("SEO", BLOCK, slug, "desc-hype",
                f'Meta description makes an unsupported superlative or guarantee ("{hype.group(0)}").')
        credential = _META_CREDENTIAL.search(desc)
        if credential and not _credential_supported(credential.group(1), desc):
            add("GROUNDING", BLOCK, slug, "desc-credential",
                f'Meta credential claim is not covered by policy/registry: "{credential.group(0)}".')
        if len(desc) > DESC_MAX:
            add("SEO", WARN, slug, "desc-length",
                f"Meta description {len(desc)} chars -- Google truncates past ~{DESC_MAX}, cutting the CTA.")
        elif len(desc) < DESC_MIN:
            add("SEO", WARN, slug, "desc-length",
                f"Meta description {len(desc)} chars -- under {DESC_MIN}; a thin snippet wastes SERP real estate.")

    if not re.search(r'rel="canonical"', h):
        add("SEO", BLOCK, slug, "canonical", "No canonical URL.")

    if m.get("focusKeyword") and slug not in ("index", "about", "contact"):
        # the slug should reflect SOME distinctive token of the focus keyword
        # (city pages: "/brookfield" for "window installation brookfield wi" is correct)
        toks = [t for t in re.findall(r"[a-z]+", m["focusKeyword"].lower())
                if len(t) > 2 and t not in ("wi", "the", "and", "for")]
        if toks and not any(t in slug for t in toks):
            add("SEO", WARN, slug, "slug-keyword", f'Focus keyword not reflected in the URL slug "/{slug}".')

    # TOWN-DUMP guard (CONTENT_RULES §3 — "the single biggest existential risk"). Google's
    # keyword-stuffing policy bans by example "blocks of text that list cities and regions a
    # page is trying to rank for." A LINKED service-area list is explicitly allowed, so drop
    # anchored text first, then flag an UNLINKED run of >=3 service-area towns in the visible
    # body. This is what catches raw client copy (Waukesha's bare "Delafield, Hartland, Sussex").
    if ALL_TOWNS:
        unlinked = strip_tags(re.sub(r"<a\b[^>]*>.*?</a>", " ", body, flags=re.S))
        towns_re = "|".join(re.escape(t) for t in ALL_TOWNS)
        dump = re.search(rf"(?:{towns_re})(?:\s*,\s*(?:and\s+)?(?:{towns_re})){{2,}}", unlinked)
        if dump:
            add("SEO", BLOCK, slug, "town-dump",
                f'Unlinked town list in the body ("{dump.group(0)[:55]}...") -- Google keyword-stuffing '
                f"example. Link each town to its page (a linked service-area list is allowed).")

    # JSON-LD must parse
    for block in re.findall(r'<script type="application/ld\+json">(.*?)</script>', h, re.S):
        try:
            json.loads(block)
        except Exception as e:
            add("SEO", BLOCK, slug, "invalid-jsonld", f"JSON-LD does not parse: {e}")

    for img in re.findall(r"<img\b[^>]*>", body):
        if not attr(img, "alt"):
            add("SEO", BLOCK, slug, "img-alt", "Image without alt text.")

    # Google can only crawl real <a href>. JS-only nav is invisible.
    if re.search(r"<a\b(?![^>]*href=)[^>]*onclick=", h):
        add("SEO", BLOCK, slug, "js-only-link", "Anchor without href (JS-only). Google cannot crawl it.")

    if slug != "index" and not inbound[slug]:
        add("SEO", BLOCK, slug, "orphan", "No inbound internal links. Google: every page should be linked from >=1 other page.")

# ============================================================ 4. CONVERSION
for slug, p in pages.items():
    h = p["html"]
    tels = re.findall(r'href="tel:', h)
    if not tels:
        add("CONVERSION", BLOCK, slug, "no-click-to-call", "No tel: click-to-call link anywhere on the page.")
    header = h[:h.find("</header>") + 9] if "</header>" in h else ""
    if 'href="tel:' not in header:
        add("CONVERSION", BLOCK, slug, "phone-above-fold", "Phone not in the header -- fails the 5-second test.")
    if "callbar" not in h:
        add("CONVERSION", BLOCK, slug, "no-sticky-callbar", "No sticky mobile call bar (local-service traffic is mostly mobile).")
    if "<form" in h:
        fields = len(re.findall(r"<(input|select|textarea)\b", h))
        visible = fields - len(re.findall(r'type="(hidden|checkbox)"', h)) - h.count('class="hp"')
        if visible > FORM_MAX_FIELDS:
            add("CONVERSION", WARN, slug, "form-length", f"{visible} visible form fields (>4). Short forms convert better.")
        if 'name="company"' not in h:
            add("CONVERSION", WARN, slug, "no-honeypot", "Form has no honeypot spam guard.")
    if len(tels) < 3 and slug not in ("contact",):
        add("CONVERSION", WARN, slug, "few-ctas", f"Only {len(tels)} call CTAs -- repeat the ask down a long page.")

# ============================================================ GROUNDING (audit mode)
# No fact ledger for site #1 (client-authored prose), so every number and every
# credential-style claim is surfaced for human sign-off. This IS the claims audit.
# Claim categories that CANNOT be true without a client-provided fact.
# Grouped so the audit is a decision list, not a wall of sentences.
CLAIM_KINDS = {
    "credentials":  r"\b(licensed|insured|bonded|certified installers?|fully licensed)\b",
    "tenure":       r"\b(since \d{4}|\d+\+? years? of experience|over \d+ years)\b",
    "volume":       r"\b(thousands of|hundreds of|\d[\d,]{2,} (?:windows|projects|installs))\b",
    "warranty":     r"\b(warrant\w+|guarantee\w*)\b",
    "offer":        r"\b(financing|free estimate|no.?obligation)\b",
    "availability": r"\b(24/7|same[- ]day|emergency service)\b",
    "pricing":      r"\$[\d,]+(?:\s*[-–]\s*\$?[\d,]+)?",
    "stats":        r"\b\d{1,3}\s?%|\bU-factors? of \d?\.\d+",
}
claims = defaultdict(lambda: defaultdict(set))   # kind -> {sentence}
for slug, p in pages.items():
    txt = strip_tags(main_html(p["html"]))
    for sent in re.split(r"(?<=[.!?])\s+", txt):
        sent = sent.strip()
        if not (20 < len(sent) < 200):
            continue
        for kind, pat in CLAIM_KINDS.items():
            if re.search(pat, sent, re.I):
                claims[kind][sent[:110]].add(slug)

# ============================================================ REPORT
by_gate = defaultdict(lambda: defaultdict(int))
for f in findings:
    by_gate[f["gate"]][f["severity"]] += 1
blocks = [f for f in findings if f["severity"] == BLOCK]
warns  = [f for f in findings if f["severity"] == WARN]

print("=" * 78)
print(f"  SITEFORGE SCORER  --  {SPEC['business']['domain']}  ({len(pages)} pages)")
print("=" * 78)
for gate in ("COMPLIANCE", "INTEGRITY", "GROUNDING", "SEO", "CONVERSION"):
    b, w = by_gate[gate][BLOCK], by_gate[gate][WARN]
    status = "PASS" if b == 0 else "FAIL"
    print(f"  {gate:11s} {status:5s}  blocks={b:<3d} warns={w}")
print()

print(f"  Doorway similarity (top 3, city name neutralized) -- block >={DUP_BLOCK:.0%}")
for j, a, b in dupe_matrix[:3]:
    print(f"    {j:6.1%}  {a} ~ {b}")
worst = dupe_matrix[0][0] if dupe_matrix else 0
print(f"    worst={worst:.1%}  -> {'SAFE' if worst < DUP_WARN else 'ELEVATED' if worst < DUP_BLOCK else 'DOORWAY RISK'}")
print()

if blocks:
    print(f"  X {len(blocks)} BLOCKER(S) -- build does not ship:")
    for f in blocks:
        print(f"    [{f['gate']}/{f['check']}] {f['page']}: {f['message']}")
    print()
if warns:
    print(f"  ! {len(warns)} warning(s):")
    for f in warns[:20]:
        print(f"    [{f['gate']}/{f['check']}] {f['page']}: {f['message']}")
    if len(warns) > 20: print(f"    ... and {len(warns)-20} more")
    print()

total_claims = sum(len(v) for v in claims.values())
print(f"  GROUNDING / CLAIMS AUDIT -- {total_claims} distinct claims need a source before launch")
print("  (no fact ledger yet: site #1 is client-authored prose, so every claim is unbacked)")
print()
for kind in CLAIM_KINDS:
    items = claims.get(kind) or {}
    if not items: continue
    print(f"    [{kind.upper()}]  {len(items)} claim(s), {len(set().union(*items.values()))} page(s)")
    for sent, slugs in sorted(items.items(), key=lambda x: -len(x[1]))[:3]:
        print(f"       ? \"{sent}\"  ({len(slugs)} pages)")
    if len(items) > 3:
        print(f"       ... +{len(items)-3} more")
print()

print("=" * 78)
if blocks:
    print(f"  RESULT: BLOCKED ({len(blocks)} blockers, {len(warns)} warnings)")
else:
    print(f"  RESULT: PASS ({len(warns)} warnings) -- clears the gate")
print("=" * 78)

json.dump({"pages": len(pages), "findings": findings,
           "worstSimilarity": worst, "claims": {k: {s: sorted(v) for s, v in d.items()} for k, d in claims.items()}},
          open(os.path.join(ROOT, "score-report.json"), "w", encoding="utf-8"), indent=2)

sys.exit(1 if blocks else 0)
