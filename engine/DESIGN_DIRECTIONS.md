# Design directions — researched backlog for the style registry

Researched 2026-07-17 against live production sites and platform docs, for the axes in
`engine/src/lib/stylekit.json`. Ordered by leverage, not by novelty.

**Method / honesty.** Land-book, Godly, MaxiBestOf and usgraphics all returned HTTP 403, so nothing
here is cited from them. Awwwards/SiteInspire gave listings but no CSS detail, so visual specifics
were verified by fetching live production sites directly. Trend listicles (Figma's library, the
circulating Medium "AI era" piece) were mostly useless here — they lead with 3D/WebGL, gamification
and kinetic type, none of which survive our constraints. Those are in **Rejected** below rather
than padded into the list.

**Framing.** Our six themes already cover the mainstream axis (editorial, minimal, brutalist,
classic, dark-luxury, playful). What is missing is not another *style*: it is (a) two under-served
tonal registers, (b) an **image-treatment layer** that answers our no-stock-photography rule, and
(c) a **colour-engine upgrade** that makes WCAG AA automatic instead of hand-checked.

Constraints every item below respects: pure CSS over fixed markup, re-tints from
`--primary`/`--accent`/`--ink`, survives AA, cheap (stylesheet is ~8KB gzipped today), and ships no
imagery we cannot cite.

---

## 1. OKLCH tint engine — infrastructure, do first

Not a look; a fix for two of our constraints fighting each other. We require re-tinting from a
client's brand hex *and* guaranteed AA. In sRGB, deriving a ramp shifts hue and goes muddy, so every
derived surface gets hand-checked (which is exactly the work `accentFill`/`readableOn` do today by
stepping and re-measuring). In OKLCH lightness is perceptually uniform, so `L` is a usable proxy for
contrast and a whole ramp derives from one hex arithmetically.

```css
--primary: oklch(55% 0.18 25);
--primary-weak: color-mix(in oklab, var(--primary) 12%, var(--surface));
--on-primary: oklch(from var(--primary) clamp(0,(0.6 - l) * 100,1) 0 h);  /* auto black/white */
```

- **Risk is support, not a11y** — it *reduces* a11y risk. `oklch()` 91.56% global (Chrome 111+,
  FF 113+, Safari 15.4+); `color-mix()` Baseline since May 2023. Declare a flat hex fallback first.
- **Unverified:** relative colour syntax `oklch(from …)` is newer than the base function — check its
  support before relying on it. `color-mix()` covers most of the same ground with better support.
- Refs: <https://caniuse.com/mdn-css_types_color_oklch>,
  <https://developer.mozilla.org/en-US/docs/Web/CSS/color_value/color-mix>

## 2. Riso Ink (CSS duotone) — highest value

2–3 spot colours, `mix-blend-mode: multiply`, deliberate 1–3px misregistration between layers,
procedural grain. Photography reduced to two tones **drawn from the brand palette**.

**Why this one matters most:** our no-stock-photo rule means every site is stuck with whatever the
contractor's phone took — bad white balance, parking-lot backgrounds, mixed lighting across a
gallery. Duotone is the standard fix for exactly that: it normalises heterogeneous amateur
photography into one deliberate system, and because the tones come from `--primary`/`--ink`, an
inconsistent photo set becomes on-brand automatically. **It converts our biggest content liability
into a style signature.** Suits every trade; the worse the source photos, the better it works.

```css
.duo { isolation: isolate; filter: grayscale(1) contrast(1.15); }
.duo::before { background: var(--primary); mix-blend-mode: lighten; }
.duo::after  { background: var(--ink);     mix-blend-mode: darken; }
```

- `isolation: isolate` on the wrapper is **mandatory** or the blend escapes into the page.
- **Real a11y risk:** blend modes silently produce colours nobody chose, so text over a blended
  region can drop below AA without any token changing. Never put text directly on a blended
  surface — require a solid or scrim-backed plate.
- `mix-blend-mode` is **not animatable**. Baseline since Jan 2020 — safe.
- Refs: <https://developer.mozilla.org/en-US/docs/Web/CSS/mix-blend-mode>,
  <https://web.dev/learn/css/blend-modes>.
  <https://osmanyy.com/projects/risograph-css/> — **described, NOT audited**; treat as a design
  reference, not a dependency.

## 3. Technical Spec (mono / drafting) — best trade fit per byte

Not brutalism — the opposite register. Precise, quiet, dense. Mono reserved for eyebrow labels,
part numbers, spec values, table columns; never body. Hairline rules doing the structural work
instead of borders/shadows. Radius 0–2px. `tabular-nums`. Zero depth. Near-monochrome + one accent
for state only.

- **Suits:** structural steel / metal fab, HVAC (SEER/tonnage/CFM), electrical, solar, roofing.
  These trades' credibility *is* numbers, and every competitor buries them in prose. Wrong for pool
  or remodeling (sold on lifestyle).
- **Cheapest on this list — it is mostly subtraction.** Reuses our `rail` layout almost exactly.
  Add a `.spec` table primitive (tabular-nums + hairline rows) and an eyebrow label class.
- **A11y:** mono is the trap — labels ≥14px, never mono the body (the brutalist recipes suggesting
  16px mono body are wrong for a 55-year-old on a phone). Hairline rules are decorative — never
  encode meaning in them alone.
- Verified live: <https://oxide.computer/>, <https://vercel.com/>

## 4. Bento — a LAYOUT, not a theme

Modular cards of unequal span on a shared grid, one fact per cell. Belongs beside
`stack`/`split`/`rail`, not beside `signature`/`minimal`.

- **Suits** the credentials block every trade needs: licensed & insured, years in business, service
  radius, warranty, response time, financing — six unequal facts currently jammed into prose.
- ~300 bytes. `grid-template-columns: repeat(6, 1fr)`, feature cell spans 4×2, collapse to
  `1 / -1` under 48rem.
- **A11y:** DOM order MUST equal visual order — never `grid-auto-flow: dense` or placement that
  reorders. Each cell needs a real heading, not a floating number.
- Verified live: <https://linear.app/>
- **Skepticism:** the adoption stats in the listicles ("67% of top-tier SaaS", "23% faster task
  completion, *Journal of Usability Studies* 2025") have **no traceable citation** and were not
  verifiable. Add it on structural merit — modular grids stack well on mobile — not on those numbers.

## 5. Warm Chalk — the missing warm/light register

The light counterpart to our dark `luxury`. We have **no warm register**: `minimal` and `classic`
are both cool. Warm off-white background (not `#fff`), deep warm charcoal text (not `#000`), serif
display at scale, sharp corners, high whitespace, one saturated accent for CTAs only.

- **Suits** remodeling/interiors, tile & stone, landscape, pool, cabinetry — anything sold on
  *taste*. Actively wrong for emergency plumbing or garage-door repair, where warmth reads as slow.
- Token-only, near-zero bytes. Pairs with our existing `grain` at low opacity.
- **A11y:** mostly an improvement (warm-white on warm-charcoal lands 14:1+). The risk is the accent
  — saturated terracotta/ochre on warm white frequently fails AA as text even when it looks fine.
  Gate it to fills and borders, never body/link colour, without a contrast check.
- Verified live: <https://www.kinfolk.com/>
- Corroborating (weak) signal: Pantone 2026 COTY is Cloud Dancer, an off-white. Treat COTY as
  marketing on its own, but it matches the independently-observed shift to warm neutrals.

## 6. Scroll-driven reveal — last, progressive enhancement only

`animation-timeline: view()` / `scroll()` — entrance reveals and progress rules with **no JS**. The
one genuinely new platform capability in this window.

- **NOT Baseline.** ~82.6% global. Chrome/Edge 115+, Safari 26 (Sept 2025). **Firefox stable still
  has it behind a flag as of FF 152 (June 2026)**; on in Nightly, an Interop 2026 priority.
- Safe *only* because the failure mode is "no animation", not "broken page" — so author the static
  state as the default and layer motion on top. Do **not** use the polyfill (doesn't handle the
  advanced features). Gate everything behind `prefers-reduced-motion`.
- **Ship reveals and progress rules; do NOT ship parallax** — multi-speed motion can cause physical
  symptoms for people with vestibular disorders.
- Refs: <https://webkit.org/blog/17101/a-guide-to-scroll-driven-animations-with-just-css/>,
  <https://www.joshwcomeau.com/animation/scroll-driven-animations/>

---

## Rejected — do not add these

| Trend | Verdict |
|---|---|
| **Neo-brutalism** | We already have it (`bold`) — **and it is past peak.** 208k+ generations analysed: 2.5%→3.3% Jan–May 2026, peaked 3.6% March 2026, declining since. Don't invest further. (<https://superdesign.dev/styles/brutalism>) |
| **Immersive 3D / WebGL** | Violates no-JS/no-canvas outright. |
| **Kinetic typography** | Engaging versions need JS; the CSS-only subset is basically marquees — a legibility and vestibular liability. |
| **Y2K chrome / Frutiger Aero** | Needs imagery we cannot cite, and hardcodes colour — cannot re-tint. Catastrophically wrong tone for someone whose water heater is leaking. |
| **Collage / scrapbook** | Requires cut-out assets. No imagery pipeline. |
| **Maximalism / anti-design** | Conflicts with AA and with conversion for a 45–70 homeowner audience. |
| **Neumorphism** | Its defining trait is low-contrast soft shadows — **inherently an AA failure.** Hard no. |
| **Gamification** | JS, and absurd for a plumber. |
| **Anti-grid / organic blobs / squircles** | **Thin evidence.** Every source was an SEO listicle — no primary source, no verifiable live example. Squircles duplicate `playful`. Blobs need SVG assets. Flagged rather than padded. |

## Recommended order

1. OKLCH tint engine — unblocks and de-risks the rest; smallest change, largest leverage
2. Riso Ink duotone — attacks the actual bottleneck (uncitable, inconsistent client photos)
3. Technical Spec — best trade differentiation per byte, near-free
4. Bento — small, orthogonal, solves the credentials block
5. Warm Chalk — token-only, fills the missing warm register
6. Scroll-driven reveal — progressive enhancement, no parallax

Items 1, 4 and 5 are essentially tokens plus one grid rule. Only Riso Ink adds meaningful weight,
and it is the one that buys the most.
