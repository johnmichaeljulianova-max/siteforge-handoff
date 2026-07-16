/**
 * CONTRAST AUDIT — every palette in the trade registry, checked against WCAG AA.
 *
 *     node --experimental-strip-types engine/tools/contrast-audit.mjs [--quiet]
 *
 * Exits non-zero if any palette fails, so it can gate a build. tests/test_factory_workflow.py
 * runs it as part of the suite.
 *
 * WHY THIS EXISTS. The registry once shipped 26 of 27 palettes failing AA — the worst was the
 * call button drawing white text on #f5b62c amber at 1.81:1, i.e. an invisible CTA on the one
 * element the entire site exists to get clicked. Nothing caught it, because contrast was a
 * property of a hex someone eyeballed rather than something the build checked.
 *
 * It imports the SHIPPED functions from stylekit.ts rather than reimplementing luminance here: a
 * checker that reimplements the thing it checks can agree with itself while both are wrong.
 *
 * What it models, and why each one is the real surface a user sees:
 *   call button — .btn--call is a GRADIENT. Its lightest stop (--accent-fill mixed toward white
 *                 by --gloss) is the worst case for text, so we check that stop, not the flat
 *                 accent, which would flatter it.
 *   eyebrow     — .eyebrow paints the accent AS text on --bg (and on --bg-soft in soft sections),
 *                 where white is not an option and the raw vivid accent is unreadable.
 *   hero        — the hero paints #fff over a --primary gradient whose lightest stop IS --primary.
 */
import { contrast, inkOn, readableOn, accentFill, mix, GLOSS, THEME_SURFACE } from '../src/lib/stylekit.ts';
import reg from '../src/lib/stylekit.json' with { type: 'json' };

const AA = 4.5;              // normal text. The call button is 17.3px/600 — NOT "large text".
const quiet = process.argv.includes('--quiet');
const trades = [...reg.trades.map((t) => [t.match.split('|')[0], t]), ['(default)', reg.default]];

const rows = [];
let fail = 0;
for (const [name, t] of trades) {
  for (const [i, p] of t.palettes.entries()) {
    /*
      A palette is checked once PER THEME the trade can draw, because a theme can repaint the
      surface underneath it. Auditing the raw palette only was how the luxury eyebrow bug survived:
      every check passed against the palette's bg:#ffffff while luxury actually renders on #13161b,
      and all 8 luxury palettes sat at ~3.9:1 on the page a user would really see.
    */
    for (const theme of t.themes) {
      const pal = { ...reg.neutrals, ...p, ...(THEME_SURFACE[theme] ?? {}) };
      const fill = accentFill(pal.accent, pal.ink);
      const top = mix(fill, '#ffffff', GLOSS);
      const ink = inkOn(top, pal.ink);

      const checks = {
        'call button': Math.min(contrast(fill, ink), contrast(top, ink)),
        'eyebrow': contrast(readableOn(pal.accent, pal.bg), pal.bg),
        'eyebrow/soft': contrast(readableOn(pal.accent, pal.bgSoft), pal.bgSoft),
        'hero': contrast(pal.primary, '#ffffff'),
      };
      const bad = Object.entries(checks).filter(([, r]) => r < AA)
        .map(([k, r]) => `${k} ${r.toFixed(2)}:1`);
      if (bad.length) fail++;
      rows.push({ name, i: `${i}/${theme}`, accent: pal.accent, nudged: fill !== pal.accent, checks, bad });
    }
  }
}

if (!quiet) {
  console.log(`${'trade'.padEnd(10)} ${'#/theme'.padStart(11)}  accent    button   eyebrow  hero     verdict`);
  console.log('-'.repeat(72));
  for (const r of rows) {
    console.log(
      `${r.name.padEnd(10)} ${String(r.i).padStart(11)}  ${r.accent}${r.nudged ? '*' : ' '} ` +
      `${r.checks['call button'].toFixed(2).padStart(6)}:1 ${r.checks.eyebrow.toFixed(2).padStart(6)}:1 ` +
      `${r.checks.hero.toFixed(2).padStart(6)}:1  ${r.bad.length ? 'FAIL -- ' + r.bad.join('; ') : 'pass'}`);
  }
  console.log('-'.repeat(72));
  console.log(`${rows.length - fail}/${rows.length} palettes pass WCAG AA (${AA}:1)   ` +
              `* = fill nudged to reach it (${rows.filter((r) => r.nudged).length} of ${rows.length})`);
}

if (fail) {
  console.error(`\nCONTRAST GATE FAILED: ${fail} palette(s) below WCAG AA.`);
  for (const r of rows.filter((x) => x.bad.length)) console.error(`  ${r.name} #${r.i} ${r.accent}: ${r.bad.join('; ')}`);
  process.exit(1);
}
