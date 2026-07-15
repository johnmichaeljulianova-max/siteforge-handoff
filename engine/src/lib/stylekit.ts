/**
 * STYLE KIT — premium look by DEFAULT, chosen from the site's trade.
 *
 * The design system (global.css) is shared, but the premium TYPE + trade MOTIF used to be
 * per-site opt-ins (spec.brand.fonts / spec.brand.motif). That meant a freshly generated site
 * came out on the system font stack with no polish — i.e. the factory did NOT produce premium
 * sites by default. This kit closes that gap: every site resolves a trade-appropriate premium
 * pairing (+ motif) automatically, so premium is the DEFAULT output of the generator.
 *
 * A spec can still override wholesale via brand.fonts / brand.motif (see BaseLayout) — the kit
 * is the floor, not a ceiling. Fonts are real, loadable Google Fonts pairings.
 */
export interface Palette {
  primary: string; primaryDark: string; accent: string; accentDark: string;
  ink: string; muted: string; line: string; bg: string; bgSoft: string;
}
export interface Style {
  display: string;
  body: string;
  mono: string;
  googleHref: string;
  motif?: string;
  palette: Palette;
}

// Curated premium palettes — a tasteful default per style family so a color-less spec still
// ships premium color. A spec's own brand.colors override these per-key (see BaseLayout).
const P_EDITORIAL: Palette = {  // trustworthy teal + warm terracotta (authority trades)
  primary: '#0b4f6c', primaryDark: '#083b52', accent: '#e07a3f', accentDark: '#c2632a',
  ink: '#16202b', muted: '#5b6a78', line: '#e2e8f0', bg: '#ffffff', bgSoft: '#f4f8fa',
};
const P_TECHNICAL: Palette = {  // industrial slate + signal red (mechanical trades)
  primary: '#2b3a4a', primaryDark: '#1d2833', accent: '#d84f2f', accentDark: '#b23f22',
  ink: '#16202b', muted: '#5b6a78', line: '#e2e8f0', bg: '#ffffff', bgSoft: '#f5f7f9',
};
const P_MODERN: Palette = {  // architectural deep-blue + warm amber (clean trades)
  primary: '#223b6b', primaryDark: '#16274a', accent: '#f0a53f', accentDark: '#cf861f',
  ink: '#16202b', muted: '#5b6a78', line: '#e5e9f0', bg: '#ffffff', bgSoft: '#f4f6fb',
};

const INTER = "'Inter', 'Segoe UI', system-ui, -apple-system, Roboto, Helvetica, Arial, sans-serif";
const MONO = "'Space Mono', ui-monospace, 'SF Mono', Menlo, Consolas, monospace";
const MONO_HREF = 'family=Space+Mono:wght@400;700';
const INTER_HREF = 'family=Inter:wght@400;450;500;600;700';
const g = (fams: string[]) => `https://fonts.googleapis.com/css2?${fams.join('&')}&display=swap`;

/** Authority / craft trades (plumbing, HVAC, roofing, electrical): editorial serif display. */
const EDITORIAL: Style = {
  display: "'Fraunces', Georgia, 'Times New Roman', serif",
  body: INTER, mono: MONO, palette: P_EDITORIAL,
  googleHref: g(['family=Fraunces:opsz,wght@9..144,400;9..144,500;9..144,600;9..144,700', INTER_HREF, MONO_HREF]),
};

/** Mechanical trades (garage door, auto, appliance): sturdy technical grotesque display. */
const TECHNICAL: Style = {
  display: "'Space Grotesk', 'Arial Narrow', 'Segoe UI', system-ui, sans-serif",
  body: INTER, mono: MONO, palette: P_TECHNICAL,
  googleHref: g(['family=Space+Grotesk:wght@500;600;700', INTER_HREF, MONO_HREF]),
};

/** Clean/architectural trades (windows, remodeling, flooring): modern grotesque display. */
const MODERN: Style = {
  display: "'Bricolage Grotesque', 'Segoe UI', system-ui, -apple-system, sans-serif",
  body: INTER, mono: MONO, palette: P_MODERN,
  googleHref: g(['family=Bricolage+Grotesque:opsz,wght@12..96,400..700', INTER_HREF, MONO_HREF]),
};

/**
 * Resolve a premium style from the trade vocabulary. Keyword-matched (not exact strings) so it
 * degrades gracefully for trades we haven't enumerated — the fallback is still a premium kit,
 * never the bare system stack. Motif is attached only where it's genuinely on-theme.
 */
export function styleFor(niche: any): Style {
  const c = `${niche?.category ?? ''} ${niche?.noun ?? ''} ${niche?.plural ?? ''}`.toLowerCase();
  if (/garage|overhead door|door repair/.test(c)) return { ...TECHNICAL, motif: 'garage-door' };
  if (/window|glass|door install|remodel|floor|cabinet|paint|fence|deck/.test(c)) return MODERN;
  if (/auto|car|appliance|mechanic|locksmith|towing/.test(c)) return TECHNICAL;
  // Licensed home-service authority trades — plumbing, HVAC, roofing, electrical, drain,
  // water, pest, etc. — and any unenumerated trade → the editorial serif default.
  return EDITORIAL;
}
