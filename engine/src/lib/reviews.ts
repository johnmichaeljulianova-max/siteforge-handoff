/**
 * REVIEWS resolution — the ONE fail-closed gate, as a PURE function so it can be unit-tested
 * without a build. site.ts binds it to the live spec; engine/tools/reviews-audit.mjs exercises it.
 *
 * Read engine/src/components/Reviews.astro for the legal rationale (FTC 16 CFR 465). The rule here
 * is: show nothing you cannot stand behind. A review shown in a STAR grid MUST carry a real star
 * rating — otherwise the card would render invented stars, which is the exact misrepresentation the
 * whole component exists to refuse. So author + text + source + a NUMERIC rating are all required.
 */
export interface ReviewItem {
  author: string;
  text: string;
  source: string;
  rating: number;
  date?: string;
}

export interface ReviewsState {
  url: string | null;
  platform: string | null;
  rating: number | null;
  count: number | null;
  items: ReviewItem[];
  /** aggregate badge + AggregateRating allowed: a public url + numeric aggregate rating + count */
  verifiable: boolean;
  /** the section renders at all: at least one fully-attributed, rated review survived */
  showable: boolean;
}

export function resolveReviews(r: any): ReviewsState {
  const rawItems: any[] = Array.isArray(r?.items) ? r.items : [];
  const items: ReviewItem[] = rawItems.filter(
    (x) => x && x.author && x.text && x.source && typeof x.rating === 'number',
  );
  const rating = typeof r?.rating === 'number' ? r.rating : null;
  const count = typeof r?.count === 'number' ? r.count : null;
  const verifiable = Boolean(r?.url && rating !== null && count !== null);
  return {
    url: r?.url ?? null,
    platform: r?.platform ?? null,
    rating,
    count,
    items,
    verifiable,
    showable: items.length > 0,
  };
}

/** The AggregateRating JSON-LD node, keyed to the business @id — or null when there is nothing
 *  honest and verifiable to claim. Kept here so the schema and the component share one rule. */
export function aggregateRatingNode(state: ReviewsState, orgId: string): Record<string, any> | null {
  if (!state.verifiable || !state.showable) return null;
  return {
    '@context': 'https://schema.org',
    '@id': orgId,
    aggregateRating: {
      '@type': 'AggregateRating',
      ratingValue: state.rating,
      reviewCount: state.count,
      bestRating: 5,
      worstRating: 1,
    },
  };
}
