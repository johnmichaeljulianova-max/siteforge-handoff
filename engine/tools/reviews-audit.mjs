/**
 * REVIEWS AUDIT — unit tests for the fail-closed reviews gate (lib/reviews.ts).
 *
 * The reviews section is the one place a lead-gen site is most tempted to lie, and fake
 * testimonials are illegal (FTC 16 CFR 465). This asserts the gate REFUSES everything it should:
 * no data, missing attribution, a missing star rating, an unverifiable aggregate. Run by the
 * Python suite (test_reviews_gate_fails_closed) so a future edit that loosens it fails CI.
 *
 *     node --experimental-strip-types engine/tools/reviews-audit.mjs
 */
import { resolveReviews, aggregateRatingNode } from '../src/lib/reviews.ts';

let failed = 0;
const ok = (cond, msg) => { if (!cond) { console.error('  FAIL:', msg); failed++; } };

const ORG = 'https://x.example/#business';
const good = { author: 'Dana R.', text: 'Fast and fair.', source: 'Google', rating: 5 };

// 1. no data at all -> nothing renders, nothing is claimed
let s = resolveReviews(undefined);
ok(!s.showable && !s.verifiable && s.items.length === 0, 'no reviews -> not showable, not verifiable');
ok(aggregateRatingNode(s, ORG) === null, 'no reviews -> no AggregateRating');

// 2. items missing attribution are dropped
s = resolveReviews({ items: [
  { text: 'x', source: 'Google', rating: 5 },          // no author
  { author: 'A', source: 'Google', rating: 5 },        // no text
  { author: 'A', text: 'x', rating: 5 },               // no source
  good,
] });
ok(s.items.length === 1 && s.items[0].author === 'Dana R.', 'drops items missing author/text/source');

// 3. THE FIX: an item with no numeric rating is dropped, never shown as an invented 5 stars
s = resolveReviews({ items: [ { author: 'A', text: 'x', source: 'Google' }, good ] });
ok(s.items.length === 1, 'drops an item with no numeric rating (no fabricated stars)');
s = resolveReviews({ items: [ { author: 'A', text: 'x', source: 'Google', rating: '5' }, good ] });
ok(s.items.length === 1, 'a string rating is not a numeric rating -> dropped');

// 4. aggregate badge/schema needs a public url + numeric rating + numeric count
s = resolveReviews({ items: [good], rating: 4.8, count: 63 });      // no url
ok(s.showable && !s.verifiable, 'no url -> showable but NOT verifiable');
ok(aggregateRatingNode(s, ORG) === null, 'no url -> no AggregateRating even with rating+count');
s = resolveReviews({ items: [good], url: 'https://g.co/x', rating: 4.8 });  // no count
ok(!s.verifiable, 'no count -> not verifiable');

// 5. fully valid -> section shows AND a correct AggregateRating is emitted, keyed to the org
s = resolveReviews({ url: 'https://g.co/x', platform: 'Google', rating: 4.8, count: 63, items: [good] });
ok(s.showable && s.verifiable, 'valid -> showable and verifiable');
const node = aggregateRatingNode(s, ORG);
ok(node && node['@id'] === ORG, 'AggregateRating keyed to the business @id');
ok(node && node.aggregateRating.ratingValue === 4.8 && node.aggregateRating.reviewCount === 63,
   'AggregateRating carries the real rating and count');

// 6. verifiable but zero showable items -> still nothing (no orphan badge/schema)
s = resolveReviews({ url: 'https://g.co/x', rating: 4.8, count: 63, items: [] });
ok(!s.showable, 'aggregate without any valid item -> not showable');
ok(aggregateRatingNode(s, ORG) === null, 'aggregate without any valid item -> no AggregateRating');

if (failed) { console.error(`reviews-audit: ${failed} assertion(s) FAILED`); process.exit(1); }
console.log('reviews-audit: all assertions pass');
