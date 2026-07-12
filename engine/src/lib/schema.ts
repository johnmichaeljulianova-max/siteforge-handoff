import { business, absUrl, openingHoursSpec, services, niche } from './site';

const ORG_ID = absUrl('/') + '#business';

/**
 * Strip fact-provenance tags ([F-CAL-019]) out of anything that reaches a consumer —
 * INCLUDING structured data. Google reads the JSON-LD; the audit trail must not.
 */
const cite = (s: string) => (s ?? '').replace(/\s*\[F-[A-Z0-9-]+\]/g, '').replace(/\s+([.,;:])/g, '$1');

/**
 * Site-wide business node. Rendered once in BaseLayout.
 *
 * OMIT, NEVER NULL. Every property is added only when it has a real value. Emitting
 * `telephone: null`, `priceRange: null`, `foundingDate: null`, an empty
 * openingHoursSpecification, or a PostalAddress full of empty strings is a structured-data
 * quality smell — and for a business we have DELIBERATELY said has no premises, a
 * street-less address is a contradiction. So we assert only what is true: the name, the
 * URL, the area we serve, and the services offered. The address block is included only
 * when a real street exists (it never will for a service-area referral business, which is
 * the honest state). This mirrors the existing email/geo/sameAs conditional pattern.
 */
export function localBusinessSchema(): Record<string, any> {
  const node: Record<string, any> = {
    '@context': 'https://schema.org',
    '@type': business.legalType || 'LocalBusiness',
    '@id': ORG_ID,
    name: business.name,
    url: absUrl('/'),
    areaServed: { '@type': 'AdministrativeArea', name: niche.areaServed },
    makesOffer: services.map((s: any) => ({
      '@type': 'Offer',
      itemOffered: { '@type': 'Service', name: s.name },
    })),
  };
  // scalars — only when real
  if (business.phone?.tel) node.telephone = business.phone.tel;
  if (business.priceRange) node.priceRange = business.priceRange;
  if (business.founded) node.foundingDate = business.founded;
  if (business.email) node.email = business.email;
  const hours = openingHoursSpec();
  if (hours?.length) node.openingHoursSpecification = hours;
  // address — ONLY if there is a real street. A service-area business with no premises
  // asserts areaServed (above), not a hollow PostalAddress.
  if (business.address?.street) {
    node.address = {
      '@type': 'PostalAddress',
      streetAddress: business.address.street,
      addressLocality: business.address.city,
      addressRegion: business.address.state,
      addressCountry: business.address.country,
    };
    if (business.address.zip) node.address.postalCode = business.address.zip;
  }
  if (business.geo?.lat && business.geo?.lng) {
    node.geo = { '@type': 'GeoCoordinates', latitude: business.geo.lat, longitude: business.geo.lng };
  }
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
