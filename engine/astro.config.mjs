// @ts-check
import { defineConfig } from 'astro/config';
import sitemap from '@astrojs/sitemap';
import { readFileSync, readdirSync } from 'node:fs';
import site from './site-spec.json' with { type: 'json' };

// Site URL drives canonical links, sitemap, and OG absolute URLs.
const DOMAIN = `https://${site.business.domain}`;
const abs = (u) => (u?.startsWith('http') ? u : DOMAIN + u);

/**
 * Per-URL IMAGE map for the sitemap's image extension — the honest way to get our unique
 * equipment/scene photos into Google Images (a real secondary channel; a competitor on the
 * SERP does not have a chart of THIS city's Census data or these photos). Built at config
 * time from the content the assemble step already laid into src/content/pages, plus the
 * per-page hero from spec.heroImages. Charts are SVG (Google Images ignores SVG), so only
 * raster photos are listed.
 */
function buildImageMap() {
  const dir = new URL('./src/content/pages/', import.meta.url);
  const heroes = site.heroImages || (site.heroImage ? { _default: site.heroImage } : {});
  const raster = (u) => /\.(webp|png|jpe?g)$/i.test(u || '');
  const map = {};
  let files = [];
  try { files = readdirSync(dir).filter((f) => f.endsWith('.json')); } catch { return map; }
  for (const f of files) {
    const slug = f.replace(/\.json$/, '');
    let pg;
    try { pg = JSON.parse(readFileSync(new URL(f, dir), 'utf-8')); } catch { continue; }
    const path = slug === 'index' ? '/' : `/${slug}`;
    const imgs = [];
    const hero = heroes[slug] || heroes._default || site.heroImage;
    if (hero?.src && raster(hero.src)) imgs.push({ url: abs(hero.src), title: hero.alt });
    for (const b of pg.blocks || [])
      for (const it of b.items || [])
        if (it.type === 'figure' && raster(it.src)) imgs.push({ url: abs(it.src), title: it.alt });
    if (imgs.length) map[path] = imgs;
  }
  return map;
}
const IMG_MAP = buildImageMap();

export default defineConfig({
  site: DOMAIN,
  trailingSlash: 'ignore',
  build: { format: 'directory' },
  integrations: [
    sitemap({
      // Utility pages (thank-you, etc.) get noindex and are excluded here.
      filter: (page) => !page.includes('/thank-you'),
      // Attach each page's raster images so Google Images can discover them.
      serialize(item) {
        const path = new URL(item.url).pathname.replace(/\/+$/, '') || '/';
        const imgs = IMG_MAP[path];
        if (imgs?.length) item.img = imgs;
        return item;
      },
    }),
  ],
});
