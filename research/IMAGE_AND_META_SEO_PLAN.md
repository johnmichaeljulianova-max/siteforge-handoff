# Image & Meta-Tag SEO Plan

Scope: how many photos a site needs and what each should show, plus the meta/head layer
that maximizes organic reach + click-through. Written for the shared engine + the
per-trade image pipeline (`tools/genimages.py`) we already have. Grounded in our own
hard-won research — see `CONTENT_RULES.md` / memory: **no GBP → no map pack**, we win
**local organic** (on-page ~33% + links ~24%), doorway abuse is the existential risk, and
a pile of SEO folklore is dead (no word-count rule, no keyword density, CTR-boost stats
refuted). Every claim below is graded so we don't reinstate folklore.

Grades: **[EVIDENCE]** backed by Google guidance or our research · **[CWV]** real ranking
factor via Core Web Vitals · **[CONV]** drives our north star (calls/forms), not rank ·
**[HYGIENE]** correctness/eligibility, not a boost · **[FOLKLORE-AVOIDED]** a myth we refuse.

---

## Part 0 — The bug that triggered this

`spec.heroImage` is a **single site-wide field**, so the water-heater hero renders on every
page — including Drain Cleaning. Same defect on `ogImage` (falls back to one site-wide
default). **The #1 fix is per-page-type hero resolution.** Everything in Part 1 depends on it.

---

## Part 1 — Photo plan

### The honest premise (read first)
Photo **count is not a ranking lever.** There is no "N images ranks better." Images earn
SEO four specific ways, and the plan optimizes for those, not for a number:

1. **Uniqueness / anti-doorway [EVIDENCE].** A procedural site's biggest risk is looking
   templated. A page with its own *topically correct* photo looks like a real destination.
   This is the strongest SEO reason for per-page imagery — it's the same axis the
   anti-doorway gate already polices in prose.
2. **Performance [CWV].** The hero is almost always the LCP element. Images are the single
   biggest Core Web Vitals lever, and CWV *is* a ranking factor. So: **fewer, well-optimized
   images beat many heavy ones.** One eager hero, everything else lazy.
3. **Image-search traffic [EVIDENCE].** Descriptive filename + alt + surrounding text +
   inclusion in the sitemap = eligibility for Google Images, a real secondary channel.
4. **Trust → conversion [CONV].** Real-looking equipment/scene photos raise trust and push
   the call/form. This is the north star; it matters even where rank is unaffected.

**Hard honesty rule (unchanged, 16 CFR 465):** equipment and scenes ONLY. Never a person
posed as our staff, never a job posed as ours, no trucks/logos/text. Enforced by the
pipeline's GUARD + lint. Cartoon mascots are the separate `--illos` track.

### The set: driven by page TYPE, not a magic number
Photos are **per-trade** (one set serves every site of that trade). Charts are **per-site**
(auto-generated, free). Target **~2 images above/near the fold per page**: one topically
correct hero + one supporting shot — enough for uniqueness + engagement, not so many they
wreck CWV.

Per-trade photo pack (plumbing shown; formula generalizes):

| # | Asset | Type | Used on | Status |
|---|-------|------|---------|--------|
| 1 | **Homepage hero** — trade overview scene | hero | index | ✅ water-heater-hero (repurpose or make a broader scene) |
| 2 | **Service hero ×N** — one per service, matching the service | hero | each service page | ❌ **the gap** — need drain hero, water-heater hero, emergency hero |
| 3 | **Supporting detail ×3–5** — equipment/problem close-ups | in-body figure | by topic, reused | ✅ pipe-scale, sink-drain, shutoff-valve (add 1–2: corroded fitting, water softener) |
| 4 | **Area/streetscape ×1** (optional) — generic valley/neighborhood | city hero | city pages | ⬜ optional |
| 5 | **Charts** — housing-age (per city) + water-hardness (trade) | figure | index + city + service | ✅ auto |
| 6 | **Mascots** — wrench + phone | brand | all pages | ✅ shared `engine/brand/` |

**Formula:** `1 home hero + 1 hero per service + 3–5 detail shots (+1 optional area) ≈
8–9 generated photos per trade`, reused across all that trade's sites. For plumbing (3
services) that's ~8. **We currently have 4** — missing the 3 service-specific heroes and
1–2 detail shots.

### Per-page assignment (12-page plumbing site)
| Page | Hero (above fold) | Supporting figure |
|------|-------------------|-------------------|
| index (home) | homepage/trade hero | water-hardness chart + pipe-scale |
| **drain-cleaning** | **drain/rooter hero** (fixes bug) | sink-drain |
| **water-heater-repair** | **water-heater hero** | pipe-scale |
| **emergency-plumber** | **burst-pipe / shutoff hero** | shutoff-valve |
| 6 × city | trade hero (or area streetscape) | that city's housing-age chart |
| about | trade tools/scene | — |
| contact | none (optional static map) | — |

City pages deliberately **do not** get unique photos — we can't honestly shoot "our work in
Henderson," and the per-city **housing-age chart is already the unique visual**. Don't
manufacture 6 near-identical "city" photos; that adds weight and doorway smell for no gain.

### Mechanism to build (Phase 1)
Replace the single `spec.heroImage` with **per-page-type resolution**:
- Add `spec.heroImages: { "default":…, "service-default":…, "city-default":…, "<slug>":… }`
  (slug override wins → type default → site default).
- A resolver in `[slug].astro` / `index.astro` picks the hero by slug→type and **passes it
  to both `<Hero>` and `Seo ogImage`** (fixes per-page social preview too).
- Extend `genimages.py` plumbing manifest with the 3 service heroes; regenerate → review →
  wire.
- Later: promote the per-trade photo set to a shared location (like `engine/brand/`) so a
  2nd plumbing city reuses it instead of regenerating (the manifest already says "per-trade").

---

## Part 2 — Meta / head SEO plan

### What we already have (keep — it's good)
`Seo.astro` emits: unique `<title>`, `<meta description>`, self-referencing **canonical**,
`robots` (noindex opt), full **Open Graph** (type/site_name/title/description/url/image/
locale), **Twitter** summary_large_image, and injects page **JSON-LD**. Plus
`@astrojs/sitemap` → `sitemap-index.xml`, `robots.txt` referencing it, one-H1 rule, titles
≤60, descriptions 140–160 with the focus keyword, and Organization/Service/FAQ/Breadcrumb
schema. Titles are already unique and keyword-front-loaded. **We are not starting from zero.**

### Fixes & additions (graded, tied to the engine)

1. **Per-page `ogImage` = that page's hero [HYGIENE/CONV].** Today it falls back to one
   site-wide default → every share shows the same picture. Pass the resolved per-page hero
   (Part 1) as `ogImage`. Ships with the hero fix.

2. **Title formulas, deterministic per type [EVIDENCE truncation, FOLKLORE-AVOIDED].**
   Keep ≤~60 chars to avoid SERP truncation — **not** because "40–60 chars = +33% CTR"
   (refuted). Front-load the query.
   - Home: `{Trade} in {PrimaryCity} {ST} | {short value}`
   - Service: `{Service} {City} {ST} | {Brand}`
   - City: `{Trade} {City} {ST} | {top 2 services}`

3. **Description formulas [HYGIENE, CONV].** 140–160, unique, **contains the query terms**
   (Google bolds them in the snippet — the one real, modest CTR effect), one concrete hook +
   the ask. Not a ranking factor; write for the click. No fabricated claims.

4. **Structured data completeness [HYGIENE, not a boost].** Confirm every service+city page
   emits `Service` (with `areaServed` = the city), `FAQPage` where FAQs exist,
   `BreadcrumbList` everywhere. Schema = **eligibility for rich results**, not a rank lift —
   and we're **GBP-ineligible**, so no `LocalBusiness`/map-pack fantasy (already decided:
   `Organization`, honest, no fake `PostalAddress`).

5. **Image sitemap entries [EVIDENCE].** `@astrojs/sitemap` lists URLs only. Add image
   entries (hero + figures per page) so Google Images can index them — the secondary channel
   from Part 1.

6. **Internal-link anchors / kill town-dumps [EVIDENCE — our spam landmine].** Google bans
   "blocks of text listing cities a page targets." Every city/service mention = a real link
   with descriptive anchor text to the real page. Descriptive anchors also spread relevance.

7. **`og:type` per page [HYGIENE, minor].** `website` for home, `article` for content pages.

8. **LCP discipline [CWV — real].** Hero `fetchpriority="high"` + eager (already), everything
   else `loading="lazy"` (already), correct `width/height` on every image (already — prevents
   CLS). Keep pages zero-JS (Astro default). Consider `<link rel="preload">` the hero.

9. **Honesty guard in meta [project rule].** No `#1 / best / award-winning / top-rated /
   Licensed & Insured / ⭐` in titles or descriptions — the same first-person/credential ban
   the `accept` oracle applies to body prose should extend to title/description.

10. **Consistency [HYGIENE].** One canonical trailing-slash convention; `html lang` +
    `og:locale` set; `sitemap` + `robots.txt` present in every site's `public/`.

### Explicitly NOT doing (folklore / dead)
- ❌ `meta keywords` tag (ignored for ~20 years).
- ❌ Writing titles/desc to a target character count "for CTR" (refuted).
- ❌ Keyword density targets (Mueller: "no").
- ❌ `LocalBusiness` schema to "rank locally" (we're GBP-ineligible; it needs an address we
  don't have — a false claim).
- ❌ Star ratings / review schema we can't legally own (FTC 16 CFR 465).

---

## Suggested order
- **Phase 1 — DONE:** per-page hero + ogImage resolver (`heroFor(slug)`); generated 3 service
  heroes (home/drain/emergency), review-gated + wired. Drain-cleaning now shows a drain.
- **Phase 2 — DONE:** meta honesty guard (BLOCK superlatives/credentials in title+desc),
  desc-length gate, image sitemap (per-page raster images), cage aligned to the gate.
- **Phase 2.5 — DONE (cleanup):** made desc-keyword (token-based) and h1-title-mismatch
  (token-overlap) accurate; trimmed 3 long descriptions. SEO gate now 0 blocks / 0 warns.
- **Phase 3 — DONE:** verified internal links (descriptive anchors, no town-dumps) + schema
  completeness (Org/Service/FAQ/Breadcrumb). Added a TOWN-DUMP scorer guard (BLOCK on an
  unlinked >=3-town run in the visible body).
- **Phase 4 — DECIDED & BUILT (reversed the original plan):** do NOT share/reuse photos across
  sites. Identical photos across our own domains are a network footprint, and Google Images
  dedupes identical files to one canonical (reuse earns ~0 image-search value per site).
  Generation is cheap (Codex / the user's ChatGPT), so **every site regenerates its OWN photos**
  with **deterministic per-site variation** (`genimages.variation()` — light/angle/lens keyed by
  site+image; stable across reruns). The pipeline is now: `genimages.py <site>` (generate w/
  variation → `_review`) → review/delete duds → `genimages.py <site> --wire` (move to
  public/img, set `spec.heroImages`, inject figures, re-accept) → `assemble.py --build`.
  Caveats: the dominant footprint is the shared TEMPLATE, not images (per-site layout variation
  would matter more); the cartoon **mascots stay shared** (generic art, low risk).
- **Open, if wanted:** a deep-research run on 2026 image-SEO weight (treated conservatively
  as a secondary channel here); per-site *structural* variation if footprint becomes a concern.

Open question worth a deep-research run if we want certainty: **2026 image-SEO weight** (how
much Google Images / unique imagery actually moves local-organic traffic) — everything above
treats it as a secondary channel, which is the conservative read.
