# SiteForge — What's Missing to Automate Niche #2

**Date:** 2026-07-11
**Question:** what do we need to build to do site #1 again, for a different niche, automatically?

---

## The one-sentence answer

> **We never built the thing that MAKES content — because site #1's content was handed to us in Word docs.**

`tools/ingest.py` is a **bridge, not a component.** It exists solely to parse Colin's 12 `.docx` files. **Site #2 has no `.docx` files.** What replaces it is the **Fact Ledger + caged generator** — the missing half of the product.

Everything else is mechanical.

---

## Measured state of the engine

| File | Hardcoded niche/geo refs | Verdict |
|---|---|---|
| `tools/ingest.py` | 35 | 🔴 **throwaway** — replaced by the content engine |
| `src/pages/index.astro` | 6 | 🟡 de-niche (mechanical) |
| `src/pages/[slug].astro` | 3 | 🟡 de-niche |
| `src/components/*` (Header, Footer, Hero, Blocks, ContactForm) | 11 | 🟡 de-niche |
| `src/lib/schema.ts` | 2 | 🟡 de-niche (`areaServed` hardcoded to "Waukesha County") |
| `tools/scorer.py` | 6 | 🟢 **already ~parametric** (reads site-spec) |
| `site-spec.json` | 0 | 🟢 **fully parametric** |

**The Astro engine is ~70% parametric. The scorer is ~90%. The content engine is 0%.**

---

## TIER 0 — De-niche the engine *(mechanical, ~1 day)*

Nothing here is hard; it's find-and-replace with discipline.

1. **Add a `niche` block to `site-spec.json`** — the trade vocabulary the templates read:
   ```json
   "niche": {
     "noun": "window installation", "plural": "windows", "verb": "install",
     "servicesLabel": "Window Services", "estimateLabel": "Free Window Estimate",
     "areaServed": "Waukesha County, Wisconsin",
     "trustLine": "Serving Waukesha County Since 2014"
   }
   ```
2. **Replace all 23 hardcoded strings** in `src/` with spec reads (H2s, hero badges, trust bar, footer blurb, form service options, `areaServed` in schema).
3. **Extract to `packages/engine` + `sites/<name>/`** per [[MULTISITE]] — engine = code, site = data.

**Test that it worked:** swap the spec to a fake plumbing niche and rebuild. If the site says "Drain Cleaning" everywhere with zero code edits, the engine is real.

---

## TIER 1 — The Content Engine *(the actual work, and the moat)*

This is the missing half. See [[CONTENT_ENGINE]] + [[GROUNDING]].

4. **The Fact Ledger** — schema + store. Every fact: `{id, value, type, provenance, source, retrieved, confidence}`. Nothing else in the system may assert anything not in here.

5. **Fact acquisition agents** ← **THE REAL WORK**
   - **Niche fact pack** (per trade, written ONCE, amortized across every city): the domain knowledge — for plumbing: pipe types, water-heater sizing, code, frozen-pipe risk. Researched + cited.
   - **City fact pack** (per market, the unique local truth): neighborhoods, roads, landmarks, housing stock + age, climate factors that affect *this* trade, **municipal permit specifics**, local pricing.
   - Web-search + fetch agents → structured cited facts → human spot-check.
   - **This is what makes pages non-interchangeable, and it's the ONLY thing standing between us and the doorway policy.** It's also the expensive part competitors won't do — hence the moat.

6. **Caged generator** — AI writes blocks **only from the ledger**. It cannot invent because it was never handed anything to invent from. No word-count target, no density target (both disproven folklore).

7. **Auto-repair loop** — generate → score → feed failures back → regenerate that page → repeat until it passes. This is what makes per-page human review survivable.

---

## TIER 2 — Scorer upgrades *(cheap, very high value)*

8. **🚨 CROSS-PAGE CONSISTENCY CHECK — build this next.**
   This is the check that caught the fabricated energy-savings numbers ($300–500 vs $200–350 vs $200–400 across four same-county towns). **I found that BY HAND. It must be code.**
   Rule: the same fact stated with different values on different pages = **fabrication → BLOCK.**
   It is the single best hallucination detector we have, it already proved itself on real content, and it isn't automated yet.

9. **Number oracle + proper-noun oracle** (needs the Ledger — same feature as #4):
   - Every number on the page must exist in the ledger.
   - Every proper noun (street, neighborhood, school, brand) must exist in the ledger. **An LLM will happily invent "Maple Ridge Estates."**

---

## TIER 3 — Pipeline front end

10. **Opportunity intake → page plan** (PIPELINE stages 0–1): Niche Hunter export → filter by *(has volume × has an SD buyer)* → **cluster keyword variants onto one page** → emit the `pages[]` registry.

**⛔ BLOCKED on things that aren't code:**
- **Niche Hunter's competition metric appears broken** — it says *"0 competitors"* for a SERP containing Home Depot and Renewal by Andersen. **This is the input every build/don't-build decision rests on.** Must be fixed before it can drive an automated page plan.
- **How do we programmatically know an SD buyer exists** for a given {service, city}? No API/process identified.
- **What's Niche Hunter's export format?**

---

## TIER 4 — Ops

11. Brevo serverless function (form → list + owner alert) · **SD tracking-number provisioning per site** · Cloudflare Pages deploy · domain + DNS · GSC submission · `portfolio.json` registry.
12. **Review queue UI** — rendered preview + green scorecard + **provenance panel** (every claim → its source). Today this is a terminal dump.

---

## Non-code blockers (need a human, not a commit)

| Blocker | Owner |
|---|---|
| Niche Hunter competition metric is wrong | **Colin** |
| SD buyer-availability check (per service × city) | **Colin** |
| SD tracking number provisioning | **Colin** |
| Full SD Affiliate Quality Control Guidelines (portal export) | **Colin** |
| Site #1 claims sign-off ([[CLAIMS_AUDIT]]) | **Colin / contractor** |
| **The contractor-partnership decision** — may dissolve the GBP, doorway, E-E-A-T *and* reviews problems at once | **Thirt + Colin** |

---

## Recommended build order

1. **Cross-page consistency check** *(hours — it already caught real fabrication by hand)*
2. **De-niche the engine + extract to `packages/engine`** *(~1 day — proves the factory with a fake plumbing spec)*
3. **Fact Ledger + acquisition agents** *(the real work, and the moat)*
4. **Caged generator + auto-repair loop**
5. Page plan *(blocked on Colin)*
6. Ops + review UI

**The honest summary: two days of mechanical work gets us an engine. The Fact Ledger is the product.**
