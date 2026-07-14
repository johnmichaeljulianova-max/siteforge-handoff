# SiteForge — Multi-Site Model (one engine → site #2, #10, #50)

**Date:** 2026-07-11
**Status:** Planned. **⚠️ Hard dependency:** the backlink/PBN research (in flight) may change §4. Designed to be safe under the worst case.

---

## 0. The core principle (same as everything else)

**One engine. N data folders.** Nothing about a site lives in code — a site is *data* (facts + content + theme + domain). Fix the engine once, every site inherits it. This is "template + parameters" applied at repo scale.

**But there's a tension unique to multi-site:** the very thing that makes it efficient (one shared engine) is the thing that creates a **detectable network footprint.** So the engine must be shared while the *rendered output* is genuinely varied. That tension drives most of the design below.

---

## 1. Repo layout

```
siteforge/                     ← one repo (github.com/tomcat955/siteforge)
├── packages/
│   └── engine/                ← THE SHARED PRODUCT
│       ├── components/        section blocks (Hero, ServicesGrid, FAQ, CTA…)
│       ├── layouts/
│       ├── lib/               seo, schema, internal-link graph
│       ├── scorer/            SEO + conversion + compliance rubric
│       └── themes/            theme variants (layouts + palettes) ← see §4
├── sites/
│   ├── waukesha-windows/      ← site = DATA ONLY
│   │   ├── site-spec.json     facts, niche, geo, page registry, integrations
│   │   ├── content/           per-page blocks (prose)
│   │   ├── public/            logo, real photos
│   │   └── theme.json         which theme + palette
│   └── <site-2>/
├── tools/                     CLI: plan · spec · generate · review · build · deploy
└── portfolio.json             registry: domains, SD numbers, Brevo lists, status, KPIs
```

**Rejected:** one forked repo per site. Fork = divergence = no fix propagation = 50 sites rotting independently.

---

## 2. What's shared vs. what varies

| Shared (the engine) | Varies per site (the data) |
|---|---|
| Section components, layouts | `site-spec.json` (business facts, niche vocab, cities, services) |
| SEO layer (meta, JSON-LD, sitemap, link graph) | Content blocks (all prose) |
| Scorer (SEO + conversion + compliance) | **Theme** (layout variant + palette) |
| Content pipeline + auto-repair loop | Domain |
| Deploy scripts | **SD tracking number**, **Brevo list**, **analytics property** |
| CLI | Logo, real photos |

---

## 3. Versioning & fix propagation

- Engine is **semver-versioned**; each site **pins an engine version** in its spec.
- Fix a bug / improve conversion → **bump engine → rebuild → re-score → redeploy.**
- Batch ops: `siteforge build --all`, `siteforge deploy --all`.
- **Risk:** a bad engine change breaks 50 sites at once.
  **Mitigation:** (a) the scorer gates every rebuild — a regression can't deploy; (b) **canary** — roll to one site, verify live, then the rest.

---

## 4. 🚨 Footprint / PBN risk — the thing that could kill the network

*(Design assumptions pending the backlink research. Built to survive the worst case.)*

Google can't see our repo. A footprint is built from what's **observable**: shared IPs, shared registrant, shared analytics IDs, byte-identical templates, cross-linking, and identical content patterns. **The single biggest tell is a network of same-owner sites linking to each other.**

**Hard design rules:**
1. **NO cross-linking between our sites. Ever.** This is the classic PBN signature and the #1 thing that turns "a portfolio" into "a link scheme." Our sites are strangers to each other.
2. **Separate analytics / tracking per site.** No shared GA/GTM property tying them together.
3. **❌ SETTLED 2026-07-11 (Research Run 6) — THEME VARIATION IS DEAD. Do not build it.**
   - **Shared templates are not a penalty. There is no policy hook for one.** Nothing in Google's spam policies names shared templates, themes, markup, CSS, hosting, WHOIS, or analytics IDs. Every documented enforcement hook is **content-, intent-, or link-based**. (The Shopify/Wix/WordPress argument holds: millions of byte-identical sites rank fine.)
   - **The ONLY mention of "template" in the policies** is under *Thin affiliation*: *"cookie-cutter sites or templates **with the same or similar content replicated**."* → templates are implicated **only when the CONTENT is also replicated.** It was never about the skin.
   - **Mueller's line means the OPPOSITE of how it's quoted.** *"significantly different, not just with a modified logo or color scheme"* = **a cosmetic reskin will NOT save you.** It is an instruction to vary **substance**, not design.
   - **Google strips boilerplate before fingerprinting.** Nav/footer/CTA/scaffolding are discarded before duplicate clustering — **a shared skin cannot put two sites in the same duplicate cluster.** Only near-identical *main content* can.
   - **Varying design would likely COST us leads:** prototypical, conventional, low-complexity designs test as the **most appealing and most credible**; and ~**1/3 of deliberate design changes actively hurt** the metric they targeted (Kohavi/Microsoft experiment corpus).
   - **✅ UNIFORMITY IS AN ASSET:** one template across the network lets us **pool traffic from every site into a single A/B test.** Fifty sites optimizing one template converge on a winner far faster than any site could alone. Variation would destroy that.
4. **✅ CONTENT IS THE ONLY REAL DEFENSE.** Substantively different, genuinely useful per-site content is a **necessary (not sufficient)** floor. This is the same defense as the doorway rule — and it's the *only* one that's documented.
5. **Infrastructure footprints are NOT a documented signal.** No primary source names shared hosting/IP/registrant/analytics as an enforcement trigger — **Google's named signals are all LINKS and CONTENT.** Vary infra as cheap insurance, but **effort spent on footprint obfuscation is effort not spent on the content bar that actually bites.**
6. **⚠️ The tail risk is CORRELATED.** Across dozens of same-owner sites, **one detection pattern can take the entire network down at once.** That asymmetry is the argument for conservatism.

### ⚖️ The line we will not cross
There's a difference between **legitimate operational separation** (separate analytics, distinct design, no artificial cross-linking) and **fabricating identity** (fake owners, fake addresses, invented businesses to look unrelated). **We do the former and never the latter** — consistent with the no-invented-data rule and the FTC/Service Direct exposure that lands on *us*.

> **Honest flag:** if it turns out the network only survives by *deception*, that is a verdict on the model, not a problem to engineer around. Better to know now.

---

## 5. Two risk axes when scaling (both have unknown ceilings)

| Axis | The risk | Control |
|---|---|---|
| **Within a site** | Too many thin city pages → **doorway abuse** (Mueller: ~1,300 city pages = doorway) | Each city page a genuine destination; cluster keyword variants onto one page |
| **Across sites** | Too many similar sites, one operator → **network footprint / scaled-content abuse** | No cross-linking; theme variation; genuine per-site content; scale deliberately |

**Neither ceiling is publicly known.** So: **scale deliberately, monitor for demotion, don't bet the farm on volume.**

---

## 6. The site lifecycle — underwriting, not betting

**(Framing corrected 2026-07-11, per Colin.)** A site is **not a bet** — it's a **pragmatic, data-driven build**, underwritten with real numbers: Niche Hunter quantifies demand, Service Direct quantifies lead value, and the agents drive build cost toward zero. A kill criterion isn't pessimism; it's the **stop-loss any underwriter sets.**

### The equation
`EV = searches × CTR@rank × visitor→call × billable-rate × payout − build cost`

| Term | Status |
|---|---|
| Payout per call (~$40) | ✅ **Known** (SD) |
| Billable rate (~60%) | ✅ **Known** (SD) |
| Visitor→call (10–15%) | 🟡 SD benchmark — *industry's number, not ours yet* |
| Search volume | 🟡 **Estimated** — Ahrefs: *"always an estimation"*, ~60% accurate; GKP overestimates 54% of the time |
| **CTR at our achievable rank** | ❌ **UNKNOWN** — swings 3.4× by SERP layout; AI Overviews −58% |
| **Will we rank at all** | ❌ **UNKNOWN** — GBP-less, doorway exposure, no backlinks yet |

**Four terms are known or estimable. Two are unknown — and they're the two that decide the outcome.**

### → Site #1 is the CALIBRATION RUN, not a gamble
Its job is to **measure our own coefficients** (actual rank-time, actual CTR, actual visitor→call, actual billable rate). Once measured, sites #2–50 become *literally* the pragmatic data-driven builds Colin describes — because we'd be using **our own numbers** instead of the industry's, several of which this project has already **proven wrong** (word count, keyword density, every CTR stat).

### ⚠️ The corollary of cheap builds
If agents drive build cost → 0, then **cost stops being the constraint and UNIQUENESS becomes it.** Cheap mass production is *exactly* what Google's scaled-content-abuse and doorway policies target. The binding limit on scale is no longer *"can we afford to build it"* but **"can each page carry genuine value"** — enforced by the near-duplicate detector in [[SCORER]] §2.

## 6b. Lifecycle mechanics

```
opportunity → build → launch → RAMP (months — SEO is slow) → measure → keep / fix / kill
```

- **Ramp reality:** local organic takes **months**, not weeks. The portfolio needs patience and cash-flow tolerance.
- **Per-site economics tracked in `portfolio.json`:** build cost, time-to-first-lead, leads/mo, revenue (calls × ~$40) vs. cost (domain + hosting + build time).
- **Kill criterion (define before launching, not after):** if a site hasn't produced *X* qualified calls by month *N*, kill or repurpose. Prevents a portfolio of zombies.
- **Feed results back to Niche Hunter** so the ROI model learns which niche/city archetypes actually pay. **The portfolio is the training data.**

---

## 7. The scaling policy - parallel, measured cohorts

**The funded portfolio may build multiple pre-authorized experiments in parallel.** Group launches into measurable cohorts, preserve per-site attribution, and apply stop-loss rules from observed results. Shared-engine assembly remains serialized; research and generation may fan out.

1. **Site #1 (Waukesha windows)** — reference implementation. Content is client-provided; we build the engine around it. *Proves: can we build it, does it rank, does it convert?*
2. **Site #2** — the first *true* procedural test: Niche Hunter picks it, AI generates the content, per-page human review. *Proves: does the machine work without hand-holding?*
3. **Site #3+** — only after #1 ranks and #2 proves the pipeline.

The whole model rests on unproven assumptions (organic-only can rank without a GBP; procedural city pages survive doorway detection; a call converts at SD's 10–15% benchmark). **Site #1 is the experiment that tests them for the price of one site instead of fifty.**

---

## 8. Shared operational registry (`portfolio.json`)

Per site: domain + renewal · SD tracking number · Brevo list ID · Search Console property · engine version · launch date · status · KPIs (visits, calls, forms, conversion rate, revenue).
This is the dashboard that tells us which bets are working — and it's the feedback loop into Niche Hunter.

---

## 9. Open items
- [ ] **Backlink/PBN research (in flight)** — may rewrite §4. Especially: is a same-owner network inherently a PBN?
- [ ] Kill criterion: actual numbers (X calls by month N).
- [ ] Domain strategy: exact-match-per-city (`windowinstallationwaukesha.com`) vs. brandable. *(Site #1 is already EMD.)*
- [ ] How are SD tracking numbers provisioned per site/campaign?
- [ ] Do theme variants meaningfully reduce footprint, or is content the only real defense?
