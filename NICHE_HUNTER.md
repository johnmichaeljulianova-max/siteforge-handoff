# Niche Hunter — Diagnosis, Fix & Integration Plan

**Date:** 2026-07-11
**Repo:** `github.com/Ptcd/niche-hunter` (Colin) · cloned to `C:\Users\thirt\niche-hunter`
**Verdict:** **Harvest, don't adopt.** There is real value here — and three specific, diagnosable bugs, one of which invalidates every build/don't-build decision we would make.

---

## 1. What it actually is

Not just a keyword tool. It's a **whole lead-gen factory**, most of which we've now rebuilt better:

| Area | What's there |
|---|---|
| **Market research** | SearchAtlas keyword volumes (Playwright/Chrome-profile scraping), Google SERP analysis, difficulty scoring, payout CSV, profit + time-to-rank estimates |
| **Site factory** | `gptPageGenerator`, `contentValidator`, `schemaGenerator`, `semanticHtmlBuilder`, `internal-link-generator`, `linkInjector`, `wpFactoryClient` (**WordPress**) |
| **Ops** | `namecheapClient` (domains), **`ringbaClient` / `twilioClient` / `voipmsClient` (CALL TRACKING)**, `unsplashClient` (images), Inngest (jobs), Supabase/Prisma |
| **Stack** | Next.js monorepo, Postgres/Prisma, Vercel |

**Tell-tale:** **69 markdown files**, most named `CHROME_PROFILE_FIX_SUMMARY`, `DASHBOARD_FIXED`, `QUICK_FIX`, `DO_THIS_NOW`, `WAIT_FOR_LOGIN_FIXED`. That is not documentation. That is a **fire-fighting log**, and it points straight at the fragile part: **scraping SearchAtlas through a live Chrome profile.**

---

## 2. THE THREE BUGS

### 🔴 BUG 1 — National volumes were cached as CITY volumes

**Evidence** — `pages/api/maintenance/purge-bad-volumes.ts`, their own comment:
> *"Delete VolumeSample rows where city is not null but the cached keyword doesn't contain the city. **These are likely national volumes that were incorrectly cached as city data.**"*

The national volume for `window installation` got stored as the volume for `window installation waukesha`. Plausible-looking numbers, silently wrong.

**And the "fix" is a DELETE script** — it purges bad rows *after the fact* instead of fixing the cause. Symptom, not disease.

**Root cause:** the volume cache key doesn't bind (keyword × city), and the fetch falls back to a national figure without failing.

---

### 🚨 BUG 2 — The difficulty model is BLIND to competitor strength ← **THE BIG ONE**

This is the bug that produced *"window installation waukesha — 0 competitors"* on a page-one SERP containing **Home Depot, Renewal by Andersen, Champion Windows, Yelp and EcoWatch.**

**There are two competition scorers, and the wrong one is wired up.**

**(a) `computeDifficulty()` — the one that actually ranks opportunities:**
```js
difficulty = hasLocalPack*0.25 + aggregatorCount*0.25 + directoryCount*0.10
           + emdCount*(-0.10) + titleContainsCity*(-0.10) + thinPageRatio*0.20
```
It counts **SERP features** — packs, aggregators, directories. It has **no domain authority, no backlinks, no brand signal at all.** A national brand isn't an aggregator or a directory; it's just *a page*. **So it scores as zero difficulty.**

**(b) `calculateCompetitionStrength()` — which *does* consider authority… and `computeDifficulty` never calls it.** Dead code. And even it is wrong:
```js
if (isAggregator)          strength += 2;    // Yelp       = strongest
else if (isDirectory)      strength += 1.5;
else if (isLeadGenSite)    strength += 1;
else if (isLocalBusiness)  strength += 0.5;  // Home Depot = WEAKEST
const da = competitor.estimatedDA || 50;     // "estimated", defaults to 50
```
**There is no category for "national brand with a colossal domain."** Home Depot classifies as *"a local business"* — **the lowest strength score in the model.**

> **This is not a data glitch. It is a missing concept.** And it is the input to **every** build/don't-build decision we would ever make.

---

### 🟡 BUG 3 — `contentValidator` enforces folklore we've disproven

```js
// Check 4: Minimum word count (1000+)
if (wordCount < 1000) "Target 1000+ words for better SEO"
```
Google states it has **no preferred word count**, and lists *writing to a word count* among its **warning signs of search-engine-first (manipulative) content**. This rule actively forces padding — which buries the phone number and lowers conversion. (See [[CONTENT_RULES]] §5.)

---

## 3. KEEP / KILL / FIX

### ✅ KEEP — harvest these, we don't have them
- **SERP crawler** (`fetchSerpTop`, `extractSignals`, `extractCompetitorInfo`) — real market data
- **Call-tracking clients** (Ringba / Twilio / VoIP.ms) — **this solves our SD tracking-number blocker**
- **`namecheapClient`** — domain registration
- **Payout CSV model** + `computeProfitEstimate` + `estimateTimeToRank`
- `keyword-classifier`, `cluster-mappings`, `geo-utils`, `zipToAreaCode`

### ❌ KILL — we have strictly better
- **`gptPageGenerator`** — generates content with **no fact ledger, no provenance, no oracle.** Ours is structurally incapable of hallucinating. Not a small difference: it's the difference between shipping and an FTC problem.
- **`contentValidator`** — folklore (see Bug 3). Our scorer replaces it.
- **`wpFactoryClient` / WordPress** — we ship static Astro (faster, cheaper, unhackable).
- **SiteBuilder UI** — superseded.

### 🔧 FIX
- **Volume acquisition** → **DataForSEO** (already referenced **146×** in the repo!) instead of Chrome-profile SearchAtlas scraping. The fragile path was never necessary.
- **Difficulty model** → add a real authority signal (§4).

---

## 4. THE DIFFICULTY FIX (do this first — it unblocks everything)

### The missing question
The model asks *"how many aggregators are in this SERP?"*
**The question that actually matters is:**

> ## "Can a BRAND-NEW site with ZERO backlinks plausibly rank here?"

That is not a 0–1 difficulty score. **It's a binary gate** — and per our own research it's the whole ballgame:
- In a **genuinely weak SERP**, links don't matter → **on-page alone can win** → GO.
- In a **strong SERP**, links are the binding constraint → **we have zero** → NO-GO.

### The new signal: `competitorAuthority`
For each top-10 organic result, classify what's actually there:

| Class | Examples | Beatable by a new, linkless site? |
|---|---|---|
| **NATIONAL BRAND / BIG BOX** | homedepot, lowes, andersen, renewalbyandersen, championwindow | ❌ **No** |
| **AGGREGATOR** | yelp, angi, thumbtack, ecowatch | ❌ No |
| **ESTABLISHED LOCAL** (high referring domains, old domain) | "since 1976" contractors | ⚠️ Hard |
| **THIN / EMD / LEAD-GEN** | template city pages, EMDs | ✅ **Yes — this is what we beat** |

**Authority source (pick one):**
1. **DataForSEO Backlinks API** → real domain rank / referring domains *(already half-wired; costs money; the honest option)*
2. **Maintained national-brand list** per niche → cheap first pass, catches the Home Depot case immediately *(their `config/aggregators.json` already establishes this pattern — extend it)*

**Recommendation: do BOTH.** The brand list is free and would have caught this bug on day one. The API gives the gradient.

### The new output
Replace `difficulty: 0.42` with something we can act on:
```json
{
  "difficulty": 0.42,
  "newSiteViable": false,
  "reason": "Page 1 contains 3 national brands (homedepot, renewalbyandersen, championwindow) and 2 aggregators. A zero-link domain cannot displace these.",
  "beatableSlots": 1
}
```
**`newSiteViable` is a hard gate. If false, we do not build. Full stop.**

---

## 5. INTEGRATION ARCHITECTURE

Keep them **separate, with one clean contract.** Don't merge the codebases.

```
NICHE HUNTER  (the SCOUT)                    SITEFORGE  (the FACTORY)
  volume + SERP + payout                       fact ledger -> caged generator
  competitor authority                         -> oracles -> static site -> deploy
  newSiteViable gate
  keyword clustering
              \                               /
               \___  opportunity.json  ______/
```

**`opportunity.json` — the contract:**
```json
{
  "niche": "drain cleaning",
  "primaryCity": "Racine, WI",
  "cities": [{ "name": "Mount Pleasant", "slug": "mount-pleasant" }],
  "keywords": [{ "kw": "drain cleaning racine", "volume": 90, "cpc": 12.4,
                 "newSiteViable": true, "beatableSlots": 4 }],
  "payoutPerCall": 40,
  "buyerAvailable": true,
  "trackingNumber": "+1262...",
  "domain": "drainprosracine.com"
}
```
This drops straight into SiteForge's page-plan stage ([[PIPELINE]] §1) — the keyword-list method from [[CONTENT_RULES]] §1, but with **`newSiteViable`** as an extra hard filter alongside *has-volume* and *has-a-buyer*.

**And NH's ops clients feed SiteForge's deploy stage:** call tracking → the phone number the scorer currently hard-blocks on; Namecheap → the domain.

---

## 6. BUILD ORDER

1. **Fix the difficulty model** — authority signal + `newSiteViable` gate. *Nothing else matters until the scout can tell a winnable market from Home Depot.*
2. **Fix volume acquisition** — DataForSEO; cache key must bind (keyword × city); **assert the returned keyword contains the city, and fail loudly if not** (never silently fall back to national).
3. **Delete the dead weight** — `contentValidator`, `gptPageGenerator`, WordPress factory. They're liabilities, not assets.
4. **Define `opportunity.json`** and wire NH → SiteForge.
5. **Wire call tracking** (Ringba/Twilio/VoIP.ms) → kills SiteForge's last hard blocker.

---

## 7. Honest risks

- **DataForSEO costs money per query.** Budget it. There is no free source of real authority data — that's why the current model guesses (`estimatedDA || 50`) and guesses wrong.
- **Volume is ALWAYS an estimate** (Ahrefs' own docs: *"always an estimation"*, ~60% accurate). Fixing the city bug makes it **less wrong, not right.** Per [[CONTENT_RULES]] §1, the decision rule must be **expected value** (volume × CTR × conv × payout, with CPC as the value proxy) — **not raw volume.**
- **The 69 fire-fighting docs are a warning.** This codebase has been thrashed. Harvest the good parts into clean modules; don't inherit the mess.
- **Colin should confirm the diagnosis** before we rewrite his scorer — it's his tool, and I'm reading it cold.

---

## TL;DR

Niche Hunter is a scout with **cataracts**: it can't see the biggest competitors in the SERP, and it was reporting national search volumes as local ones. Both are precisely diagnosed and fixable.

**Fix the eyes first** (`newSiteViable` gate + real authority signal). Harvest the crawler, the payout model, the call-tracking and domain clients. **Bin the site factory — ours is grounded and theirs isn't.** Then wire the two together with one JSON contract and let the scout do what it's actually good at: telling us which fights we can win.
