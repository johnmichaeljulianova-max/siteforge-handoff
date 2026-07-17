import spec from '../../site-spec.json';
import { resolveReviews } from './reviews';

export const site = spec;
export const business = spec.business;
export const brand = spec.brand;
export const services = spec.services;
export const cities = spec.cities;
/** Trade vocabulary. The engine must never hardcode a niche word — read it from here. */
export const niche = spec.niche;
export const operatingModel =
  (business as any).operatingModel ??
  ((business as any).isReferralService ? 'referral_service' : 'licensed_operator');
export const isReferralService = operatingModel === 'referral_service';

/**
 * Reviews — the single fail-closed resolution, read by BOTH the Reviews component and the
 * AggregateRating schema. They MUST agree: Google's review-snippet policy requires the rating in
 * the markup to be visible on the same page, so a rating in JSON-LD with no on-page reviews earns
 * a manual action. Computing the state once means the schema cannot claim a rating the section is
 * not also showing. The rule lives in lib/reviews.ts as a pure, unit-tested function.
 */
export const reviewsState = resolveReviews((spec as any).reviews);

/**
 * Per-page hero resolution. `spec.heroImages` maps a page slug (or "_default") to its image;
 * a page with no entry falls back to "_default", then to the legacy single `spec.heroImage`.
 * This is why Drain Cleaning shows a drain and Water Heater a water heater instead of one
 * site-wide picture — and the resolved image also becomes that page's og:image. Sites with
 * only the old single `heroImage` (e.g. hvac) keep their current behavior unchanged.
 */
export function heroFor(slug: string): any {
  const map = (spec as any).heroImages;
  if (map) return map[slug] ?? map._default ?? (spec as any).heroImage ?? null;
  return (spec as any).heroImage ?? null;
}

/** Absolute URL for canonical / OG tags. */
export function absUrl(path: string): string {
  const base = `https://${business.domain}`;
  if (!path || path === '/') return base + '/';
  return base + (path.startsWith('/') ? path : '/' + path);
}

/** Human-readable opening hours for display. */
export function hoursLines(): string[] {
  return business.hours.map((h: any) => {
    const label =
      h.days.length > 1 ? `${h.days[0]}–${h.days[h.days.length - 1]}` : h.days[0];
    return h.closed ? `${label}: Closed` : `${label}: ${to12(h.open)} – ${to12(h.close)}`;
  });
}

/** schema.org openingHoursSpecification objects. */
export function openingHoursSpec() {
  return business.hours
    .filter((h: any) => !h.closed)
    .map((h: any) => ({
      '@type': 'OpeningHoursSpecification',
      dayOfWeek: h.days,
      opens: h.open,
      closes: h.close,
    }));
}

function to12(t: string): string {
  const [hStr, m] = t.split(':');
  let h = parseInt(hStr, 10);
  const ap = h >= 12 ? 'PM' : 'AM';
  h = h % 12 || 12;
  return m === '00' ? `${h} ${ap}` : `${h}:${m} ${ap}`;
}
