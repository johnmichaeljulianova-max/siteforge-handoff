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
export interface Style {
  display: string; body: string; mono: string; googleHref: string;
  palette: Palette; theme?: string; motif?: string;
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

interface RegTrade { match?: string; type: string; themes: string[]; motif?: string; why: string; palettes: Partial<Palette>[]; }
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
 * @param niche the trade vocabulary (spec.niche)
 * @param seed  a stable per-site string (the domain). Two sites in the SAME trade with different
 *              domains get different — but equally valid — palettes/themes, so the factory never
 *              stamps out twins. Omit and the trade itself seeds it (still deterministic).
 */
export function styleFor(niche: any, seed = ''): Style {
  const t = tradeFor(niche);
  const s = String(seed || `${niche?.category ?? ''}${niche?.noun ?? ''}` || 'siteforge');
  return {
    ...(TYPE[t.type] ?? TYPE.editorial),
    palette: { ...REG.neutrals, ...t.palettes[hash(s) % t.palettes.length] } as Palette,
    theme: t.themes[hash(s + '#theme') % t.themes.length],
    motif: t.motif,
  };
}
