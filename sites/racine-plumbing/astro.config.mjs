// @ts-check
import { defineConfig } from 'astro/config';
import sitemap from '@astrojs/sitemap';
import site from './site-spec.json' with { type: 'json' };

// Site URL drives canonical links, sitemap, and OG absolute URLs.
export default defineConfig({
  site: `https://${site.business.domain}`,
  trailingSlash: 'ignore',
  build: { format: 'directory' },
  integrations: [
    sitemap({
      // Utility pages (thank-you, etc.) get noindex and are excluded here.
      filter: (page) => !page.includes('/thank-you'),
    }),
  ],
});
