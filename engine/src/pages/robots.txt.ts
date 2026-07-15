import type { APIRoute } from 'astro';
import { absUrl } from '../lib/site';

/**
 * robots.txt — generated per-site from the shared engine so EVERY site ships a correct one
 * (two sites had none) instead of a hand-placed static file that drifts. Allows all crawlers
 * and points them at this site's sitemap index (the honest way to get every money + guide
 * page discovered). The sitemap URL is absolute and derived from the spec's own domain.
 */
export const GET: APIRoute = () =>
  new Response(
    `User-agent: *\nAllow: /\n\nSitemap: ${absUrl('/sitemap-index.xml')}\n`,
    { headers: { 'Content-Type': 'text/plain; charset=utf-8' } },
  );
