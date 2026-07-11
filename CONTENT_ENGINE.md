# SiteForge — The Content Engine (how to generate SEO-safe content at scale)

**Date:** 2026-07-11
**The question:** how do we generate content for many niches × many cities without producing the exact thing Google demotes?

---

## 0. The trap (name it first)

The obvious approach — *"prompt an LLM for ~2,000 words per city × 50 cities × 20 niches"* — is **verbatim what Google's scaled-content-abuse policy names**:

> *"Using generative AI tools or other similar tools to **generate many pages without adding value** for users."*
> *"Creating many pages where the content makes little or no sense to a reader but contains search keywords."*

And **our own Integrity Gate would block it anyway.** LLM prose about `{service} in {city}` is *interchangeable by construction*: swap the town, get the same page. That IS the doorway pattern.

**Note what is NOT the problem:** AI-written content is **not** penalized for being AI-written. Google: *"rewards high-quality content, however it is produced"* (and a 600k-URL Ahrefs study found no ranking correlation with AI text). **The sin is valuelessness, not automation.**

---

## 1. The reframe (the whole insight)

> ## AI makes prose free. It does **not** make TRUTH free.

**Why did Colin's Waukesha city pages score only 19% similarity (safe) despite being templated?** Not the writing quality. The **specifics**:
- Muskego Lake · National Avenue · Moorland Road · New Berlin West High School
- Lake-effect weather · ice dams · Wisconsin northern climate zone
- U-factor 0.27 · triple-pane for exposed north-facing homes

**You cannot swap the town name and have that page still make sense.** That is precisely Google's doorway test, and it's the test our near-duplicate detector encodes.

**Therefore: the bottleneck (and the moat) is FACT ACQUISITION, not writing.**
Competitors won't do it, because it's the expensive part. Good — that's what a moat is.

---

## 2. The architecture: a FACT-FIRST pipeline

Prose is the last, cheapest step — not the first.

```
[1] NICHE FACT PACK   (per trade — write ONCE, amortized across every city)
[2] CITY FACT PACK    (per city — the UNIQUE local truth; this is the real work)
[3] BUSINESS FACTS    (site-spec.json — NAP, offer, credentials)
         │
         ▼
[4] PROSE GENERATION  (AI writes ONLY from the fact ledger — cannot invent)
         ▼
[5] THE ORACLE        (near-duplicate + local-substance + compliance gates)
         ▼
[6] HUMAN REVIEW      (truth + tone only)
```

### [1] The Niche Fact Pack — write once, reuse everywhere
Per-trade domain knowledge, **amortized across every city in that niche**:
- **Windows:** U-factors, ENERGY STAR climate zones, double-hung vs casement vs awning, full-frame vs insert, low-E, argon/krypton, seal failure, egress requirements
- **Plumbing:** pipe types, water-heater sizing, backflow, frozen-pipe risk, code
- **Roofing:** shingle types, ice-and-water shield, ventilation, storm damage

Written/verified **once per niche**. This is the "expertise" layer — genuinely useful, and cheap per page because it's shared.

### [2] The City Fact Pack — the unique local truth (**the real work**)
Per city, researched and **cited**. This is what makes each page non-interchangeable:
- **Geography:** neighborhoods, main roads, lakes, landmarks, school districts
- **Housing stock:** typical age + architecture (1950s ranches, Victorians, 1990s subdivisions, new builds)
- **Climate/conditions that affect THIS trade:** frost depth, ice dams, lake-effect, hard water, clay soil, hail frequency
- **Municipal specifics:** which permits this town requires, the actual permit office, local code quirks
- **Local pricing reality** (where truthfully knowable)

**Every fact carries provenance** (source URL + date). This is the no-invented-data spine, and it's what the FTC/Service Direct exposure demands.

**Acquisition:** a research agent per city (web search + fetch → structured fact ledger → human spot-check). One-time cost per city. At ~$40/call, spending real money to research a market is trivially worth it.

### [3–4] Prose generation — the caged, cheap layer
The AI is handed **only the fact ledger** and told to write to *intent* (what a homeowner needs in order to call).
- **It cannot invent, because it was never given anything to invent from.**
- **No word-count target** (folklore — and Google names writing-to-a-count as a warning sign).
- **No keyword density target** (folklore).
- Keyword goes in title, H1, first paragraph, a couple of subheads, URL, alt — then stop counting.

**Prose is the commodity. Facts are the product.**

### [5] The Oracle — what makes this survivable
- **Near-duplicate detector** (pairwise similarity on unique prose, city name neutralized). *Colin's content: 19% avg / 27.7% worst = safe. That's the bar.* Over the ceiling → regenerate with more local specificity, or **kill the page**.
- **Local-substance check:** a city page with no page-specific local facts beyond the city name **does not build.**
- **Compliance gate:** no fabricated reviews/claims; TCPA; SD tracking number.

### [6] Human review — truth + tone
Only reaches a human once it's mechanically perfect (see [[PIPELINE]] §3.9).

---

## 3. Structural variety (so pages aren't clones in *shape* either)

Prose uniqueness isn't enough if all 50 pages have the identical skeleton.
- **Vary section composition per page** — not every page needs the same 9 blocks in the same order.
- Let the **facts drive the sections**: a lakefront town gets a moisture/exposure section; a historic district gets a restoration section; a new-build subdivision gets a new-construction section.
- **Structure follows substance.** If the facts differ, the shape differs naturally.

---

## 4. The business rule that falls out

> ## If we can't say anything true and useful about this service in this town, we don't build the page.

That's not a constraint we grudgingly accept — **it IS the quality bar Google is enforcing**, restated as an operating rule. It also self-limits scale to the honest level.

**Scale by adding genuinely-researched niches and markets — never by multiplying thin pages.**

---

## 5. Economics (why this is still cheap)

| Cost | Per | Amortization |
|---|---|---|
| Niche fact pack | once per **trade** | across every city in the niche |
| City fact pack | once per **city** | across every page for that city |
| Prose generation | per page | ~free |
| Oracle + review | per page | cheap (mechanical checks precede the human) |

The expensive part (fact acquisition) is the part that **amortizes**. A 20-niche × 30-city build is 20 niche packs + 600 city packs — not 12,000 acts of original research.

---

## 6. The honest limits (do not paper over these)

1. **First-hand experience is still missing.** Google asks whether content shows *"expertise that comes from having actually used a service, or visiting a place."* **We don't do the work.** Great local facts *help*, but they don't fully close the E-E-A-T gap. → the **named real operator** and the **contractor-partnership path** ([[BACKLINKS]] §7) remain the real fix.
2. **There is an unknown scale ceiling.** Mueller called ~1,300 city pages doorway pages. **Pattern-level detection may fire regardless of per-page quality.** Nobody knows where the line is.
3. **Risk is correlated across the portfolio** — one detection pattern can hit every site at once.

**→ Quality-gated scaling. Never volume scaling.**

---

## TL;DR

**Don't generate content. Generate FACTS, then let AI write them up.**
The niche pack is written once and amortized. The city pack is the unique local truth that makes each page non-interchangeable — and it's the *only* thing standing between us and the doorway policy. Prose is the cheap last step, caged so it cannot invent. The near-duplicate oracle enforces it. **19% similarity is the proof the model works; that's the bar.**
