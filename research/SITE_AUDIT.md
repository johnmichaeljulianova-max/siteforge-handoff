# Site Template Audit — vegas-hvac (research agent, 2026-07-12)

## P0 — CONVERSION PATH WAS BROKEN IN THE RENDERED OUTPUT (FIXED)
- **Root cause:** content JSON files had no `type` field, so `[slug].astro`'s `page.type`
  was undefined everywhere. This silently disabled BOTH the lead form (gated on
  type==='contact') AND per-page Service schema (gated on type==='service'||'city') on
  every money page. The form rendered on ZERO pages, including /contact. 48 CTAs pointed
  at /contact (no form). `#lead-form` target existed nowhere; 0 tel: links.
- **FIX APPLIED:** derive `pageType` from slug membership in `[slug].astro` (can't drift);
  render the on-page lead form + `id="lead-form"` anchor on every money page + homepage
  (about stays clean). Service schema restored on all 9 money pages.
- **The lesson:** the scorer's 24 CONVERSION blocks were flagging this; it was dismissed
  as "all the tracking number." It was a separate real defect. Trust the oracle.

## P1 — CONVERSION (evidence-based, still TODO)
- Form now on every money page (done). Consider: hero secondary CTA → on-page anchor
  (partly done). Emergency page should escalate urgency (call CTA + cooling-load chart
  above fold) — HONEST urgency (the heat), never "24/7"/"same-day"/response-time promises.
- Trust next to the CTA: the "what happens when you call" 3-step + license-verify link
  (NV Contractors Board register, ask for C-21 number) — our differentiator, near-free.

## P2 — SEO
- **BACKLINKS = the 24%-of-weight gap with no plan.** Zero-backlink site won't rank in a
  metro this competitive on on-page alone. On-brand play: package the Census/NOAA charts
  as a linkable data page, pitch to local news/blogs (earned editorial links only — NO
  PBN, NO cross-site interlinking per the network-doorway rule).
- schema.ts: omit null fields (telephone/priceRange/foundingDate/empty hours) instead of
  emitting them. (done: robots.txt + favicon.svg added.)

## P3 — UX/a11y
- Add skip-link to <main>; confirm focus-visible. Hero image compliant as generic object.
- Template design/hierarchy is clean — the WIRING was the weak point, not the template.

## DO NOT DO (folklore / compliance lines)
- No word-count floors, keyword-density, CTR title tricks, outbound-link quotas, CWV
  ranking-lift claims. No fake reviews/ratings/testimonials, no "Licensed & Insured"/"our
  techs" about US, no AggregateRating/Review schema, no PBN/cross-site interlinking.
