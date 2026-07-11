# SiteForge — The Scorer (the Oracle)

**Date:** 2026-07-11
**Why this doc:** The AI is a fuzzy generator with no truth signal. **The checker is the leverage.** The scorer is the only thing standing between a plausible-sounding page and a page that is *true, compliant, and converts.* It is the single most important component in SiteForge.

**⚠️ FOLKLORE PURGE:** every earlier rubric draft (PLAN §8, CONVERSION_MODEL §8) contained checks the research has since **disproven**. Building those checks would have *automated the myths* and produced worse pages. This doc supersedes them. **Every check below is either evidence-backed, mechanically necessary, or legally required — nothing is included because "SEO people say so."**

---

## 0. Structure — four gates

| Gate | Nature | Failure = |
|---|---|---|
| **1. COMPLIANCE** | Legal / contractual. Pass-fail, unscored. | **HARD BLOCK** — never ships |
| **2. INTEGRITY** | Anti-doorway / anti-spam. Guards the existential risk. | **HARD BLOCK** |
| **3. SEO** | Crawlability + relevance. Evidence-backed only. | Block or warn |
| **4. CONVERSION** | Does it make the phone ring. | Block or warn |

**Ship rule: zero BLOCKs, and score ≥ threshold. Red blocks. Yellow warns. The gate is not a suggestion.**

---

## 1. COMPLIANCE GATE — hard blocks, no score

Every one of these is a legal or contractual line. **Any failure stops the build.**

| Check | Why | Source |
|---|---|---|
| **Every claim traces to an approved fact** (provenance map; zero unbacked claims) | No-invented-data. Accuracy is contractual with SD. | SD ToS |
| **No fabricated reviews / testimonials / star ratings** — every review has a verifiable, attributed source or is absent | FTC: up to **$53,088/violation**; own-site testimonials count as "disseminating"; **liability reaches us, the builder** | 16 CFR 465 |
| **No `aggregateRating` / `Review` in JSON-LD** unless real, sourced reviews exist | Fabricated schema = fabricated claim | FTC + Google |
| **No fabricated credentials / licensing / "years in business"** — true for the routed buyer or removed | Misrepresentation | FTC / SD ToS |
| **Phone = the correct Service Direct tracking number** | Wrong number = **$0 earned.** Site is pointless. | SD |
| **TCPA consent disclosure on every lead form** | TCPA | Federal |
| **No Service Direct trademarks/branding** on the site | SD ToS | SD ToS |
| **No Facebook Marketplace / Craigslist** as image source or traffic channel | Banned SD traffic source + copyright | SD ToS |
| **Zero unresolved RFIs** on required facts | An unresolved fact is an unresolved dimension | House rule |

---

## 2. INTEGRITY GATE — the anti-doorway oracle 🚨

**This guards the single biggest existential risk to a procedural site generator.** Google's doorway policy bans *"pages targeted at specific regions or cities that funnel users to one page"* and *"substantially similar pages."* A generator that mass-produces near-identical city pages **kills itself.** So we detect it *before* Google does.

### 2.1 Near-duplicate detection — **the most important check in the system**
- Compute pairwise similarity across all generated pages, **on the *unique prose* only** (strip shared structural blocks — nav, footer, services grid, CTAs — which are *supposed* to repeat).
- Method: shingled MinHash / cosine similarity over the unique-content blocks.
- **BLOCK if any two pages exceed the similarity ceiling.** A city page whose prose is a near-copy of another city page with the town swapped is a doorway page **by Google's own definition.**
- **This is the check that makes procedural generation survivable.** Without it we are mass-producing exactly the thing that gets demoted.

### 2.2 Genuine-local-substance check (city pages)
Each city page must carry **real, page-specific local substance** — not a template with the name swapped. Assert presence of *specific* local facts unique to that page (neighborhoods / roads / landmarks / municipal permit notes). **BLOCK** a city page that contains no local specifics beyond the city name.

### 2.3 City-dump / keyword-stuffing guard
Google bans **by example**: *"blocks of text that list cities and regions that a web page is trying to rank for."*
- **BLOCK** any comma-list of ≥N place names that is **not rendered as real links** to real pages.
- *(Our current Waukesha content violates this verbatim — see CONTENT_RULES §3.)*
- **BLOCK** lists of phone numbers used as filler.
- **WARN** on unnatural repetition of any phrase (a *spam guard*, **not** a density target).

### 2.4 Keyword-cluster check
**BLOCK** if two pages target the same search intent (`plumber waukesha` vs `waukesha plumber`). **One page per keyword manufactures the doorway pattern** — variants must be clustered onto one page.

---

## 3. SEO GATE — evidence-backed only

### BLOCK (mechanically necessary — Google's own docs)
| Check | Source |
|---|---|
| Every page has **≥1 inbound internal `<a href>` in the SERVED HTML** (no orphans) | *"Every page you care about should have a link from at least one other page"* |
| **All nav/CTA links are real `<a href>`** — no JS-only `onclick` | *"Google can only crawl your link if it's an `<a>` element with an `href`"* — a JS-only link is **invisible** |
| **Exactly one `<h1>`** | Structure |
| **Unique title per page** — never "Home", never boilerplate, never a stuffed keyword list | Google's documented **rewrite triggers** — a rewrite = we lose the line the customer reads |
| **Meta description present**, contains focus keyword *(for SERP bolding — a display behavior, not a ranking factor)* | Google |
| **Focus keyword in the URL slug** | Convention + relevance |
| **Canonical URL present**; page in `sitemap.xml` unless `noindex` | Google |
| **Valid JSON-LD** (parses; no fabricated fields) | schema.org |
| **All images have alt text** | Accessibility + relevance |
| **HTTPS + mobile viewport** | Baseline |

### WARN
- **Title exceeds mobile-truncation budget** (~50–60 chars) → load-bearing words get cut. Front-load service + city. *(Truncation argument, not a proven CTR one.)*
- **H1 doesn't match the title.**
- **Money page has few inbound internal links** (aim for *tens* from genuine contexts, not 2–3). Never exceed ~45–50. *(Correlational — Zyppy. Never claim it causes 4× traffic.)*
- **Identical exact-match anchor text repeated in every template slot** → vary anchors naturally. *(Google: keyword-crammed anchors = link spam.)*

### INFO ONLY (report, never gate)
- **Word count.** Reported for visibility. **NEVER a pass/fail threshold** — Google explicitly has *no preferred word count*, and *writing to a word count* is on Google's list of **warning signs of search-engine-first content.**

---

## 4. CONVERSION GATE — does it make the phone ring

### BLOCK
- **Phone visible above the fold**, as a real `tel:` click-to-call link.
- **Sticky mobile call bar** present. *(Local-service traffic is overwhelmingly mobile.)*
- **The 5-second test:** H1 states *service + city*; the phone is reachable **without scrolling**.
- **Lead form:** present, **≤4 fields**, wired to Brevo, **has the TCPA consent line**, has spam protection.
- **One primary action per page** — no competing CTAs.

### WARN
- Trust signals present **near the primary CTA** (that's where they gate the decision).
- FAQ block on money pages (objection removal; doubles as FAQPage schema).
- CTA repeated ≥3× on long pages.
- **Page speed / Core Web Vitals** — flagged as a **conversion** issue. *(No evidence it moves local rankings; a slow page loses calls at any position. Do not sell it as a ranking lever.)*

### POST-LAUNCH (measured, not built)
- **Target: ≥10–15% of unique visitors → phone calls** (Service Direct's own published benchmark), ~60% billable.
- This is the real scorecard. Everything above is a *proxy* for it.

---

## 5. Checks we DELETED — and why (the folklore purge)

| Deleted check | Why it's gone |
|---|---|
| ❌ **Word count 1,500–2,000 floor** | Google: *"a preferred word count? (No, we don't.)"* — and writing-to-a-count is a **named warning sign of manipulative content.** Padding buries the phone number. |
| ❌ **1% keyword density target** | Mueller, asked directly: **"no."** Zero density guidance exists in Search Central. Replaced by an *unnatural-repetition spam guard* only. |
| ❌ **1–2 authoritative outbound links** | **Zero surviving evidence.** Link out only where it genuinely serves the reader. |
| ❌ **CTR title tricks** (⭐, "Free Estimate", 40–60 char band) | **Every supporting stat refuted 0-3.** Google strips emoji anyway. |
| ❌ **CWV as a ranking gate** | No evidence for local rankings. Kept as a **conversion** warn. |

> **The lesson:** a rubric built on SEO folklore doesn't just waste effort — it *actively degrades the page* (padding, stuffing) and lowers conversion. **The purge is a feature.**

---

## 6. Scoring math & the report

- **Compliance + Integrity:** pass/fail. **Any failure = BLOCK.** No score, no override.
- **SEO + Conversion:** weighted score 0–100 each, with hard blocks inside.
- **Ship rule:** `zero BLOCKs AND seo ≥ threshold AND conversion ≥ threshold`.

**Report (per page + site roll-up):**
1. Rendered preview
2. Green/yellow/red per check
3. **Provenance panel** — every claim → the fact it came from; **unbacked claims in red**
4. Outstanding RFIs
5. Word count + similarity scores (informational)

This report *is* the human review surface (see [[PIPELINE]] §3.9): the scorer does the grunt work, **the human only judges what a human is uniquely good at — is it true, and does it sound right.**

---

## 7. Open items
- [ ] Similarity ceiling: what % is "too similar"? Needs calibration on real pages. **Riskiest unknown in the whole system.**
- [ ] Minimum count of unique local facts per city page.
- [ ] Ship thresholds for the SEO/Conversion scores.
- [ ] Does the Zyppy internal-link optimum even hold on a 12-page site? (Open research question — don't over-fit the rule.)
