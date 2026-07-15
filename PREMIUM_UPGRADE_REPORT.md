# SiteForge Premium Upgrade — Handoff Report

**Status:** Complete and verified locally. **Nothing has been pushed or deployed.**
**Date:** 2026-07-16 · **Branch:** `premium-redesign`

---

## What this did

Moved all premium quality **into the shared engine** (the template), so **every site the generator
produces is premium by default** — with no per-site work — while staying **honest** (any section
without real data simply doesn't render) so it always clears SiteForge's quality gate.

## What changed (all in `engine/` → inherited by every site)

1. **Premium design system** — `styles/global.css` rewritten: depth/shadows, gradient buttons,
   glossy cards, glass header, richer sections (all driven by each site's brand colors). Ledger
   charts (`tools/images.py`) restyled to match.
2. **Premium by default** — `lib/stylekit.ts`: picks fonts + colors + a trade motif automatically
   from the trade (e.g. plumbing → editorial serif; garage-door → industrial type + buttons that
   *roll up like garage doors* on hover). A spec can still override any of it.
3. **Four data-driven, honest sections** — richer **hero** (3D-tilted media + a ledger stat card),
   **stat strip**, **why-us band**, **proof strip**. All **fail-closed**: they show only real,
   cited data and render nothing when it's absent. New files: `components/StatBlock.astro`,
   `WhyUs.astro`, `ProofStrip.astro`; `lib/stats.ts`; `tools/stats.py`.
4. **SEO** — auto `robots.txt` (`pages/robots.txt.ts`) with sitemap link, fixed Open Graph /
   social tags, `theme-color`, and rich structured data (Service + FAQ + Breadcrumb + Org).
5. **Fixes** — year formatting bug (1993 was showing as "1,993"); verified every API token in
   `.env` (see blockers below).

## Verified

- **22/22 automated browser checks passed** on vegas-plumbing (clean build, quality gate,
  zero console errors, every premium component present on homepage + service pages, SEO correct).
- **Quality gate (scorer):** vegas-plumbing **PASS**, renton-garage-door **PASS**.
- Portability confirmed across all three content sites.

## Site status

| Site | State |
|------|-------|
| **vegas-plumbing** | ✅ Ready — passes the gate, fully premium |
| **renton-garage-door** | ✅ Ready — passes the gate, fully premium |
| **vegas-hvac** | ⚠️ Blocked — needs a real phone number (below) |
| racine-plumbing / waukesha-windows | Empty stubs — no content generated yet |

---

## Needs Sir Tom (the only blockers to going live)

1. **Real HVAC phone number** → unblocks vegas-hvac. Its number is a placeholder
   (`(000) 000-0000`, `tel: null`), so the conversion gate correctly refuses to ship it.
   Fill in `sites/vegas-hvac/site-spec.json` → `business.phone`:
   `display`, `tel` (e.g. `+1702...`), and `href` (`tel:+1702...`).
2. **Valid Cloudflare API token** → the token in `.env` is **invalid** (verified against
   Cloudflare). Required for deploy only; local build/preview doesn't need it.
   Create at: dash.cloudflare.com → My Profile → API Tokens → **"Edit Cloudflare Pages"** template.
   (The other env tokens — DataForSEO, Brevo, Porkbun, Census — are all **valid**.)

---

## Next steps (exact commands, after you verify with Sir Tom)

**A. Quick local check (no credentials needed):**
```
cd "D:\TCB METAL WORKS PROJECTS\siteforge"
python deploy/deploy.py build vegas-plumbing      # → RESULT: PASS
npx serve sites/vegas-plumbing/dist -l 4300       # → open http://localhost:4300
```

**B. Share the work with Sir Tom via GitHub** (all changes are committed locally on this branch):
```
git push -u origin premium-redesign               # prints a "create pull request" link
```

**C. Go live** (only after the phone number + a valid Cloudflare token are in place):
```
python deploy/deploy.py preflight vegas-plumbing        # readiness check
python deploy/deploy.py ship vegas-plumbing --dry-run   # full rehearsal, uploads nothing
python deploy/deploy.py ship vegas-plumbing             # live to Cloudflare Pages
```

## Design themes & customization (new)

The engine now ships **six selectable design styles**, so the generator can produce
distinct-looking sites (not just recolored ones). The default is **Signature**; a spec opts
into another via `brand.theme`, and fine-tunes with `brand.design` knobs. Themes change only
shape/depth/density (and, for Luxury, dark surfaces) — not the trade's fonts or content — so the
scorer is unaffected.

```jsonc
"brand": {
  "theme": "minimal",            // minimal | bold | classic | luxury | playful  (omit = Signature)
  "design": {                     // optional per-site knobs (all optional)
    "radius": "4px",              // corner roundness
    "hero": "flat",               // "flat" | "tilt"
    "density": "spacious"         // "compact" | "comfortable" | "spacious"
  }
}
```

- **Signature** — warm editorial: rounded, glossy depth, tilted hero (the current look).
- **Minimal** — airy & flat: hairline borders, subtle shadows, straight hero, solid buttons.
- **Bold** — high-impact: sharp corners, hard offset shadows, thick borders, heavy type.
- **Classic** — formal: squared corners, restrained shadows, static cards, straight hero.
- **Luxury** — dark & elegant: deep charcoal surfaces, brand accent, bright metallic numerals.
- **Playful** — rounded & friendly: pill buttons, round icon blobs, soft big shadows, hover wink.

All six are verified rendering on vegas-plumbing (scorer still PASS). Existing sites stay on
Signature until a `brand.theme` is added.

## Notes

- All changes are **committed locally** on `premium-redesign`; **nothing pushed or deployed.**
- `.env` stays local (gitignored). No secrets are in any commit.
- **Regenerate ledger visuals per site** when facts change:
  `set SITEFORGE_SITE=...\sites\<name>` then `python engine\tools\images.py` and
  `python engine\tools\stats.py`, then `python tools\assemble.py <name> --build`.
- To make a **new site** premium, nothing extra is required — the style kit applies automatically
  from the trade. To feature headline numbers, add a `"stat": {label, unit, order}` field to a few
  cited facts in that site's `facts/`.
- A separate **portfolio design demo** (hand-built, not from the generator) is at
  `OTHER WEBSITE IMPROVEMENTS\portfolio.html`.
