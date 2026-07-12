# The Board — where we build

**Run date:** 2026-07-11 · **Cost:** $0.32 · **Markets scored:** 500

Reproduce: `python scout/cityhunt.py` (results cached; a re-run is ~$0)

## The funnel

The three gates have wildly different prices, so we order them by cost and let the cheap ones do the killing.

| gate | survivors | cost | what it does |
|---|---|---|---|
| — | 57,186 | — | every (city × trade) Service Direct has an advertiser in |
| **1. BUYER** | **2,918** | **free** | ≥3 zips with a live advertiser, ≥$15/call. *No buyer = $0 at any ranking.* |
| **2. VOLUME** | **755** | $0.45 | ≥300 searches/mo. ~1,000 keywords per $0.09 call. |
| **3. WINNABLE** | **500 scored** | $0.32 | real SERP + free OpenPageRank authority on every page-1 slot |

Sweeping all 57,186 SERPs would have cost **$114** and taken days.

## 🏆 Build first: Las Vegas HVAC

| | | provenance |
|---|---|---|
| search volume | **6,600/mo** | MEASURED — DataForSEO |
| P(rank) | **40%** | MEASURED — real SERP, 100% authority coverage |
| payout | **$69/call** | SOURCED — SD advertiser CPL × 0.43 floor, 75 zips |
| billable rate | 60% | SOURCED — Service Direct, *"roughly 60% convert into monetizable calls"* |
| billable calls | **13.2/mo** | derived |
| revenue | **$908/mo** | **42x over 24 months** |

The only market that is high-payout **and** high-volume **and** winnable **and** steady.

**The Phoenix paradox it explains:** same desert, same trade — Vegas HVAC pays **$69/call**, Phoenix HVAC pays **$11** and didn't clear the buyer gate. Every AC contractor in the valley competes in Phoenix, so nobody has to bid up. Vegas has the same heat and a third of the contractors. **Volume and payout run inversely** — only the demand-side data shows it.

## Steady earners (5+ billable calls/mo)

| # | city | trade | vol/mo | $/call | P(rank) | calls/mo | $/mo | ROI |
|---|---|---|---|---|---|---|---|---|
| 1 | Las Vegas, NV | hvac | 6,600 | $69 | 40% | 13.2 | **$908** | 42x |
| 2 | Las Vegas, NV | plumbing | 4,400 | $47 | 53% | 11.5 | **$544** | 24x |
| 3 | San Francisco, CA | plumbing | 4,400 | $43 | 53% | 11.5 | **$494** | 22x |
| 4 | Raleigh, NC | locksmith | 5,400 | $17 | 80% | 21.3 | **$367** | 16x |
| 5 | Phoenix, AZ | pest | 5,400 | $41 | 32% | 8.6 | **$351** | 15x |
| 6 | Las Vegas, NV | pest | 8,100 | $17 | 47% | 18.7 | **$321** | 14x |
| 7 | Los Angeles, CA | garage door | 2,400 | $43 | 58% | 6.9 | **$299** | 13x |
| 8 | Mesa, AZ | plumbing | 2,400 | $43 | 54% | 6.4 | **$275** | 12x |
| 9 | Dallas, TX | locksmith | 5,400 | $15 | 66% | 17.7 | **$274** | 12x |
| 10 | Jacksonville, FL | plumbing | 3,600 | $43 | 33% | 5.9 | **$254** | 11x |
| 11 | San Diego, CA | plumbing | 6,600 | $41 | 18% | 5.7 | **$235** | 10x |
| 12 | Miami, FL | locksmith | 5,400 | $15 | 57% | 15.2 | **$229** | 10x |
| 13 | Phoenix, AZ | garage door | 2,400 | $28 | 58% | 6.9 | **$193** | 8x |
| 14 | Houston, TX | pest | 5,400 | $17 | 41% | 11.1 | **$190** | 8x |
| 15 | Orlando, FL | garage door | 1,900 | $34 | 58% | 5.5 | **$188** | 8x |
| 16 | Columbus, IN | pest | 2,900 | $17 | 67% | 9.7 | **$166** | 7x |
| 17 | San Antonio, TX | pest | 4,400 | $17 | 44% | 9.5 | **$163** | 7x |
| 18 | New York, NY | pest | 4,400 | $17 | 44% | 9.5 | **$163** | 7x |
| 19 | Los Angeles, CA | plumbing | 5,400 | $17 | 31% | 8.3 | **$143** | 6x |
| 20 | Tucson, AZ | plumbing | 2,400 | $28 | 42% | 5.0 | **$141** | 6x |

## High-ticket but THIN (<5 calls/mo — a quiet month is $0)

Higher expected value, far higher variance. **Not** where site #1 goes: at ~2 calls/mo it takes over a year to learn whether our CTR assumptions are right.

| city | trade | $/call | calls/mo | $/mo |
|---|---|---|---|---|
| San Diego, CA | water damage | $796 | 2.1 | $1,643 |
| Atlanta, GA | water damage | $430 | 2.1 | $889 |
| Los Angeles, CA | water damage | $817 | 0.7 | $587 |
| Dallas, TX | water damage | $387 | 1.5 | $565 |
| Denver, CO | water damage | $645 | 0.8 | $492 |
| Seattle, WA | water damage | $559 | 0.9 | $490 |
| Frisco, TX | water damage | $387 | 1.1 | $433 |
| Glendale, AZ | water damage | $516 | 0.8 | $403 |

## What is still ASSUMED

Two numbers in every row above are guesses, and they span an **8.6x** range end to end:

- **CTR at position 1–3: 15%** (pessimistic). Our own research refuted every published CTR table.
- **visitor → call: 10%.**
- *(Map-pack haircut 0.55 — we are GBP-ineligible by choice, so we are locked out of the top block on every one of these SERPs.)*

**Nothing collapses these except a live site.** That is site #1's real job — Las Vegas HVAC produces ~13 calls/mo, so we get a real sample in **under two months**, and then all 500 of these markets re-price for free.

## The one thing to confirm with Service Direct

The **$69/call is DERIVED**, not quoted: their advertiser CPL (median $160 across 75 Vegas zips) × the 0.43 spread we solved from their own two published plumbing numbers. Ask the rep directly:

> *"What does a Las Vegas HVAC call actually pay a publisher, and do you accept organic SEO traffic from a site I own?"*

If the real number is $35 instead of $69, Vegas HVAC still earns ~$460/mo and still wins. **The pick is robust to that.**
