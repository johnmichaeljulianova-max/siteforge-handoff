# SiteForge — Grounding Rules (anti-hallucination system)

**Date:** 2026-07-11
**Premise:** The AI is a **fuzzy generator with no truth signal.** It cannot tell truth from plausibility — it only produces *likely-sounding* text. Therefore:

> **Prompting ("be accurate", "don't hallucinate", "only use real facts") is NOT a control.**
> It is a polite request to a system that cannot comply reliably. **Only structure and external checks are controls.**

Two mechanisms actually work:
1. **PREVENTION (structural)** — starve the generator of anything it could confabulate from.
2. **DETECTION (oracles)** — verify every output against something external and deterministic.

Everything below is one or the other. Nothing relies on the model's good intentions.

---

## LAYER 0 — Starve the generator (the strongest rule)

> ### The model cannot invent what it was never given.

- The generator receives **ONLY the Fact Ledger** — a closed set of approved, sourced facts.
- It is **never handed** a review, a rating, a price, a credential, or a statistic it could parrot or mutate.
- **Closed-world generation:** *"Write using these facts only. If a fact is not here, you may not state it."*
- This is **prevention, not detection** — the best kind. A fact that was never in the room cannot appear on the page.

**Corollary:** if we don't have real reviews, we don't hand the model a "reviews" slot at all. The block simply doesn't exist. This is why the FTC exposure ([[COMPLIANCE]]) is closed *structurally*, not by asking nicely.

---

## LAYER 1 — The Fact Ledger (single source of truth)

Every fact is a record, never loose prose:

```json
{
  "id": "F-WAUK-042",
  "value": "ENERGY STAR northern-zone windows require U-factor ≤ 0.27",
  "type": "spec",
  "provenance": "researched-cited",
  "source": "https://www.energystar.gov/...",
  "retrieved": "2026-07-11",
  "confidence": "high"
}
```

**Provenance classes (every fact has exactly one):**
| Class | Meaning | May be used in a claim? |
|---|---|---|
| `client-provided` | The business told us | ✅ |
| `researched-cited` | Found + has a live source URL | ✅ |
| `derived` | Computed from other facts by whitelisted logic | ✅ |
| `default` | Our safe fallback (e.g. brand color) | ⚠️ non-factual only |
| `unverified` | Believed but unsourced | ❌ **RFI — blocks the build** |

**A fact with no source cannot appear as a claim. Ever.**

---

## LAYER 2 — Claim-to-fact binding (traceability)

The generator must **tag every factual assertion with the fact ID it came from**.
- Output carries a sidecar map: `claim → fact-id`.
- A checker then verifies **every factual sentence in the rendered page maps to a real ledger fact.**
- **Any unbacked claim → red flag → BLOCK.**
- This map *is* the **Provenance Panel** in the human review queue ([[PIPELINE]] §3.9): every claim on the page, next to the fact it came from, unbacked ones in red.

---

## LAYER 3 — The mechanical oracles (deterministic, no AI in the loop)

Different hallucinations need different detectors. All of these are **code, not judgment**:

| Oracle | Catches | Rule |
|---|---|---|
| **Number check** | Invented stats, prices, %s, years, dimensions | **Every number on the page must exist in the ledger** (or be derived by whitelisted arithmetic). No exceptions. |
| **Named-entity check** | **Invented streets, neighborhoods, schools, landmarks** ← the big local-page risk | Every proper noun must exist in the ledger. An LLM will happily invent "Maple Ridge Estates." |
| **Brand/cert check** | Invented manufacturers, certifications, associations | Must be in the ledger (Pella, Andersen, ENERGY STAR…) |
| **Forbidden-claim scan** | Reviews, ratings, awards, superlatives | See Layer 4 |
| **Cross-page consistency** | Phone/hours/years/price contradicting between pages | Facts come from one source ⇒ any drift is a bug |
| **Near-duplicate detector** | Doorway pages | Pairwise similarity, city name neutralized. *Bar: ≤ ~28% (Colin's content: 19% avg).* |
| **Link check** | Dead/invented URLs | Every outbound link must resolve |

---

## LAYER 4 — The "NEVER GENERATE" list (hard structural ban)

These categories are **never produced by the model** — they are rendered from `client-provided` facts or **the block is omitted entirely**:

- ❌ Reviews, testimonials, star ratings, `aggregateRating` schema
- Generic operator licence status is allowed when the portfolio declaration covers the site's model, niche, and full geography.
- Exact licence numbers, certifications, insurance status, or bonding require a matching claim-usable registry fact.
- ❌ Years in business, jobs completed, crew size, "thousands of installs"
- ❌ Specific prices, quotes, guarantees, warranties
- ❌ "Our work" photos
- ❌ Verified-rank superlatives: "#1", "best in {city}", "award-winning", "top-rated"
- ❌ Named people / staff bios

**Rationale:** these are exactly the claims with **legal teeth** (FTC: up to **$53,088/violation**, and liability reaches **us, the builder**) and they're what the model is *most* fluent at fabricating.

---

## LAYER 5 — Fail CLOSED (the rule that saves us)

> ### Missing fact → OMIT the section. Never fill the gap with plausible text.

An LLM's default failure mode is to **smooth over a gap with something that sounds right.** That is the single most dangerous behavior in this system.

So the machine must make **"omit" the cheapest path**:
- No fact for a section → **the section does not render.**
- Not enough local substance for a city → **the page does not build** (and we don't take that market).
- Uncertain? → **RFI**, not a guess.

**An empty slot is safe. A plausible slot is a liability.** Silence, never confabulation.

---

## LAYER 6 — Adversarial verification (AI checking AI — but correctly)

**Never ask the model "is this true?"** — it has no truth signal and will answer plausibly. Instead:

- Spawn **independent refuter agents** whose *only* job is to **REFUTE** each claim against the ledger and its sources. **Default to refuted when uncertain.**
- Require a **majority to survive**. Use **diverse lenses** (is it factually sourced? is it legally safe? is it locally specific?).
- **This is proven machinery, not theory:** the same adversarial pattern killed **14+ "canonical" SEO claims** in our own research runs — including the ones we were about to build the product on.

---

## LAYER 7 — Freshness / staleness

Facts rot. Permits change, prices move, links die.
- Every fact carries `retrieved` date. Facts have a **TTL by type** (permit rules and pricing rot fast; geography doesn't).
- **Stale fact → pages using it are flagged** for re-verification.
- **Dead source link → the fact is demoted to `unverified` → any claim using it blocks.**

---

## LAYER 8 — The human, last (not first)

The human **only** sees pages that are already mechanically perfect. They judge the two things a machine can't:
- **Is it TRUE?** (Provenance Panel: every claim → its source; unbacked in red)
- **Does it SOUND right?** (tone, plain shop language, no AI slop)

The scorer does the grunt work; **the human is never hunting through a checklist.**

---

## The meta-rules (carry these everywhere)

1. **Never ask the model to self-assess truth.** It has no truth signal. Check against an **external** oracle.
2. **Prompting is not a control.** Structure and checkers are.
3. **Prevention beats detection.** Starve the generator first; check second.
4. **Fail closed.** Omission is safe; plausible filler is a liability.
5. **Every claim traces to a source, or it doesn't ship.** (Same rule as: every dimension traces to a printed dim, or it's an RFI.)
6. **The checker is the leverage — invest there, not in better prompts.**

---

## TL;DR

**Don't try to make the model honest. Make it *unable* to lie.**
Hand it only sourced facts. Ban whole categories outright. Bind every claim to a fact ID. Check numbers, names, and duplication mechanically. Refute adversarially. Omit on missing data. Then let a human judge truth and tone — last.
