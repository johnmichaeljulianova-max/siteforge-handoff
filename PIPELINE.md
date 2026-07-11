# SiteForge — Build Pipeline

**Date:** 2026-07-11
**Governing principle:** The AI is a fuzzy generator with no truth signal — **the checker is the leverage.** So: AI touches exactly ONE stage; every other stage is deterministic code or a human checkpoint. If a stage *can* be code, it *is* code. The one fuzzy stage is boxed on both sides (approved-facts-in, deterministic-scorer-out, then human judgment).

---

## The conveyor

```
NICHE HUNTER + SERVICE DIRECT
        │  (keywords + volume + competition)   (buyer availability)
        ▼
[0] OPPORTUNITY INTAKE ......... code ....... go/no-go + qualified keyword list
        ▼
[1] KEYWORD LIST → PAGE PLAN ... code ....... the page registry (which pages exist, tiered)
        ▼
[2] SPEC ASSEMBLY ............. code+human .. site-spec.json (facts, provenance-tagged, validated)
        ▼
[3] CONTENT GENERATION ........ AI (caged) .. content blocks per page   ◄── the ONLY fuzzy stage
        ▼
[3.5] AUTO-REPAIR LOOP ........ code ....... scorer grades → regenerate failures → until it passes
        ▼
[3.9] PER-PAGE HUMAN REVIEW ... human ...... truth + tone only (see §Review Queue)
        ▼
[4] BUILD / ASSEMBLY .......... code ....... Astro → dist/ + schema + sitemap + link graph
        ▼
[5] FINAL GATE ................ code ....... full-site scorecard + compliance + tech checks
        ▼
[6] DEPLOY .................... code ....... host + domain + form→Brevo + SD number + submit sitemap
        ▼
[7] MONITOR / FEEDBACK ........ code ....... calls + forms → conversion rate → back to Niche Hunter
```

---

## Stages

### [0] Opportunity intake — *code*
Niche Hunter supplies niche/geo/keywords + volume + competition + CPC. We check **Service Direct has a buyer** for that service in that geo. No volume or no buyer → **stop, next opportunity.**
**Out:** qualified keyword list + go/no-go.

### [1] Keyword list → page plan — *code*
Apply the two hard filters and volume tiers from [[CONTENT_RULES]] §1: has volume **AND** we can sell it. Cluster keywords into pages (primary money pages ~50+/mo, secondary ~10/mo, zero → skipped). Cluster into service pages, city pages, support pages.
**The sitemap builds itself. Deterministic — no guessing page count.**
**Out:** the page registry → `pages[]` in the spec.

### [2] Spec assembly — *code + human*
Fill the parameter pack (business NAP, niche vocab, cities, services, offer, brand, integrations, SD tracking number). **Every fact is provenance-tagged:** `client-provided` / `derived` / `default`. A **required fact that's missing or merely inferred becomes an RFI that BLOCKS progress** — exactly like an unresolved dimension on a print. Validate against JSON Schema.
**Out:** validated `site-spec.json`.

### [3] Content generation — *AI, caged*
The only fuzzy stage. Rules of the cage:
- **Structural blocks auto-derive from facts** (services grid, area chips, trust bar, city cross-links, CTAs, breadcrumbs) — no AI involved.
- **Prose blocks** (hero line, intro, local specifics, FAQ) are written **only from approved facts, referenced by token.** The AI is never handed a review, a rating, or a stat it could parrot — **it cannot invent what it was never given.**
- Must satisfy [[CONTENT_RULES]]: 1,500–2,000 words on money pages, focus keyword in title/H1/meta description, keyword-density ceiling, internal links, 1–2 external authoritative links on money pages, short+warm About/Contact.
- **Never generates:** facts, meta values that must contain exact keywords (templated/derived), schema, reviews, testimonials, credentials.
- *Site #1 skips this stage* — client-provided copy is structured into blocks directly.

### [3.5] Auto-repair loop — *code*
**The page must be mechanically perfect before a human ever sees it.** Scorer grades the generated page; each failed check (too short, keyword missing from H1, no external link, unbacked claim) is fed back and **that page is regenerated targeting the failure.** Loop until it passes or escalates.
**This is what makes per-page human review survivable — the human never wastes a second on a checklist.**

### [3.9] Per-page human review — *human* **(DECISION: 2026-07-11 — per-page review, max control)**
Every page is reviewed and approved by a human before it locks. But because of [3.5], the human is **only judging what humans are uniquely good at:**
- **Is it TRUE?** Every claim traceable to an approved fact; nothing fabricated. (FTC/SD liability lands on *us* — see [[COMPLIANCE]].)
- **Does it SOUND right?** Tone, plain language, family-business warmth, no AI slop.
- Approve / edit inline / reject → regenerate.

### [4] Build / assembly — *code*
Astro renders spec + approved blocks → static HTML. Injects SEO layer (meta, JSON-LD LocalBusiness/Service/FAQPage/BreadcrumbList, canonical, OG), auto-writes `sitemap.xml` + `robots.txt`, wires the internal-link graph + breadcrumbs.
**Out:** `dist/`.

### [5] Final gate — *code*
Whole-site scorecard. **Red blocks, yellow warns.**
- **SEO score** — one H1, meta title/desc + focus keyword, keyword in URL/H1, density ceiling, word-count floor, valid JSON-LD, internal links/no orphans, sitemap, Core Web Vitals ≥90.
- **Conversion score** — phone above fold + click-to-call, sticky mobile call bar, 5-second test, trust near CTA, form ≤4 fields wired to Brevo, one action per page, FAQ present, CTA repeated.
- **Compliance gate** — no invented data, no fabricated reviews/testimonials, phone = **SD tracking number**, TCPA consent on form, no SD trademarks, no FB-Marketplace/Craigslist anything.
- **Tech** — broken links, orphan pages, missing alt text, Lighthouse.
**Target (Service Direct's own benchmark): ≥10–15% of unique visitors convert to calls.**

### [6] Deploy — *code*
Cloudflare Pages (or self-host), attach domain, wire form → serverless fn → **Brevo** (list + instant owner alert) + Turnstile/honeypot, confirm the **SD tracking number** is live, submit sitemap to Search Console.

### [7] Monitor / feedback — *code*
Calls (SD dashboard) + form fills (Brevo) → **conversion rate = (calls + forms) ÷ visits**. Feed lead volume + conversion **back to Niche Hunter** so the ROI model learns which niche/city actually pays. Closes the loop.

---

## The Review Queue (makes per-page review fast)

Per-page review only scales if the human is *checking*, not *hunting*. So the review surface shows, per page:
1. **Rendered preview** (what the visitor sees)
2. **Score card** — already green on all mechanical checks (thanks to [3.5])
3. **Provenance panel** — every claim on the page, mapped to the fact it came from. **Unbacked claims flagged in red.**
4. **RFIs** outstanding
5. **Actions:** Approve · Edit inline · Reject → regenerate

The scorer does the grunt work; the human does the judgment. **Nothing reaches review until it's mechanically perfect.**

---

## The determinism split (why this is safe at scale)

| Deterministic code | Caged AI | Human |
|---|---|---|
| intake, page plan, spec validation, auto-repair, build, scoring, deploy, monitor | prose only, from approved facts, must pass scorer | supply facts, resolve RFIs, **approve every page** |

Eight of nine stages are checkable code. The one fuzzy stage is boxed on both sides.

---

## Graduation path (honest note on scale)

Per-page review is **human-time-bound** — at 50 sites it becomes the bottleneck. That's the right call *now* (the generator is unproven and the legal liability is ours). The path to loosening it is to **earn it**: once the scorer + generator have run N sites with zero truth/claim defects caught at review, downgrade per-page review to **sampling/spot-check** on generated pages, keeping mandatory human review for anything touching **claims, credentials, reviews, or pricing**. Loosen only when the checker has proven itself — never before.

---

## Commands (dev ergonomics)

- `siteforge plan <opportunity.json>` → page registry
- `siteforge spec` → assemble + validate spec, list RFIs
- `siteforge generate` → AI content + auto-repair loop → review queue
- `siteforge review` → the review UI
- `siteforge build` → dist/ + score report
- `siteforge deploy` → live
Re-runnable and idempotent: change a fact → rebuild → re-score.
