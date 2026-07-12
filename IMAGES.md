# Images — the rule, and why

## Scraping is off the table

Images in Google Images, on competitor sites, and on marketplaces are **copyrighted**.
Facebook Marketplace and Craigslist are **separately banned by Service Direct** as sources.
Copyright liability reaches the **publisher** — us. There is no version of scraping that is safe.

## Most stock photography is also off the table, and this is the harder rule

We have **no technicians, no trucks, and no completed jobs.**

A licensed stock photo of a smiling tech kneeling at a condenser, placed on our page,
**is a fabricated credential.** It makes a claim — *"this is our work, these are our people"* —
that is false. **The licence makes the PHOTO legal. It does not make the CLAIM true.**

FTC 16 CFR Part 465 prices a fabricated credential at up to **$53,088 per violation**, and the
liability reaches the site builder. Service Direct's ToS independently forbids "implying we ARE
the contractor if we aren't."

> **NEVER a person presented as our staff. NEVER a job presented as our work.**

## What we use instead: the fact ledger, drawn

`tools/images.py` generates SVG charts from the same cited facts the prose is built on.

| chart | source | what it does |
|---|---|---|
| **Housing age by area** | US Census ACS 2023 (B25035) | Shows the reader where *their* town sits against ENERGY STAR's 10-year replace line. Paradise 39 yrs → Enterprise 20 yrs. |
| **Cooling load** | NOAA 1991–2020 Normals | 78 squares, one per 100°F day. The whole urgency argument, drawn. |

These are:

- **True and cited** — every number traces to a ledger fact; captions and alt text go through the same grounding oracle as body copy
- **Unique per site** — no competitor on that SERP has a chart of their own city's housing age
- **Genuinely useful** — they answer the repair-or-replace question the visitor actually came with
- **Zero legal risk** — we made them from public data
- **Fast** — 3–7 KB of SVG. Core Web Vitals is a ranking factor we are trying to win, and a hero JPEG would cost us more than the photo is worth
- **Automatic at scale** — they regenerate for all 100 sites from data we already hold

## The template must not lie either

The prose oracle **cannot read `.astro` files.** Four contractor claims shipped straight past
every content check because they lived in components:

- `"Our HVAC Services in Las Vegas"` (index)
- `"Areas We Serve"` / `"Nearby Communities We Serve"` (`[slug]`)
- `"We serve homeowners throughout... we regularly work across..."` (Blocks)
- and a **developer note rendering to real visitors** on every page: *"[ Image slot ] No client photo supplied — real project photo goes here."*

**Grounding has to cover the TEMPLATE, not just the AI's prose.** `tools/images.py` is checked
by the oracle; the components are now checked by a regex scan of the rendered HTML in CI.
