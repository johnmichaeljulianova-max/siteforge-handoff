/**
 * STYLE KIT — the factory's automatic art direction (renderer side).
 *
 * Picks a trade-appropriate premium look (type + palette + theme + motif) for EVERY site with no
 * per-site work, so premium is the DEFAULT output of the generator. A spec always wins:
 * brand.fonts / brand.colors / brand.theme / brand.motif override anything here.
 *
 * The trade data lives in ./stylekit.json — the SINGLE SOURCE OF TRUTH, shared with the Python
 * side (tools/stylekit.py, used by plan.py + images.py) so the renderer and the factory tools can
 * never drift. Read that file's header for the research behind the colour choices and for WHY the
 * mapping is not simply "plumbing = blue".
 *
 * Only the type (font) families live here, because nothing on the Python side needs them.
 */
import registry from './stylekit.json' with { type: 'json' };

export interface Palette {
  primary: string; primaryDark: string; accent: string; accentDark: string;
  ink: string; muted: string; line: string; bg: string; bgSoft: string;
}

/* ---------------------------------------------------------------------------
   CONTRAST — derived, never hand-maintained.

   The trade research wants VIVID accents (electrical amber, cleaning coral). Legibility wants
   dark ones. Hand-picking hex that satisfies both is how the registry ended up with white text
   on #f5b62c amber at 1.81:1 — an invisible call button, which is the whole conversion path.

   So the accent stays vivid and the TEXT adapts to it instead:
     --accent-ink   text drawn ON an accent fill  -> whichever of white/ink wins the contrast
     --accent-text  accent used AS text on --bg   -> the accent stepped toward black until legible

   Both are computed here from the palette, so a new palette can never regress contrast: there is
   no second number for someone to forget to update. Renderer-only — the Python side reads the 4
   brand colours and nothing downstream of it draws accent-coloured text.
   --------------------------------------------------------------------------- */
const srgb = (h: string): number[] =>
  [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16) / 255);

/** WCAG 2.x relative luminance. */
function luminance(hex: string): number {
  const [r, g, b] = srgb(hex).map((c) => (c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4));
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}

/** WCAG contrast ratio. Symmetric, so one number covers text-on-fill and fill-on-text. */
export function contrast(a: string, b: string): number {
  const la = luminance(a), lb = luminance(b);
  return (Math.max(la, lb) + 0.05) / (Math.min(la, lb) + 0.05);
}

/** Best foreground for text sitting ON `bg`: white or the palette's ink, whichever reads better. */
export function inkOn(bg: string, ink = '#16202b'): string {
  return contrast(bg, '#ffffff') >= contrast(bg, ink) ? '#ffffff' : ink;
}

const hex2 = (n: number) => Math.max(0, Math.min(255, Math.round(n))).toString(16).padStart(2, '0');

/* ---------------------------------------------------------------------------
   OKLCH — the tint engine.

   WHY. Deriving a tint by scaling sRGB channels (`c * (1 - k)`) is not a perceptual operation: it
   drags a colour toward black through a space that is not perceptually uniform. The measurable
   cost is CHROMA. Across this registry's accents that derivation destroyed 12-34% of the
   saturation (avg ~20%) — vivid amber #f0a53f arrived as muddy brown #9c6b29, so the eyebrow
   stopped being the brand colour. (Hue survived, incidentally: scaling all three channels by one
   factor preserves their ratios. The problem was never hue, it was chroma.)

   In OKLCH lightness is perceptually uniform and independent of chroma and hue, so we move L until
   the contrast target is met and LEAVE C AND H ALONE. The colour stays itself, only darker.

   BUILD-TIME ONLY, WHICH IS THE POINT. oklch() is ~91% supported and relative colour syntax
   (`oklch(from …)`) is newer still — none of which touches us, because this runs in the generator
   and emits plain sRGB hex. Full perceptual maths, zero browser-support exposure.

   Formulas: Björn Ottosson's OKLab. WCAG contrast uses sRGB relative luminance (a different
   curve), but luminance is monotonic in L at fixed C/H, so binary-searching L against a contrast
   target is sound and converges far below 1/255 in ~24 steps.
   --------------------------------------------------------------------------- */
const f2s = (x: number) => (x <= 0.0031308 ? 12.92 * x : 1.055 * Math.pow(x, 1 / 2.4) - 0.055);
const s2f = (x: number) => (x <= 0.04045 ? x / 12.92 : Math.pow((x + 0.055) / 1.055, 2.4));

/** sRGB hex -> OKLCH [L 0..1, C, H radians]. */
export function hexToOklch(hex: string): [number, number, number] {
  const [r, g, b] = [1, 3, 5].map((i) => s2f(parseInt(hex.slice(i, i + 2), 16) / 255));
  const l_ = Math.cbrt(0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b);
  const m_ = Math.cbrt(0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b);
  const s_ = Math.cbrt(0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b);
  const L = 0.2104542553 * l_ + 0.7936177850 * m_ - 0.0040720468 * s_;
  const A = 1.9779984951 * l_ - 2.4285922050 * m_ + 0.4505937099 * s_;
  const B = 0.0259040371 * l_ + 0.7827717662 * m_ - 0.8086757660 * s_;
  return [L, Math.hypot(A, B), Math.atan2(B, A)];
}

/** OKLCH -> sRGB hex. Channels are CLAMPED, so an out-of-gamut (L,C,H) clips to the nearest
 *  displayable colour instead of wrapping — the cheap, standard gamut guard. */
export function oklchToHex(L: number, C: number, H: number): string {
  const A = C * Math.cos(H), B = C * Math.sin(H);
  const l_ = (L + 0.3963377774 * A + 0.2158037573 * B) ** 3;
  const m_ = (L - 0.1055613458 * A - 0.0638541728 * B) ** 3;
  const s_ = (L - 0.0894841775 * A - 1.2914855480 * B) ** 3;
  const r = +4.0767416621 * l_ - 3.3077115913 * m_ + 0.2309699292 * s_;
  const g = -1.2684380046 * l_ + 2.6097574011 * m_ - 0.3413193965 * s_;
  const b = -0.0041960863 * l_ - 0.7034186147 * m_ + 1.7076147010 * s_;
  return '#' + [r, g, b].map((v) => hex2(f2s(Math.max(0, Math.min(1, v))) * 255)).join('');
}

/**
 * Move `fg`'s LIGHTNESS — keeping its chroma and hue — until it clears `target` against `bg`.
 * Binary search, because contrast is monotonic in L at fixed C/H. Returns `fg` unchanged if it
 * already passes, or the closest achievable colour if even L=0 / L=1 cannot reach the target
 * (possible for a high-chroma hue against a mid-tone surface).
 */
export function tintToContrast(fg: string, bg: string, target: number): string {
  if (contrast(fg, bg) >= target) return fg;
  const [L0, C, H] = hexToOklch(fg);
  const darken = luminance(bg) > 0.18;   // light surface -> go darker; dark surface -> go lighter
  const extreme = oklchToHex(darken ? 0 : 1, C, H);
  if (contrast(extreme, bg) < target) return extreme;   // unreachable — hand back the closest
  let lo = darken ? 0 : L0;
  let hi = darken ? L0 : 1;
  let best = extreme;
  for (let i = 0; i < 24; i++) {
    const mid = (lo + hi) / 2;
    const cand = oklchToHex(mid, C, H);
    if (contrast(cand, bg) >= target) { best = cand; if (darken) lo = mid; else hi = mid; }
    else if (darken) hi = mid; else lo = mid;
  }
  return best;
}

/** How much accent the call button's top gradient stop keeps (the rest is white). Declared here,
 *  not in the CSS, so the contrast maths below and the rendered gloss can never disagree — the
 *  stylesheet reads it back as --gloss. */
export const GLOSS = 92;

/** sRGB mix, matching CSS `color-mix(in srgb, a <pct>%, b)`. */
export function mix(a: string, b: string, aPct: number): string {
  const k = aPct / 100;
  const [ar, ag, ab] = [1, 3, 5].map((i) => parseInt(a.slice(i, i + 2), 16));
  const [br, bg, bb] = [1, 3, 5].map((i) => parseInt(b.slice(i, i + 2), 16));
  return '#' + hex2(ar * k + br * (1 - k)) + hex2(ag * k + bg * (1 - k)) + hex2(ab * k + bb * (1 - k));
}

/**
 * Pick the accent FILL for the call button, nudged until its best text colour is legible.
 *
 * Two subtleties this exists for:
 *  1. The button is a GRADIENT, and its lightest stop is the accent mixed with white — so checking
 *     text against the flat accent flatters it. We check the lightest stop, the worst case.
 *  2. Mid-tone reds sit in a dead zone where NEITHER white nor ink clears 4.5:1 against the raw
 *     accent. No choice of text colour saves them, so the fill itself has to move. We step it in
 *     whichever direction its preferred text colour wants (darker for white text, lighter for
 *     ink), which is a nudge of a few percent — the accent stays recognisably itself.
 */
export function accentFill(accent: string, ink = '#16202b', target = 4.5): string {
  const worst = (fill: string) => {
    const top = mix(fill, '#ffffff', GLOSS);   // the gradient's lightest stop
    const fg = inkOn(top, ink);
    return Math.min(contrast(top, fg), contrast(fill, fg));
  };
  if (worst(accent) >= target) return accent;

  // OKLCH, same reason as readableOn: move LIGHTNESS and keep chroma/hue, so the nudged button
  // still wears the brand colour instead of a desaturated cousin of it.
  const [L0, C, H] = hexToOklch(accent);
  const toWhite = inkOn(mix(accent, '#ffffff', GLOSS), ink) === '#ffffff';

  // A FINE SCAN, deliberately NOT the binary search readableOn uses. `worst()` re-derives the text
  // colour with inkOn() for every candidate, so the objective can jump discontinuously exactly
  // where the ink flips white<->dark — it is not monotonic in L, and a bisection would be entitled
  // to converge on the wrong side of that flip. Scanning outward from the accent's own lightness
  // is immune to it AND returns the SMALLEST move that clears the bar, so the accent stays as
  // close to itself as the contrast allows. 240 float steps at build time cost nothing.
  const STEPS = 240;
  for (let i = 1; i <= STEPS; i++) {
    const k = i / STEPS;
    const L = toWhite ? L0 * (1 - k) : L0 + (1 - L0) * k;   // white text wants darker; ink wants lighter
    const cand = oklchToHex(L, C, H);
    if (worst(cand) >= target) return cand;
  }
  return accent;
}

/**
 * The accent, made readable AS TEXT against `bg` (.eyebrow, the stat unit) — where white is not an
 * option and the raw vivid accent is unreadable on the surface.
 *
 * Now an OKLCH lightness move (see tintToContrast): chroma and hue are held, so the derived text
 * stays recognisably the brand colour. The previous sRGB channel-scaling version destroyed 12-34%
 * of the accent's saturation getting to the same ratio — #f0a53f amber came out #9c6b29 brown.
 *
 * DIRECTION MATTERS, and tintToContrast handles it: on a light page the accent must go DARKER; on
 * a dark page darkening makes it worse and it must go LIGHTER. An earlier version only ever
 * darkened, so every luxury (dark) site derived its eyebrow for a white page and then painted it
 * on charcoal — all 8 luxury palettes landed at 3.8-4.0:1 on the page a user actually saw.
 */
export function readableOn(fg: string, bg: string, target = 4.5): string {
  return tintToContrast(fg, bg, target);
}

/**
 * SURFACE OVERRIDES a theme imposes on the palette.
 *
 * Luxury is a DARK theme: it repaints the page's surfaces regardless of which palette the trade
 * drew. Those values live here, not only in the CSS, because the contrast derivations above have to
 * know the surface a colour will actually land on. When this lived solely in the stylesheet the
 * palette still said bg:#ffffff at compute time, so every derived token was computed for the wrong
 * page — which is exactly how the luxury eyebrow bug happened.
 *
 * BaseLayout applies these AFTER the kit palette and the spec's own brand.colors, then derives the
 * contrast tokens from the result, so one set of numbers drives both the maths and the render.
 */
export const THEME_SURFACE: Record<string, Partial<Palette>> = {
  luxury: { bg: '#13161b', bgSoft: '#191d24', ink: '#eef1f5', muted: '#9aa6b3', line: '#2c333d' },
  // FORGE. A DARK industrial register — the datasheet `spec` theme taken to a cold graphite shop
  // floor, where the brand accent reads as the one hot thing (a forge glow). Cooler and darker than
  // luxury's charcoal so brushed-steel surfaces and an ember/amber/cyan accent both sit right.
  // Surface lives here, not in CSS alone, so the derived contrast tokens are computed for the dark
  // page (see the luxury-eyebrow note above). ink-on-bg #d6dbe2 on #0f1114 = 13.4:1.
  forge: { bg: '#0f1114', bgSoft: '#161a1f', ink: '#d6dbe2', muted: '#889099', line: '#282d34' },
  // WARM CHALK. The light counterpart to luxury, and the register this engine had none of: both
  // `minimal` and `classic` are cool/neutral. Surface is a warm off-white (NOT #ffffff) and ink is
  // a warm charcoal (NOT #000) — the warmth is the whole idea, so it cannot live in the CSS alone.
  // Derived with oklchToHex at L .97 / .22, hue 85 / 60, not eyeballed. ink-on-bg 15.97:1.
  chalk: { bg: '#f8f5ef', bgSoft: '#efebe2', ink: '#1f1915', muted: '#6f6761', line: '#dad7d0' },
};
export interface Style {
  display: string; body: string; mono: string; googleHref: string;
  palette: Palette; theme?: string; layout?: string; texture?: string;
  hero?: string; atmos?: string; imagery?: string; grid?: string; motion?: string; motif?: string; icon?: string;
}

const INTER = "'Inter', 'Segoe UI', system-ui, -apple-system, Roboto, Helvetica, Arial, sans-serif";
const MONO = "'Space Mono', ui-monospace, 'SF Mono', Menlo, Consolas, monospace";
const MONO_HREF = 'family=Space+Mono:wght@400;700';
const INTER_HREF = 'family=Inter:wght@400;450;500;600;700';
const g = (fams: string[]) => `https://fonts.googleapis.com/css2?${fams.join('&')}&display=swap`;

/** Type families. Fonts are real, loadable Google Fonts pairings. Keys match registry `type`. */
const TYPE: Record<string, Pick<Style, 'display' | 'body' | 'mono' | 'googleHref'>> = {
  // authority / craft trades — editorial serif carries "licensed expert"
  editorial: {
    display: "'Fraunces', Georgia, 'Times New Roman', serif", body: INTER, mono: MONO,
    googleHref: g(['family=Fraunces:opsz,wght@9..144,400;9..144,500;9..144,600;9..144,700', INTER_HREF, MONO_HREF]),
  },
  // mechanical trades — sturdy technical grotesque
  technical: {
    display: "'Space Grotesk', 'Arial Narrow', 'Segoe UI', system-ui, sans-serif", body: INTER, mono: MONO,
    googleHref: g(['family=Space+Grotesk:wght@500;600;700', INTER_HREF, MONO_HREF]),
  },
  // clean / architectural / outdoor trades — modern grotesque
  modern: {
    display: "'Bricolage Grotesque', 'Segoe UI', system-ui, -apple-system, sans-serif", body: INTER, mono: MONO,
    googleHref: g(['family=Bricolage+Grotesque:opsz,wght@12..96,400..700', INTER_HREF, MONO_HREF]),
  },
};

interface RegTrade {
  match?: string; type: string; types?: string[]; themes: string[]; layouts?: string[]; textures?: string[];
  heroes?: string[]; atmospheres?: string[]; imagery?: string[]; grids?: string[]; motions?: string[]; motif?: string; icon?: string; why: string; palettes: Partial<Palette>[];
}
const REG = registry as unknown as { neutrals: Palette; trades: RegTrade[]; default: RegTrade };

/**
 * Stable, dependency-free hash. Same seed always yields the same look.
 * djb2-xor + a murmur3-style avalanche finalizer: plain djb2 %2/%3 clusters badly on similar
 * inputs (every domain ends ".com"), which had three different plumbers landing on the SAME
 * palette. The finalizer spreads the bits so small palette counts distribute evenly.
 * MUST stay identical to _hash() in tools/stylekit.py (there is a test for that).
 */
function hash(s: string): number {
  let h = 5381;
  for (let i = 0; i < s.length; i++) h = (((h << 5) + h) ^ s.charCodeAt(i)) >>> 0;
  h ^= h >>> 16; h = Math.imul(h, 0x7feb352d) >>> 0;
  h ^= h >>> 15; h = Math.imul(h, 0x846ca68b) >>> 0;
  h ^= h >>> 16;
  return h >>> 0;
}

export function tradeFor(niche: any): RegTrade {
  const c = `${niche?.category ?? ''} ${niche?.noun ?? ''} ${niche?.plural ?? ''}`.toLowerCase();
  return REG.trades.find((t) => t.match && new RegExp(t.match, 'i').test(c)) ?? REG.default;
}

/**
 * Resolve the site's art direction.
 * SIX INDEPENDENT AXES, each on its own seed (the bare domain, then '#theme', '#layout',
 * '#texture', '#hero', '#atmos'). Independence is the point: seeded off one number, palette 2
 * would always arrive with theme 2 and layout 2, so a trade could only ever produce as many looks
 * as it has palettes. Separate seeds multiply them — plumbing is 5 x 3 x 3 x 3 x 3 x 2 = 810.
 *
 * WHY hero + atmos exist: the first four axes only ever RECOLOURED one fixed composition. Every
 * site the factory built shipped the same hero (text left, tilted media right) under the same
 * hardcoded 115deg diagonal, so the output still read as one template in different paint. The hero
 * is the most identity-defining element on the page; leaving it fixed capped how different two
 * sites could ever look, no matter how many palettes we added.
 *
 * @param niche the trade vocabulary (spec.niche)
 * @param seed  a stable per-site string (the domain). Two sites in the SAME trade with different
 *              domains get different — but equally valid — art direction, so the factory never
 *              stamps out twins. Omit and the trade seeds it (still deterministic).
 */
export function styleFor(niche: any, seed = ''): Style {
  const t = tradeFor(niche);
  const s = String(seed || `${niche?.category ?? ''}${niche?.noun ?? ''}` || 'siteforge');
  const layouts = t.layouts?.length ? t.layouts : ['stack'];
  const textures = t.textures?.length ? t.textures : ['none'];
  const heroes = t.heroes?.length ? t.heroes : ['split'];
  const atmospheres = t.atmospheres?.length ? t.atmospheres : ['weave'];
  const imagery = t.imagery?.length ? t.imagery : ['natural'];
  const grids = t.grids?.length ? t.grids : ['even'];
  const motions = t.motions?.length ? t.motions : ['none'];
  // TYPE REGISTER. A researched trade pins one (`type`) because type carries the register and
  // randomising it would make one trade read inconsistently. The DEFAULT trade instead offers
  // `types[]`: an unmatched business has no researched register to pin, and giving every unknown
  // the same editorial serif is why a machine shop and a bakery came out identical.
  const types = t.types?.length ? t.types : [t.type];
  const type = types[hash(s + '#type') % types.length];
  return {
    ...(TYPE[type] ?? TYPE.editorial),
    palette: { ...REG.neutrals, ...t.palettes[hash(s) % t.palettes.length] } as Palette,
    theme: t.themes[hash(s + '#theme') % t.themes.length],
    layout: layouts[hash(s + '#layout') % layouts.length],
    texture: textures[hash(s + '#texture') % textures.length],
    hero: heroes[hash(s + '#hero') % heroes.length],
    atmos: atmospheres[hash(s + '#atmos') % atmospheres.length],
    imagery: imagery[hash(s + '#imagery') % imagery.length],
    grid: grids[hash(s + '#grid') % grids.length],
    motion: motions[hash(s + '#motion') % motions.length],
    motif: t.motif,
    // The service-card glyph. An SVG name from Icon.astro, NOT an emoji: emoji are a font,
    // so they render as a different picture per OS and ignore the palette entirely.
    icon: t.icon ?? 'check',
  };
}
