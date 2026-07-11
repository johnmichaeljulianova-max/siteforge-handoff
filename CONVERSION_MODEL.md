# What Defines a Good (Converting) Local-Service Website — SiteForge's Parametric Model

**Date:** 2026-07-11
**Purpose:** Define, once, what makes a local-service website *sell* — independent of niche — so SiteForge can generate a high-converting site for **any** trade (windows, plumbing, roofing, HVAC, tree service, garage doors, …) by filling parameters into one invariant structure.
**Business model:** We rent leads. The site is **brand-neutral and conversion-maximal — the lead is the product.** We optimize for tracked phone calls + form fills, never for brand vanity.

---

## 0. The core insight (why this is parametric)

Every local-service buyer is the **same animal**: a homeowner with a problem, some urgency, who wants a trustworthy local pro and wants it handled fast. The niche only changes the **nouns** (service words) and the **proof** (credentials, licensing, typical price). Therefore:

> **The conversion spine is invariant. Only parameters change per niche/city/business.**

A good site = **invariant spine** (below) + **parameter pack** (§4) + **content** (client- or AI-provided).

---

## 1. The job of the site (one sentence, every niche)

**Turn a stranger with a problem into a tracked phone call or form fill — in the fewest seconds and with the least doubt possible.**

Not: look pretty. Not: rank #1. Those are *means*. The only output that counts is a lead.

---

## 2. The three visitors (every niche has them — only the mix changes)

| Intent | Mindset | Wants first | Design answer |
|---|---|---|---|
| **NOW** (emergency/urgent) | "I need someone today." | Phone number, "same-day / 24-7," proof you'll actually answer | Phone everywhere, urgency badge, click-to-call |
| **SOON** (considered/planning) | "Who's legit, and what'll it cost?" | Proof you're real, what to expect, ballpark price, no-pressure promise | Trust stack, process, price guidance, FAQ, free-estimate CTA |
| **COMPARING** (getting 3 quotes) | "Give me a reason to pick you." | Free estimate, fast response, financing, reviews | Differentiators, offer, reviews, low-friction form |

**Parameter — `urgencyProfile`:** the niche's mix. Emergency plumber ≈ 70% NOW. Window replacement ≈ mostly SOON/COMPARING. Roofing after a storm spikes NOW. This weighting decides how loud the urgency elements get, but **all three are always served above the fold.**

---

## 3. The conversion spine — the 8 invariants a good site MUST hit

These are true for every niche. If any is missing, the site leaks leads.

1. **Instant clarity (the 5-second test).** What you do + where + that you're reachable, visible before any scroll: *"{Service} in {City} · {Phone} · Free Estimates."*
2. **One-tap contact, everywhere.** Click-to-call in header, hero, every section end, and a sticky mobile call bar. Contact is never more than a thumb-reach away.
3. **The trust stack, up front.** The 4–6 reasons to believe: licensed & insured, years in business, warranty, reviews, "no high-pressure sales." Doubt is the #1 lead-killer.
4. **Speed.** Instant load, flawless on a phone. A slow page *is* a lost lead. (This is why the stack is static/zero-JS — a means to the sale.)
5. **Objection removal.** Answer the top worries in-page (how long, how much, do I have to be home, do you serve my town, is it guaranteed). An unanswered worry closes the tab.
6. **One action per page.** Every page drives the *same* ask: call or request the estimate. No competing goals, no "read our history" detours.
7. **Proof over claims.** Reviews, ratings, credentials, real photos, specific local references. Show, don't assert.
8. **Local relevance.** Name the city and region on the page. "We serve *your* town" beats generic every time and is what makes the SEO money pages rank.

---

## 4. The parameter pack (what changes per site — the `site-spec.json` contract)

Everything niche-specific is a parameter. The template never hard-codes "windows."

**Niche**
- `service.noun` (e.g. "window installation", "drain cleaning", "roof replacement")
- `service.verb` (install / repair / replace / clean / remove)
- `service.list[]` (the 3–6 sub-services, each with slug + blurb + focus keyword)
- `problemWords[]` (what's wrong: "drafty," "leaking," "clogged," "storm-damaged")
- `urgencyProfile` (NOW/SOON/COMPARING weighting)
- `priceBand` + `priceUnit` (e.g. "$400–$1,200 per window") — only if client-provided
- `buyingCycle` (impulse/emergency vs. considered) → controls how much education content

**Geo**
- `primaryCity`, `region/county`, `serviceArea[]` (the towns → city money pages)
- `climate/local hooks` (optional flavor that makes copy feel local)

**Business (NAP + trust)**
- name, phone (tracked), email, address/service-area, hours, `emergency`
- `founded` / `yearsExperience`, `licensed`, `insured`, `warranty`, `financing`
- `usps[]`, `guarantees[]`

**Proof**
- `reviews[]` / `aggregateRating` (real only — never fabricated)
- `credentials[]` (licenses, certifications, manufacturer partners)
- `photos[]` (client > AI-generated > licensed stock; never scraped)

**Offer & conversion**
- `primaryCTA` (call), `secondaryCTA` (form), form fields, `offer` (free estimate / same-day / financing)
- `tracking` (call-tracking number, form → Brevo list + owner alert)

**Brand (minimal — we rent leads)**
- `colors` (default: clean, trustworthy palette), `logo` (optional wordmark fallback), `tone`

---

## 5. The invariant page anatomy (section order = a proven conversion funnel)

Same skeleton for every niche; each section consumes parameters. Sections can be toggled/reordered by `urgencyProfile`, but this is the default that sells:

**Home / primary service page**
1. **Header** — brand/wordmark + nav + click-to-call (sticky)
2. **Hero** — 5-second clarity: H1 `{Service} {City}`, sub, phone CTA + estimate CTA, trust badges
3. **Trust bar** — licensed · insured · years · free estimates (the strip under the hero)
4. **Intro / "trusted {service} in {city}"** — reassure + keyword
5. **Services grid** — the sub-services as cards, each linking to its page
6. **Why choose us** — differentiators (the trust stack expanded)
7. **Process** — "here's what to expect" (kills the fear of the unknown)
8. **Benefits / outcomes** — what they get (savings, comfort, safety, value)
9. **Proof** — reviews / credentials / before-after
10. **Service areas** — the town chips (local relevance + internal links to city pages)
11. **FAQ** — objection removal (doubles as FAQPage schema)
12. **Final CTA** — one more call/estimate push
13. **Footer** — nav, service areas, NAP, hours, legal

**Service page** — hero + that one service deep + process + FAQ + CTA + related services/cities.
**City page** — hero `{Service} {City}` + all services *for that city* + local hooks + service-area cross-links + CTA. (These are the SEO money pages.)
**About** — trust/credibility (E-E-A-T), still ends in a CTA.
**Contact** — phone + hours + short form + service areas. The conversion destination.

---

## 6. The conversion primitives (must exist on EVERY page)

- **Phone**, tracked, click-to-call, in header + hero + section ends + sticky mobile bar.
- **Short form** (name, phone, "what do you need") → Brevo (list + instant owner alert). Short = more fills.
- **Trust badges** repeated near every CTA.
- **Breadcrumbs** (orientation + schema).
- **No dead ends** — every page offers the next step.

---

## 7. Success metric + instrumentation (how we know it sells)

- **Primary KPI: conversion rate** = (calls + form fills) ÷ visits. Not traffic, not rankings.
- **Instrument both:** call-tracking number (per site) + form → Brevo. Every lead logged.
- Feed lead volume + conversion **back to Niche Hunter** so the ROI model learns which niche/city actually pays. Closes the loop.

---

## 8. The "Good Website" scorecard (parametric rubric — the build gate)

A site ships only if it scores. Two halves:

**A. Conversion score** (does it sell?)
- Phone visible above the fold, click-to-call ✓
- 5-second test passes (what/where/reachable, no scroll) ✓
- Sticky mobile call bar ✓
- Trust stack above the fold ✓
- Short form present, ≤4 fields, wired to Brevo ✓
- One clear action per page (no competing CTAs) ✓
- Top objections answered (FAQ present) ✓
- Proof block present (reviews/credentials) ✓
- CTA repeated ≥3× per long page ✓

**B. SEO score** (can they find it?) — from PLAN.md §8: one-H1, meta title/desc, keyword in URL/H1, JSON-LD, internal links/no-orphan, sitemap, Core Web Vitals ≥90, unique-content floor.

**Ship gate:** both halves must clear threshold. Red = block, yellow = warn. Per-page report card + site roll-up.

---

## 9. Hard rules (carried from global memory)

- **No invented data.** No fake reviews, ratings, credentials, or "our work" photos. Everything traces to client-provided facts or is clearly generic. Missing fact → leave the slot empty / flag, don't fabricate.
- **No image scraping** (esp. Facebook Marketplace). Client photos > AI-generated > licensed stock.
- **Brand-neutral by default** (we rent leads) — but every claim on the page must be *true* for the contractor who ends up taking the leads, or it's a liability.
- **The rubric is a gate, not a suggestion.**

---

## 10. Evidence base — decisions locked by research (2026-07-11)

Deep-research run (105 agents, primary sources: Google Search Central, FTC, BrightLocal). Three forks; two settled decisively, one came back empty.

### A. Auto-derive structure + a REQUIRED unique-content floor per page — LOCKED
Google does **not** penalize templated/programmatic `{service} in {city}` pages *for being auto-generated.* Scaled-content-abuse and doorway policies are **intent-and-value based**, not automation-based ("unique value vs. volume" is the decisive factor; a 2025 Ahrefs study of 600k+ URLs found no correlation between AI text and lower rankings). **BUT** the doorway policy explicitly names *"multiple pages targeted at specific regions or cities that funnel users to one page"* — i.e. a city-page network whose only job is to route to one phone number **is** the thing Google demotes.
- **Rule:** auto-derive every structural block from facts, but **each city/service page must carry a floor of genuinely unique, locally-useful copy** (real neighborhoods, roads, schools, local specifics — which the Waukesha content already does). Enforce a **unique-content floor** in the scorer; a page under it doesn't build. This is the anti-thin-content gate, now evidence-backed.
- **Drives customers:** the hybrid path lets us scale city/service coverage (= more ranking surface = more calls) without a demotion that would zero out the leads.
- *(A single-brand first-party site is governed by scaled-content-abuse, NOT site-reputation-abuse — that policy is about third-party pages piggybacking a host, and doesn't apply to us.)*

### B. No-invented-data = a HARD BUILD GATE — LOCKED
The evidence makes this a legal question, not a preference:
- **FTC Rule on Consumer Reviews & Testimonials (16 CFR Part 465), effective Oct 21, 2024** bans creating/buying/selling/**disseminating** fake or false reviews & testimonials, including AI-generated ones. Civil penalty **up to $53,088 per violation** (rises annually). Each fake = a separate violation.
- **Posting testimonials on your own site = "disseminating"** — no hosting safe-harbor. And liability **extends to the agency/party that builds or supplies them** — i.e. **us, the site builder.** Fabricating a "what our customers say" block exposes SiteForge itself.
- Also bans **incentivizing a sentiment** (discount-for-5-stars) and requires **disclosing insider reviews** (staff/owner/relatives).
- **Conversion side:** real ratings *gate the lead* — BrightLocal LCRS 2026: **68% of consumers won't use a business under 4 stars** (up from 55% in 2025). The star rating sits *upstream* of the call.
- **Rule:** required-but-missing/inferred facts **block the build** (already the design). No fabricated reviews, ratings, testimonials, credentials, or "our work" photos — ever. Real trust signals go **near the primary CTA** (where they gate the decision).
- **Drives customers:** accuracy + real reviews are a *direct* lead lever (sub-4-star or review-less = filtered out before converting); faking them is illegal and lands on us.

### B′. Affiliate trust constraint (important nuance)
On a **lead-gen affiliate site there is no single "our"** whose reviews/testimonials/photos we can honestly show. So the trust layer must be **honest-by-construction**: verifiable, generic credibility ("licensed & insured pros," years-in-trade *if true for the routed buyer*, real certifications) — **not** fabricated first-person testimonials or a star badge we can't source. Where real reviews aren't available, we lean on *provable* trust (licensing, guarantees, response speed, free-estimate offer) instead of inventing social proof. See [[COMPLIANCE]].

### C. Meta titles/descriptions — storage settled, CTR best-practices UNRESEARCHED
- **Storage location:** rendered HTML is identical regardless of where meta lives in source → **central page registry** (our convenience, one control panel). Settled by engineering fact, not at issue for SEO.
- **CTR best-practices** (length before truncation, city/keyword placement, whether phone/"free estimate"/ratings in the tag lift click-through, home vs service vs city differences): **zero claims survived verification — genuinely unanswered.** Flagged for a focused re-run before we finalize meta-writing rules. Not blocking the data model.

---

## TL;DR

A good local-service website is **one invariant conversion spine** (clarity → contact → trust → speed → objection-kill → proof → one action) wrapped around a **parameter pack** (niche nouns + geo + business facts + proof + offer). SiteForge's job: hold the spine constant, swap the parameters, score it against the rubric, ship only what clears. Windows is just parameter set #1.
