# SiteForge — Health Report & Roadmap

**Date:** 2026-07-16 · **Branch:** `premium-redesign` (6 commits, **nothing pushed**)
See `PREMIUM_UPGRADE_REPORT.md` for the feature list; this file is the health scan + what's next.

---

## 1. Health scan — how everything is performing

Everything ran was **green**, and the one defect found was **fixed**.

| Check | Result |
|-------|--------|
| Factory test suite (`tests/test_factory_workflow.py`) | ✅ **22/22 pass** |
| Scout authority test | ✅ runs clean |
| Fact ledgers (`ledger.py validate`) | ✅ **VALID** — vegas-plumbing 69, vegas-hvac 72, renton 75 facts |
| Quality gate — vegas-plumbing | ✅ **PASS** (3 warnings) |
| Quality gate — renton-garage-door | ✅ **PASS** (0 warnings) |
| Quality gate — vegas-hvac | ⚠️ **BLOCKED** — 24 blockers, **all CONVERSION** (placeholder phone; not a code defect) |
| Browser scan — all 16 vegas-plumbing pages | ✅ **16/16 clean** (HTTP 200, 0 console/asset errors) |
| Browser scan — all 6 design themes | ✅ **6/6 clean** (no errors, all components render) |
| Browser scan — renton (palette + garage-door motif) | ✅ clean |

**Defect found & fixed:** a **duplicate `[data-theme="bold"]` block** — a collaborator's commit
(`09dc30b`) already added a bold theme + the `data-theme` hook, and a later commit added a second,
weaker bold block. Removed the duplicate, kept the stronger one, re-verified (`378f84d`).

**Performance posture:** static Astro output, SVG charts (a few KB), lazy images, tiny JS. The one
runtime cost added is the Google-Fonts webfonts (mitigated with `display=swap` + preconnect). Core
Web Vitals posture is strong. Every rendered number traces to a cited fact (honest by construction).

---

## 2. ⚠️ Important: this is a shared branch

Commit `09dc30b` is by a **collaborator** (johnmichaeljulianova-max) who is **also working on this
branch/repo** — they built a theme system + bold theme in parallel with ours (hence the duplicate).
**Before pushing, coordinate with them** so the work merges cleanly and nobody re-duplicates.

---

## 3. Site status

| Site | Design | Content | Ships? |
|------|--------|---------|--------|
| **vegas-plumbing** | ✅ premium | ✅ 16 pages | ✅ ready (needs CF token) |
| **renton-garage-door** | ✅ premium | ✅ 12 pages | ✅ ready (needs CF token) |
| **vegas-hvac** | ✅ premium | ✅ 12 pages | ❌ needs a **real phone number** |
| racine-plumbing | (auto premium) | ❌ none | ❌ needs content generated |
| waukesha-windows | (auto premium) | ❌ none | ❌ needs content generated |

---

## 4. Roadmap — what to do next

### Now (unblock + ship) — needs Sir Tom
1. **Real HVAC phone number** → unblocks vegas-hvac (`sites/vegas-hvac/site-spec.json` → `business.phone`).
2. **Valid Cloudflare API token** → the one in `.env` is invalid; required to deploy.
3. **Coordinate with the collaborator**, then `git push -u origin premium-redesign` and open a PR.
4. Ship: `python deploy/deploy.py ship vegas-plumbing --dry-run` → `ship`. Repeat for renton, then hvac.

### Next (finish the portfolio)
5. **Generate content for the 2 empty stubs** (racine-plumbing, waukesha-windows) via the
   scout→plan→generate pipeline (Census/DataForSEO valid; free path exists). They'll be premium
   automatically (style kit + Minimal auto-fit for windows).
6. **Optional copy fix:** vegas-hvac has a non-blocking stat contradiction ("41%" vs "50%"
   owner-occupancy on two pages) — worth cleaning when touching its content.

### Then (scale the factory)
7. **Auto-run `images.py` + `stats.py` in the build** (`deploy.py build`) so new sites get charts +
   stat strips without a manual step.
8. **Assign default themes per trade** in `stylekit.ts` (e.g. windows→Minimal, high-ticket→Luxury) so
   a new site auto-picks a fitting style.
9. **Theme/style gallery page** to preview all six styles when choosing one for a new site.
10. Add motifs/themes as new trades come in (the `[data-theme]` / `[data-motif]` pattern scales).

### Housekeeping
11. Move `siteforge.env` out of `Downloads` (plaintext live keys); regenerate the dead OpenPageRank key.
12. Once merged, delete the local scratch preview servers / temp render scripts (they're outside the repo).
