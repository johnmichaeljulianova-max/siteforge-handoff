import { business, absUrl, openingHoursSpec, services, niche } from './site';

const ORG_ID = absUrl('/') + '#business';

/**
 * Strip fact-provenance tags ([F-CAL-019]) out of anything that reaches a consumer —
 * INCLUDING structured data. Google reads the JSON-LD; the audit trail must not.
 */
const cite = (s: string) => (s ?? '').replace(/\s*\[F-[A-Z0-9-]+\]/g, '').replace(/\s+([.,;:])/g, '$1');

/** Site-wide LocalBusiness node. Rendered once in BaseLayout. */
export function localBusinessSchema(): Record<string, any> {
  const node: Record<string, any> = {
    '@context': 'https://schema.org',
    '@type': business.legalType || 'LocalBusiness',
    '@id': ORG_ID,
    name: business.name,
    url: absUrl('/'),
    telephone: business.phone.tel,
    priceRange: business.priceRange,
    foundingDate: business.founded,
    areaServed: { '@type': 'AdministrativeArea', name: niche.areaServed },
    address: {
      '@type': 'PostalAddress',
      addressLocality: business.address.city,
      addressRegion: business.address.state,
      postalCode: business.address.zip,
      addressCountry: business.address.country,
    },
    openingHoursSpecification: openingHoursSpec(),
    makesOffer: services.map((s: any) => ({
      '@type': 'Offer',
      itemOffered: { '@type': 'Service', name: s.name },
    })),
  };
  if (business.email) node.email = business.email;
  if (business.address.street) node.address.streetAddress = business.address.street;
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
