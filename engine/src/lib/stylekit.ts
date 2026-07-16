/**
 * STYLE KIT — the factory's automatic art direction.
 *
 * Picks a trade-appropriate premium look (type + palette + theme + motif) for EVERY site with
 * no per-site work, so premium is the DEFAULT output of the generator. A spec always wins:
 * brand.fonts / brand.colors / brand.theme / brand.motif override anything here.
 *
 * WHY IT IS NOT JUST "plumbing = blue"
 * ------------------------------------
 * Trade colour conventions are real and worth respecting — but the naive mapping is exactly how
 * you build 100 interchangeable sites, which is the doorway pattern this factory exists to avoid.
 * The research says both things at once:
 *
 *   - Blue reads as water/trust for plumbing — and is "the most overused colour for plumbing".
 *   - HVAC splits red (heat) / blue (cool). Green is the standard in the "green industry"
 *     (lawn, landscaping); emerald signals pet/child-safe in pest control. Red = emergency,
 *     used sparingly. Black + a bright accent reads premium.
 *   - The recurring expert advice: cool colours signal trust, but STAND OUT rather than blend in.
 *     (hookagency.com/blog/website-color-schemes-2020, contractormarketingpros.net,
 *      launchadvisor.co/guides/warm-vs-cool-brand-colors-lawn-care-landscaping,
 *      cubecreative.design/blog/pest-control-marketing/color-psychology-exterminators)
 *
 * So each trade maps to a semantic FAMILY with SEVERAL valid palettes/themes, and the individual
 * site picks one deterministically from a hash of its own domain. Result: every site is
 * on-convention (a plumber never looks like a florist) but two plumbers are never twins.
 * Deterministic = the same site rebuilds to the same look forever; no runtime API, no cost.
 */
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

/** Type families. Fonts are real, loadable Google Fonts pairings. */
type TypeKey = 'editorial' | 'technical' | 'modern';
const TYPE: Record<TypeKey, Pick<Style, 'display' | 'body' | 'mono' | 'googleHref'>> = {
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

/** Palette shorthand — the four brand colours; neutrals default unless a trade wants a tint. */
const pal = (primary: string, primaryDark: string, accent: string, accentDark: string,
             o: Partial<Palette> = {}): Palette => ({
  primary, primaryDark, accent, accentDark,
  ink: o.ink ?? '#16202b', muted: o.muted ?? '#5b6a78', line: o.line ?? '#e2e8f0',
  bg: o.bg ?? '#ffffff', bgSoft: o.bgSoft ?? '#f4f8fa',
});

interface Trade {
  match: RegExp; type: TypeKey; palettes: Palette[]; themes: string[]; motif?: string;
  /** why this direction — the researched convention this trade is anchored to */
  why: string;
}

/* The registry. Order matters: first match wins, so specific trades precede broad ones. */
const TRADES: Trade[] = [
  { match: /garage|overhead door/, type: 'technical', motif: 'garage-door',
    why: 'mechanical trade: industrial slate + a signal accent; door motif is literal',
    themes: ['signature', 'bold'],
    palettes: [pal('#2b3a4a', '#1d2833', '#d84f2f', '#b23f22', { bgSoft: '#f5f7f9' }),
               pal('#2f3742', '#1b2029', '#e8912f', '#bd6d14', { bgSoft: '#f5f6f8' })] },

  { match: /plumb|drain|sewer|pipe|water heater|leak/, type: 'editorial',
    why: 'water reads blue — but generic plumber-blue is the most overused look in the trade, so these are deliberately deeper/warmer blues with a warm counter-accent',
    themes: ['signature', 'classic', 'minimal'],
    palettes: [pal('#0b4f6c', '#083b52', '#e07a3f', '#c2632a'),
               pal('#25455e', '#16303f', '#c9762f', '#a55c1f'),
               pal('#123a4d', '#0b2733', '#d99a3f', '#b57a24')] },

  { match: /hvac|heating|cooling|air condition|furnace|ac repair/, type: 'editorial',
    why: 'HVAC convention splits red (heat) / blue (cool) — cool base with a warm ember accent carries both',
    themes: ['signature', 'bold'],
    palettes: [pal('#12496b', '#0c3450', '#e2603c', '#bd4726'),
               pal('#0f4a54', '#093239', '#d94f3d', '#b33a2a')] },

  { match: /lawn|landscap|tree|garden|yard|mow|irrigation|sod|snow plow/, type: 'modern',
    why: 'green is the standard of the "green industry" — healthy grass / nature; warm accent keeps it from going flat',
    themes: ['minimal', 'playful', 'signature'],
    palettes: [pal('#1f5135', '#143523', '#e0a13f', '#bd7f22', { bgSoft: '#f4f7f4' }),
               pal('#4a5d32', '#31401f', '#d1743c', '#ab5526', { bgSoft: '#f6f7f3' }),
               pal('#116343', '#0a4530', '#d9a441', '#b3801f', { bgSoft: '#f3f8f5' })] },

  { match: /pest|exterminat|termite|rodent|wildlife|mosquito/, type: 'modern',
    why: 'emerald/leaf green signals pet- and child-safe treatment; blue-green also reads clinical/professional',
    themes: ['minimal', 'signature'],
    palettes: [pal('#146b4a', '#0c4a33', '#e09a3c', '#b87422', { bgSoft: '#f3f8f5' }),
               pal('#12525c', '#0a373e', '#dd7a3a', '#b45a22', { bgSoft: '#f3f7f8' })] },

  { match: /electric|wiring|panel|generator|lighting/, type: 'technical',
    why: 'red is the electrical trade colour and black + a bright accent reads premium; amber carries "live current" without the caution-tape cliché',
    themes: ['bold', 'luxury', 'signature'],
    palettes: [pal('#22262b', '#14171a', '#f0a91f', '#c9860c', { bgSoft: '#f5f6f7' }),
               pal('#1c2b3a', '#111c26', '#f5b62c', '#cc8f12', { bgSoft: '#f4f6f8' })] },

  { match: /roof|gutter|siding|chimney/, type: 'technical',
    why: 'durability trade: shingle slate/charcoal with a brick-red or orange accent',
    themes: ['bold', 'classic'],
    palettes: [pal('#39434d', '#242c34', '#c1452f', '#9c3421', { bgSoft: '#f5f6f7' }),
               pal('#2e3640', '#1c222a', '#e0742c', '#b8551a', { bgSoft: '#f5f6f8' })] },

  { match: /window|glass|door install|screen/, type: 'modern',
    why: 'clean/architectural: daylight blues with a warm sand accent',
    themes: ['minimal', 'classic'],
    palettes: [pal('#223b6b', '#16274a', '#f0a53f', '#cf861f', { line: '#e5e9f0', bgSoft: '#f4f6fb' }),
               pal('#2b4a63', '#1a3040', '#d9a05b', '#b47c33', { bgSoft: '#f5f7f9' })] },

  { match: /pool|spa|hot tub/, type: 'modern',
    why: 'water-leisure reads aqua/cyan; sand or coral accent keeps it resort-like, not clinical',
    themes: ['minimal', 'playful'],
    palettes: [pal('#0e8a9e', '#095e6c', '#e0a355', '#b87f2c', { bgSoft: '#f2f9fa' }),
               pal('#0b6e8f', '#074a60', '#f2734f', '#c8512d', { bgSoft: '#f2f8fa' })] },

  { match: /clean|maid|janitor|carpet|pressure wash|window wash/, type: 'modern',
    why: 'cleanliness reads fresh blue/teal; a bright accent keeps it friendly rather than clinical',
    themes: ['playful', 'minimal'],
    palettes: [pal('#0e7490', '#0c5866', '#fb7185', '#e11d48', { bgSoft: '#f1f8fa' }),
               pal('#0284c7', '#075985', '#f59e0b', '#c2740a', { bgSoft: '#f0f7fd' })] },

  { match: /remodel|kitchen|bath|cabinet|floor|paint|tile|concrete|mason|deck|fence|counter/, type: 'modern',
    why: 'craft/high-ticket work: warm neutral base with brass or copper — reads considered, not commodity',
    themes: ['luxury', 'classic', 'minimal'],
    palettes: [pal('#2f3338', '#1c1f22', '#c08a3e', '#9a6a24', { bgSoft: '#f6f5f3' }),
               pal('#3a453f', '#242c27', '#c2703c', '#9c5324', { bgSoft: '#f5f6f4' })] },

  { match: /auto|car|mechanic|appliance|locksmith|tow|repair shop/, type: 'technical',
    why: 'mechanical/urgent: slate or charcoal with a decisive red/amber accent',
    themes: ['bold', 'signature'],
    palettes: [pal('#2b3a4a', '#1d2833', '#d84f2f', '#b23f22', { bgSoft: '#f5f7f9' }),
               pal('#2a2f36', '#181c21', '#eda32b', '#c07c10', { bgSoft: '#f5f6f7' })] },
];

/** Anything unenumerated: the trustworthy editorial default — never the bare system look. */
const DEFAULT_TRADE: Trade = {
  match: /.^/, type: 'editorial', themes: ['signature'],
  why: 'unenumerated trade — trustworthy editorial default',
  palettes: [pal('#0b4f6c', '#083b52', '#e07a3f', '#c2632a')],
};

/**
 * Stable, dependency-free hash. Same seed always yields the same look.
 * djb2-xor + a murmur3-style avalanche finalizer: plain djb2 %2/%3 clusters badly on similar
 * inputs (every domain ends ".com"), which had three different plumbers landing on the SAME
 * palette. The finalizer spreads the bits so small palette counts distribute evenly.
 */
function hash(s: string): number {
  let h = 5381;
  for (let i = 0; i < s.length; i++) h = (((h << 5) + h) ^ s.charCodeAt(i)) >>> 0;
  h ^= h >>> 16; h = Math.imul(h, 0x7feb352d) >>> 0;
  h ^= h >>> 15; h = Math.imul(h, 0x846ca68b) >>> 0;
  h ^= h >>> 16;
  return h >>> 0;
}

export function tradeFor(niche: any): Trade {
  const c = `${niche?.category ?? ''} ${niche?.noun ?? ''} ${niche?.plural ?? ''}`.toLowerCase();
  return TRADES.find((t) => t.match.test(c)) ?? DEFAULT_TRADE;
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
    ...TYPE[t.type],
    palette: t.palettes[hash(s) % t.palettes.length],
    theme: t.themes[hash(s + '#theme') % t.themes.length],
    motif: t.motif,
  };
}
