import { business, absUrl, openingHoursSpec, services, niche, reviewsState } from './site';

const ORG_ID = absUrl('/') + '#business';

/**
 * Strip fact-provenance tags ([F-CAL-019]) out of anything that reaches a consumer —
 * INCLUDING structured data. Google reads the JSON-LD; the audit trail must not.
 */
const cite = (s: string) => (s ?? '').replace(/\s*\[F-[A-Z0-9-]+\]/g, '').replace(/\s+([.,;:])/g, '$1');

/**
 * Site-wide entity node.
 *
 * A truthful public, customer-facing location may emit the most specific LocalBusiness
 * subtype. Referral brands and service-area operators without a public street address emit
 * Organization instead; the engine never invents or exposes an address to chase a rich result.
 * Google Business Profile eligibility remains a separate real-world-location decision.
 */
export function businessSchema(): Record<string, any> {
  const model = (business as any).operatingModel ??
    ((business as any).isReferralService ? 'referral_service' : 'licensed_operator');
  const address = (business as any).address ?? {};
  const publicLocation = model !== 'referral_service' && Boolean(address.street) &&
    (business as any).addressVisibility === 'public' &&
    (business as any).receivesCustomers === true;
  const node: Record<string, any> = {
    '@context': 'https://schema.org',
    '@type': publicLocation
      ? ((business as any).schemaType || (business as any).legalType || 'LocalBusiness')
      : 'Organization',
    '@id': ORG_ID,
    name: business.name,
    url: absUrl('/'),
    areaServed: { '@type': 'AdministrativeArea', name: niche.areaServed },
  };
  if ((business as any).disclosure) node.description = (business as any).disclosure;
  if ((business as any).logo) node.logo = absUrl((business as any).logo);
  if (publicLocation) {
    node.address = {
      '@type': 'PostalAddress',
      streetAddress: address.street,
      addressLocality: address.city,
      addressRegion: address.state,
      postalCode: address.zip,
      addressCountry: address.country || 'US',
    };
    const hours = openingHoursSpec();
    if (hours.length) node.openingHoursSpecification = hours;
  }
  if (business.phone?.tel) {
    if (publicLocation) node.telephone = business.phone.tel;
    else node.contactPoint = {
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

export const organizationSchema = businessSchema;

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

/**
 * AggregateRating for the business entity — the markup behind the gold review stars in search.
 *
 * FAIL CLOSED, and DELIBERATELY the caller's job to place: it returns a node ONLY when the reviews
 * are verifiable (public url + numeric rating + count) AND at least one fully-attributed review is
 * actually on the page — i.e. exactly when the Reviews section renders its badge. It is keyed to
 * the business @id, so Google merges the rating onto the LocalBusiness/Organization node rather
 * than emitting a second entity.
 *
 * The caller MUST only push this on pages where <Reviews /> is mounted. Google requires the rated
 * entity's reviews to be visible on the same page as the markup; emit it site-wide (e.g. on the
 * about page, which shows no reviews) and the whole site risks a manual action. Returns null when
 * there is nothing honest to claim.
 */
export function reviewsSchema(): Record<string, any> | null {
  const s = reviewsState;
  if (!s.verifiable || !s.showable) return null;
  return {
    '@context': 'https://schema.org',
    '@id': ORG_ID,
    aggregateRating: {
      '@type': 'AggregateRating',
      ratingValue: s.rating,
      reviewCount: s.count,
      bestRating: 5,
      worstRating: 1,
    },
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
