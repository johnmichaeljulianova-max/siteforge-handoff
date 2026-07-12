import { business, absUrl, openingHoursSpec, services, niche } from './site';

const ORG_ID = absUrl('/') + '#business';

/**
 * Strip fact-provenance tags ([F-CAL-019]) out of anything that reaches a consumer —
 * INCLUDING structured data. Google reads the JSON-LD; the audit trail must not.
 */
const cite = (s: string) => (s ?? '').replace(/\s*\[F-[A-Z0-9-]+\]/g, '').replace(/\s+([.,;:])/g, '$1');

/**
 * Site-wide entity node. Rendered once in BaseLayout.
 *
 * WHY Organization AND NOT LocalBusiness (local-SEO research, 2026):
 *   - LocalBusiness REQUIRES a PostalAddress. We have no premises — emitting one would be
 *     a false claim, and Google reads JSON-LD literally. It would also make us ineligible
 *     for the rich result anyway (no address).
 *   - The map pack / business panel comes from a Google Business Profile, NOT from this
 *     markup. "LocalBusiness schema to rank locally" is folklore — we're GBP-ineligible by
 *     design, so there is nothing to claim here.
 *   - Organization has NO required properties (address optional), is the honest type for a
 *     referral service, and DOES feed a real feature: the logo/entity in the knowledge
 *     panel, with sameAs disambiguating us. Structured data is ELIGIBILITY, not a boost.
 *
 * OMIT, NEVER NULL: every property is added only when it has a real value. The `description`
 * conveys the referral model up front — Google's "who/how/why" self-assessment rewards
 * making clear who is responsible and why the site exists, so honest disclosure is an
 * E-E-A-T asset, not just legal cover.
 */
export function organizationSchema(): Record<string, any> {
  const node: Record<string, any> = {
    '@context': 'https://schema.org',
    '@type': 'Organization',
    '@id': ORG_ID,
    name: business.name,
    url: absUrl('/'),
    areaServed: { '@type': 'AdministrativeArea', name: niche.areaServed },
  };
  if (business.disclosure) node.description = business.disclosure;
  if (business.logo) node.logo = absUrl(business.logo);
  // contactPoint carries the phone (the tracking number) — the honest place for it, and
  // only when it exists. No hollow address, no empty hours, no priceRange.
  if (business.phone?.tel) {
    node.contactPoint = {
      '@type': 'ContactPoint',
      telephone: business.phone.tel,
      contactType: 'customer service',
      areaServed: niche.areaServed,
    };
  }
  if (business.email) node.email = business.email;
  if (business.sameAs?.length) node.sameAs = business.sameAs;
  return node;
}

/** Service node for a service or city page. */
export function serviceSchema(name: string, description: string, path: string): Record<string, any> {
  return {
    '@context': 'https://schema.org',
    '@type': 'Service',
    name: cite(name),
    description: cite(description),
    url: absUrl(path),
    serviceType: name,
    provider: { '@id': ORG_ID },
    areaServed: { '@type': 'AdministrativeArea', name: niche.areaServed },
  };
}

/** FAQPage node from Q/A pairs. */
export function faqSchema(items: { q: string; a: string }[]): Record<string, any> {
  return {
    '@context': 'https://schema.org',
    '@type': 'FAQPage',
    mainEntity: items.map((it) => ({
      '@type': 'Question',
      name: cite(it.q),
      acceptedAnswer: { '@type': 'Answer', text: cite(it.a) },
    })),
  };
}

/** BreadcrumbList from [{name, path}] crumbs (path null = current page, no link). */
export function breadcrumbSchema(crumbs: { name: string; path?: string }[]): Record<string, any> {
  return {
    '@context': 'https://schema.org',
    '@type': 'BreadcrumbList',
    itemListElement: crumbs.map((c, i) => ({
      '@type': 'ListItem',
      position: i + 1,
      name: c.name,
      ...(c.path ? { item: absUrl(c.path) } : {}),
    })),
  };
}
