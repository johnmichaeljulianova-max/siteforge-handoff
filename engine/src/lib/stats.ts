/**
 * Headline stat strip data. Populated by engine/tools/stats.py from the fact ledger and laid
 * into src/content/stats.json by tools/assemble.py at build time. Resilient: if a site tags no
 * headline facts, the file is absent, the glob is empty, and the strip renders nothing.
 */
export interface Stat { value: string; unit?: string; label: string; source?: string; }

const mods = import.meta.glob('../content/stats.json', { eager: true });
const data = (Object.values(mods)[0] as any)?.default as { heading?: string; items?: Stat[] } | undefined;

export const statHeading: string = data?.heading ?? 'By the numbers';
export const stats: Stat[] = data?.items ?? [];
