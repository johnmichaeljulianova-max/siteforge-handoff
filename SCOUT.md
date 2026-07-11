# The Scout (Niche Hunter v2) — Design

**Date:** 2026-07-11
**Replaces:** the scoring core of `Ptcd/niche-hunter` (diagnosis in [[NICHE_HUNTER]])
**Job:** answer one question, honestly — **"Should we build a site for this niche in this city?"**

---

## 1. Seven principles (each one is a fix for a real bug we found)

1. **SERP-FIRST.** The search results page is **ground truth.** Volume is an estimate (Ahrefs' own docs: *"always an estimation"*, ~60% accurate). Competition metrics are *derived*. **We found the "0 competitors" bug by looking at the actual SERP — so the scout looks at the actual SERP.**

2. **DECISIONS, NOT SCORES.** `difficulty: 0.42` is mush. It hid Home Depot behind a plausible-looking average. Output a **verdict with a reason a human can verify.**

3. **GATES, NOT WEIGHTS.** A composite score lets a fatal flaw be averaged away by good numbers elsewhere. **Four hard gates. All must pass. Any failure is fatal and named.**

4. **FAIL CLOSED.** Unknown → NO-GO. (Same rule as the content engine: an empty slot is safe, a plausible one is a liability.)

5. **EXPLAIN EVERY VERDICT.** *"3 national brands + 2 aggregators on page 1"* beats *"difficulty 0.42"* — because a human can check the first one and can't check the second.

6. **CHEAP FIRST, PAID SECOND.** Free heuristics catch the killer cases (a brand list would have caught Home Depot on day one). Only spend API money on the genuinely ambiguous ones.

7. **THE FOURTH GATE IS OURS ALONE.** *Can we even say anything TRUE and USEFUL about this service in this town?* Nobody else asks this. It falls straight out of the Fact Ledger, and it's the moat — checked **before** we build, not after.

---

## 2. The four gates

Every opportunity must clear **all four**. Any failure = NO-GO, with the reason named.

### 🚪 GATE 1 — BUYER  *(is there anyone to sell the call to?)*
Service Direct must have a **buyer for this service in this geo**.
**No buyer → the call earns $0 no matter how well we rank.** Cheapest gate; run it first.

### 🚪 GATE 2 — WINNABLE  *(can a brand-new, zero-link site take an organic slot?)*
**THE GATE COLIN'S TOOL DIDN'T HAVE.** Not a difficulty score — a **binary**:

> Per our research: in a genuinely weak SERP, links don't matter and **on-page alone wins**. In a strong SERP, links are the binding constraint — **and we have zero.** So this is not a gradient. It's a door: open or shut.

Fetch page one. Classify every organic result:

| Class | Signal | Beatable by a new linkless site? |
|---|---|---|
| **NATIONAL BRAND** | on the brand list (homedepot, lowes, andersen, renewalbyandersen, championwindow…) | ❌ **No** |
| **AGGREGATOR** | yelp, angi, thumbtack, ecowatch, homeadvisor | ❌ No |
| **ESTABLISHED LOCAL** | high referring domains / old domain / deep site | ⚠️ Hard |
| **THIN / EMD / LEAD-GEN** | template city page, exact-match domain, shallow | ✅ **Yes — this is who we beat** |

Also measure **how much organic real estate even exists**: map pack? AI Overview? ads? *(SERP layout swings same-position CTR by 3.4× — an organic #1 under a map pack is worth far less than any benchmark table promises.)*

**Output:** `beatableSlots` — how many of page one we could realistically take.
**GATE: `beatableSlots >= 2`.** Fewer than that and we're fighting for scraps.

### 🚪 GATE 3 — VALUABLE  *(does the money work?)*
**Not raw volume.** Expected value:
```
EV = volume × CTR(achievable rank, SERP layout) × visitor→call × billable-rate × payout
```
- **CPC is the value proxy** — advertisers measure lead value the volume tool can't see. An $87 CPC says more than a volume number.
- **Volume is an estimate with a wide error bar. Treat it as such.** "Zero volume" in a tool ≠ zero searches; long-tail is exactly what gets rounded to zero.
- Known: payout (~$40/call), billable rate (~60%). Benchmark: 10–15% visitor→call (Service Direct's own).
- **GATE: EV clears the cost of a page that carries genuine value.**

### 🚪 GATE 4 — TRUTHFUL  *(can we make a page worth reading?)* ← **nobody else has this**
Before building, ask: **is there enough local truth here to say anything real?**
- Does the town have a distinct **water/sewer utility**? Its own **permit rules**? Distinct **housing stock**? Municipal quirks?
- Probe: Census (ACS), the village website, the utility, the county.

**If a town has nothing distinctive, the page WILL be a doorway page** — and by [[CONTENT_ENGINE]] and Google's own policy, we shouldn't build it at any volume.

> **This gate is the moat.** It's also the honest business rule restated: *if we can't say anything true and useful about this service in this town, we don't build the page.*

**GATE: ≥ N verifiable, town-specific facts obtainable.**

---

## 3. The output — a verdict, not a number

```json
{
  "niche": "drain cleaning", "city": "Sturtevant, WI",
  "verdict": "GO",
  "gates": {
    "buyer":    { "pass": true,  "why": "SD buyer active for plumbing / Racine County" },
    "winnable": { "pass": true,  "why": "Page 1: 1 aggregator (Yelp), 0 national brands, 5 thin local pages. No map pack.",
                  "beatableSlots": 5 },
    "valuable": { "pass": true,  "why": "vol 90 x CTR 0.18 x conv 0.12 x billable 0.6 x $40 = $46/mo", "ev": 46 },
    "truthful": { "pass": true,  "why": "27 verifiable town facts: own sewer utility, water-heater permit rule, SAFEbuilt inspections, 1979 median build",
                  "factCount": 27 }
  }
}
```
And when it's a NO-GO, it says **why** — checkably:
```json
{ "verdict": "NO-GO",
  "gates": { "winnable": { "pass": false,
     "why": "Page 1 contains 3 national brands (homedepot, renewalbyandersen, championwindow) and 2 aggregators (yelp, ecowatch). A zero-link domain cannot displace these.",
     "beatableSlots": 1 } } }
```
**That is a sentence you can go and check with your own eyes.** `difficulty: 0.42` is not.

---

## 4. Architecture

```
  SERP fetch  ──▶  classify competitors  ──▶  GATE 2 (winnable)
  SD buyers   ──────────────────────────────▶  GATE 1 (buyer)
  volume+CPC  ──▶  expected value        ──▶  GATE 3 (valuable)
  fact probe  ──▶  local-truth count     ──▶  GATE 4 (truthful)
                                                  │
                                                  ▼
                                          opportunity.json  ──▶  SITEFORGE
```
**Two systems, one contract.** The Scout says *where*; SiteForge builds *what*. Don't merge them.

**Language:** Python — matches SiteForge's tools (`ledger`, `scorer`, `audit`), and Gate 4 **reuses the fact-acquisition agents directly.**

**Authority data, tiered:**
1. **Free:** curated brand/aggregator lists + SERP-feature analysis + thin-page detection. *(Would have caught Home Depot on day one.)*
2. **Paid, on demand:** DataForSEO domain rank — **only** for results the free tier can't classify.

---

## 5. What we harvest from Colin's repo
- SERP crawler (`fetchSerpTop`, `extractSignals`)
- Payout CSV model, profit + time-to-rank estimates
- **Call-tracking clients (Ringba / Twilio / VoIP.ms)** ← kills SiteForge's last hard blocker
- Namecheap domain client
- `keyword-classifier`, `cluster-mappings`, `geo-utils`

## 6. What we bin
`gptPageGenerator` (no grounding) · `contentValidator` (folklore: "1000+ words for better SEO") · the WordPress factory · SiteBuilder UI. **We have strictly better.**

---

## TL;DR
Colin's scout scored markets. **Ours decides them, and shows its work.**
Four gates — **Buyer, Winnable, Valuable, Truthful.** All must pass. Any failure names itself in a sentence you can verify by looking at the SERP.
And Gate 4 is one nobody else can build, because it needs a Fact Ledger — which is exactly what we spent today building.
