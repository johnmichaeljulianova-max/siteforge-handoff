# SiteForge — Procedural Local-Service Website Generator

**Working name:** SiteForge (rename freely)
**Date:** 2026-07-10
**Owner:** Thirt + Colin
**Relationship to Niche Hunter:** Niche Hunter decides *what niche / what city / is it worth it.* SiteForge takes that decision and **builds, optimizes, and ships the site** that ranks and converts. Niche Hunter is the scout; SiteForge is the factory.

---

## 1. Goal

Take a niche + city (+ client-provided content for site #1) and **procedurally generate a beautiful, SEO-complete local-service website** that:
- Ranks for `{service} {city}` money keywords
- Converts visitors into leads (calls + form fills)
- Ships as a fast static site to a real domain
- Scores itself against an SEO rubric so we know it's done right *before* we publish

We build many of these, so everything is **template + data**: one engine, one content spec per site, N sites.

---

## 2. Core architecture (recommended)

```
Niche Hunter output ──▶ site-spec.json ──▶ SiteForge engine ──▶ static site ──▶ deploy
                          (the data)         (Astro templates)     (HTML/CSS)     (host + domain)
                                                   │
                                                   ├─ SEO scorer (rubric, gates the build)
                                                   ├─ Schema/JSON-LD generator
                                                   ├─ Sitemap + robots + internal-link graph
                                                   ├─ Image pipeline (client > AI > stock)
                                                   └─ Form handler ──▶ Brevo (email/leads)
```

**Stack: Astro (LOCKED 2026-07-10, after deep research — see RESEARCH.md). Fallback: Hugo.**
- `getStaticPaths()` prerenders every service×city page from one template + JSON at build time, passing full JSON objects as props; `paginate()` for list pages; Content Layer API scales huge if ever needed
- Zero-JS by default → top Core Web Vitals (a ranking factor)
- `astro-seo-graph` (`<Seo>` by Yoast's founder) = title/desc/canonical/OG/Twitter/hreflang **+ JSON-LD @graph** in one component; `@astrojs/sitemap` auto-builds the sitemap
- Static output = cheap/self-hostable, no server to babysit, hard to hack
- **Fallback to Hugo** only if build time ever dominates (10k+ pages/site) — not our scale
- **Watch-out:** keep large JSON *outside* the content folder + read selectively in `getStaticPaths()` to avoid Astro's known OOM at scale

**The site-spec.json is the contract.** One file fully describes a site. Example fields:
```json
{
  "business": { "name": "", "legalName": "", "operatingModel": "licensed_operator", "phone": {}, "address": {}, "credentials": [] },
  "monetization": { "model": "owned_operator" },
  "niche": "roofing",
  "primaryCity": "Racine, WI",
  "serviceAreas": ["Racine", "Kenosha", "Mount Pleasant"],
  "services": [{ "name": "Roof Repair", "slug": "roof-repair", "description": "", "priceHint": "" }],
  "usps": ["Licensed & insured", "Free estimates", "24/7 emergency"],
  "testimonials": [],
  "brand": { "primaryColor": "", "logo": "", "tone": "trustworthy" },
  "seed": { "targetKeywords": [], "leadValue": 120, "competition": "medium" },
  "integrations": { "brevo": { "listId": "", "senderEmail": "" }, "domain": "" }
}
```

---

## 3. URL structure & page types

Local SEO lives and dies on **service × location money pages**. Structure:

| Page | URL | Purpose |
|---|---|---|
| Home | `/` | Brand + primary keyword + CTA |
| Services index | `/services/` | Hub linking all services |
| Service detail | `/services/{service}/` | Rank for `{service} {primary city}` |
| Locations index | `/locations/` | Hub linking all service areas |
| Location page | `/locations/{city}/` | Rank for `{niche} {city}` |
| **Money page** | `/{service}/{city}/` (or `/locations/{city}/{service}/`) | Rank for `{service} {city}` — the highest-intent combos |
| About | `/about/` | Trust / E-E-A-T signals |
| Contact | `/contact/` | Form + map + NAP |
| Blog | `/blog/{slug}/` | Topical authority, internal-link fuel |

**Rules:**
- Lowercase, hyphenated, trailing slash, no stop words in slugs
- Generate service×city pages **selectively** (don't spin up 500 thin doorway pages — Google penalizes them). Gate on: real service-area relevance + enough unique content per page. Niche Hunter's ranking can tell us which combos are worth a dedicated page.
- Every generated page must clear a **minimum-unique-content** threshold or it doesn't get built (anti-thin-content gate).

---

## 4. On-page SEO spec (per page)

- **One `<h1>`** per page, containing the primary keyword. Enforced by the engine.
- **`<h2>`** for each major section; `<h3>` beneath. Logical outline, keyword-aware, never keyword-stuffed.
- **Meta title**: `{Primary Keyword} | {City} | {Brand}` — 50–60 chars, templated + per-page override slot.
- **Meta description**: 140–160 chars, includes keyword + CTA. Templated + override slot.
- **Canonical URL** on every page.
- **Open Graph + Twitter Card** tags (title, description, image).
- **Image alt text** auto-generated from `{service} in {city}` + context, editable.
- **Breadcrumbs** (visible + BreadcrumbList schema).
- **Content length** floors per page type (e.g. money page ≥ 600 unique words).

### Meta title / meta description management
Central `meta.overrides.json` (or a column in the site-spec) where we can hand-set title + description per URL. Engine uses template as default, override wins when present. This is "the place to send meta titles/descriptions."

---

## 5. Structured data (Schema.org JSON-LD)

Emit per page as `<script type="application/ld+json">`:

- **Organization / LocalBusiness** (site-wide, in the layout): name, address, geo, phone, hours, priceRange, sameAs (social), logo, image. Use the specific subtype (`Plumber`, `RoofingContractor`, `HVACBusiness`, etc.) when one exists — richer eligibility for rich results.
- **Service** on service pages (serviceType, areaServed, provider).
- **FAQPage** on pages with a Q&A block (drives FAQ rich snippets).
- **BreadcrumbList** everywhere.
- **AggregateRating / Review** *only if we have real testimonials* — never fabricate reviews (against Google policy + our no-invented-data rule).

A `schema.ts` module maps site-spec → JSON-LD objects so it's generated, not hand-written, and validates against schema.org before build.

---

## 6. Internal & external linking

**Internal (automated link graph):**
- Breadcrumbs on every page
- Services index ↔ each service; Locations index ↔ each location
- Each money page links "up" to its parent service + parent city
- "Related services" and "nearby areas" blocks (auto-generated from site-spec)
- Blog posts link to the relevant service/location money pages (topical → commercial)
- Home links to top services + top cities
- Rule: **every page reachable within ≤3 clicks from home**; no orphan pages (engine checks this).

**External:**
- Outbound to authoritative sources where natural (licensing board, manufacturer, .gov code refs) — helps trust, opens in new tab, `rel` set appropriately.
- Manage the site's own citations (Google Business Profile, social) via `sameAs` in schema.
- (Off-site backlink building is a separate ops playbook, not part of the generator — noted so we don't conflate them.)

---

## 7. Sitemap & robots

- `sitemap.xml` auto-generated at build (`@astrojs/sitemap`) — every indexable page, lastmod dates, excludes noindex pages.
- `robots.txt` auto-written with sitemap reference.
- Auto-ping / submit sitemap to Google Search Console on deploy (optional step).
- `noindex` flag available per page in the spec for utility pages (thank-you, etc.).

---

## 8. SEO scoring engine + rubric (gates the build)

Every page gets scored 0–100 with a **breakdown**, and the site gets an aggregate. Below a threshold → build warns/blocks. Rubric (weights tunable):

| Check | Weight | Pass condition |
|---|---|---|
| Title present, 50–60 chars, has keyword | 10 | ✓ |
| Meta description 140–160 chars, keyword + CTA | 8 | ✓ |
| Exactly one H1, contains keyword | 10 | ✓ |
| Logical H2/H3 outline | 6 | ✓ |
| Keyword in URL slug | 6 | ✓ |
| Unique word count ≥ page-type floor | 10 | ✓ |
| Keyword density sane (not stuffed, ~0.5–2%) | 6 | ✓ |
| All images have alt text | 6 | ✓ |
| ≥ N internal links, no orphan | 8 | ✓ |
| Valid JSON-LD schema present | 10 | ✓ |
| Canonical + OG + Twitter tags | 6 | ✓ |
| Readability grade appropriate | 5 | ✓ |
| Core Web Vitals / Lighthouse ≥ 90 | 9 | ✓ (measured post-build) |

Output: a **per-page report card** (green/yellow/red per check) + site-wide roll-up. This is the "SEO scoring and rubric on every page" requirement. Store reports as JSON + a human-readable HTML dashboard.

---

## 9. Images

**Priority order (quality + legality):**
1. **Client-provided** photos (best — real trust signal). For site #1 we have content, so use theirs.
2. **AI-generated** images (e.g. generate on-brand hero/service imagery) — good enough, fully licensed, no copyright risk.
3. **Licensed stock** (Pexels/Unsplash API — free commercial license, or paid stock).

⚠️ **Facebook Marketplace scraping — do NOT do this as the plan.** Those are other people's copyrighted photos, scraping violates Facebook's ToS, and putting a stranger's photo on a business's "we did this work" site is legally and reputationally risky (and burns our no-invented-data rule — the image would imply work we can't trace). If a *client* has their own Marketplace listings, they can hand us those files directly — that's fine. The engine will support a "client image drop" folder; it will not scrape Marketplace. AI-gen + client photos cover the need.

**Image pipeline:** auto-resize/compress to WebP/AVIF, responsive `srcset`, lazy-load below the fold, auto alt text, all to protect Core Web Vitals.

---

## 10. Forms → Brevo (leads/email)

- Reusable **contact/quote form** component (name, phone, service dropdown, message).
- On submit → serverless function (Cloudflare/Netlify function) → **Brevo API**:
  - Create/update contact in a Brevo list (per-site `listId`)
  - Send transactional email to the business owner (new lead alert)
  - Optional autoresponder to the lead ("we got your request")
- **Spam protection:** honeypot field + rate limit + optional hCaptcha/Turnstile (Cloudflare Turnstile is free).
- **Fallback / alt path:** plain SMTP or Brevo SMTP if we don't want the API; config-driven so a site can point at Brevo now, another provider later.
- **Lead capture back to us:** every submission also logged (so we can measure conversion per site → feeds ROI numbers back to Niche Hunter's model). Closes the loop.
- Sticky **click-to-call** button on mobile (calls convert higher than forms for local service).

---

## 11. Design / "sites that sell"

Conversion-focused template with themeable brand colors/logo per site:
- **Hero**: headline (keyword + benefit), subhead, primary CTA (call) + secondary CTA (quote), trust badges.
- **Trust signals**: licensed/insured, years in business, reviews, service-area map.
- **Services grid** with icons.
- **Social proof**: real testimonials only.
- **Above-the-fold phone number** + sticky mobile call bar.
- **FAQ block** (doubles as FAQPage schema fuel).
- **Local proof**: service-area list, city mentions, map embed.
- Clean, fast, mobile-first. 2–3 theme presets to start; expand later.

---

## 12. Build → deploy pipeline

1. `site-spec.json` in (from Niche Hunter or hand-authored for site #1)
2. `siteforge build <spec>` → generates pages, schema, sitemap, robots, runs SEO scorer
3. SEO report gates: red checks block, yellow warn
4. Lighthouse run → confirm CWV ≥ 90
5. Deploy to Cloudflare Pages / Netlify, attach domain
6. Submit sitemap to Google Search Console
7. Connect Brevo list + owner email
8. Monitor leads → feed conversion data back to Niche Hunter

---

## 13. Build order (milestones)

- **M0 — Spec & scaffold:** finalize `site-spec.json` schema; Astro project skeleton; one hardcoded site renders. *(Site #1 content goes here.)*
- **M1 — Page engine:** all page types generate from spec; URL structure; internal-link graph; breadcrumbs.
- **M2 — SEO layer:** meta system + overrides, JSON-LD generator, sitemap, robots, canonical/OG.
- **M3 — SEO scorer:** rubric engine + per-page report card + site dashboard, wired as a build gate.
- **M4 — Images:** client-drop + AI-gen + stock pipeline; WebP/responsive/alt.
- **M5 — Forms + Brevo:** form component, serverless handler, Brevo integration, spam protection, lead logging.
- **M6 — Design polish:** conversion template + themes; sticky call bar; mobile.
- **M7 — Deploy automation:** one-command build+deploy+domain+GSC submit.
- **M8 — Niche Hunter handoff:** define the exact JSON contract so Niche Hunter's output drops straight into a spec.

**Ship target:** M0–M6 for site #1 (real, live, converting). M7–M8 make it a factory.

---

## 14. Decisions

**Locked (2026-07-10):**
- **Money-page URL pattern:** `/locations/{city}/{service}/` (nested hierarchy). Update §3 money-page row accordingly.
- **Niche Hunter handoff:** hand-author `site-spec.json` for site #1 from user-provided content; build the Niche Hunter → spec integration later at M8.
- **Repo:** new repo under `tomcat955` (e.g. `github.com/tomcat955/siteforge`). Dev is local-first (user hosts most projects locally); push engine to GitHub.

- **Framework:** **Astro** (fallback Hugo). Local-first dev. See `RESEARCH.md`.
- **Host + forms:** recommend **Cloudflare Pages + a Pages Function → Brevo API** (free, zero-JS pages, no VPS); alt = self-host on cheap VPS (Caddy) or home box via Cloudflare Tunnel. A static site needs exactly one server endpoint to send mail — that's the Function.

**Still open:**
- **AI image generation:** which generator / budget per site.
- **Domain(s):** exact-match domain per niche/city, or a brand domain?

---

## 15. Guardrails (hard rules)

- **No invented data.** No fake reviews, fake ratings, fake credentials, fake "past work" photos. Everything traces to client-provided facts or is clearly generic. (Same rule that governs our shop takeoffs.)
- **No Facebook Marketplace scraping.** Client's own files OK; scraping strangers' photos is not.
- **No thin doorway pages.** Every generated page must clear the unique-content floor or it isn't built.
- **Ship only above the SEO-score threshold.** The rubric is a gate, not a suggestion.
```
