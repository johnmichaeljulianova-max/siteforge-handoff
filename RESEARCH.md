# SiteForge — Framework & Hosting Research (2026-07-10)

Deep-research run: 6 angles, 26 sources fetched, 111 claims extracted, 25 adversarially verified (23 confirmed, 2 refuted). Full task output archived in the session tasks dir.

## Verdict

**Primary stack: Astro. Fallback: Hugo.**

For *our* scale — dozens of local-service sites, a few hundred pages each (service×city money pages) — **Astro wins decisively.** Hugo's one real advantage is raw build speed, which only matters at **tens of thousands** of pages. We're nowhere near that per site.

## Why Astro (confirmed, high confidence)

1. **Data-driven generation is native.** `getStaticPaths()` prerenders every service×city page from one template at build time, and passes **full JSON objects** (not just strings) as props to each page. `paginate()` handles list pages. Astro 5's **Content Layer API** loads data from any source with type safety and is explicitly built to scale to tens/hundreds of thousands of pages.
2. **Zero-JS static output = top Core Web Vitals.** Ships no JavaScript by default; islands hydrate only interactive bits. (Note: all three — Astro/Hugo/11ty — emit equivalent zero-JS HTML, so **SEO comes down to template quality, not framework.** Astro just gives us the best authoring model for it.)
3. **SEO/schema is a solved component.** `astro-seo-graph` (MIT, by Joost de Valk — founder of Yoast SEO) is a single `<Seo>` head component covering title, meta description, canonical, Open Graph, Twitter card, hreflang, **and JSON-LD @graph structured data.** `@astrojs/sitemap` auto-builds the sitemap. Exactly our on-page-SEO requirements, off the shelf.

## The one real caveat (confirmed)

Astro build speed is fine but **not free at scale**: ~14,000 pages from JSON took ~3m50s on an M1 (halvable with parallel instances). Content Collections can **OOM** ("JS heap out of memory") if a huge JSON sits in the content folder — fix is to keep large data **outside** the content folder and read it selectively in `getStaticPaths()`, and/or use the Content Layer API. **Not a concern at our per-site scale;** only matters if we ever regenerate all sites in one giant build. If build time ever dominates → switch to Hugo (10k pages in <10s).

**Refuted / discounted:** the "1,000-page: Hugo 5s / 11ty 30s / Astro 45s / Next 90s" table (0-3, circular AI-blog numbers) and the "91k-page Astro Lighthouse 92" figure (self-cited). Directional "Hugo >> Astro on speed" holds; exact seconds don't.

## Hosting / forms (local-first)

Dev is **local-first** (native `astro dev`, build to static `dist/`). For the live sites we have two clean paths:

- **Cloudflare Pages** — free tier, unlimited bandwidth, global CDN, and its **Static Forms Plugin**: a form tagged `data-static-form-name` is intercepted by a Pages Function (`onRequest` → `respondWith({formData, name})`) that can forward to Brevo or store in KV. Cheapest, least ops.
- **Self-host on a cheap VPS** (€3–5/mo Netcup/Linode) with **Caddy** (auto-HTTPS) or a home box behind a **Cloudflare Tunnel** (no open ports). Deploy = `build → scp dist/ → done`.

**Forms reality:** a pure static site can't send email itself — it needs *one* server endpoint. Options, cheapest first:
1. Cloudflare Pages Function → **Brevo transactional API** (`POST api.brevo.com/v3/smtp/email`) + add contact to a Brevo list. (Verified pattern exists.)
2. Tiny always-on endpoint on our VPS that calls Brevo.
3. Brevo's own hosted form embed (least control, keeps us fully static).

Recommend **#1** (Cloudflare Pages + Function → Brevo): keeps pages zero-JS, no VPS to babysit, free, and matches the Brevo requirement directly.

## Open follow-ups (from the report)

- Concrete Astro→Hugo break-even page count for multi-site regen (not established; irrelevant until we batch-build many sites).
- Brevo deliverability/cost specifics vs Cloudflare KV (only the Cloudflare serverless path was verified in detail).
- Re-verify Astro build benchmarks against the current release before any big batch build (framework moves fast).
