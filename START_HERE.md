# Start Here

Welcome — you're taking over running **SiteForge**. This is the 10-minute setup. Once
you're through it, **`HANDOFF.md`** is the full runbook for building and shipping sites.

## First steps

1. **Accept the GitHub invite** — check your email or https://github.com/notifications.
   You have **write** access to `tomcat955/siteforge`.

2. **Clone the repo:**
   ```
   git clone https://github.com/tomcat955/siteforge.git
   cd siteforge
   ```
   The active branch is **`scout`** (the default) — that's the latest work.

3. **Add the credentials file.** The owner sends you a file named `siteforge.env`.
   Rename it to **`.env`** and put it in the repo root (`siteforge/.env`).
   It's gitignored, so it won't get committed — **keep it that way, never commit or share it.**

4. **Install the toolchain:**
   - **Python 3.12** — the Python scripts are stdlib-only, nothing to `pip install`.
   - **Node + npm** — only for the site build. If `engine/node_modules` is missing,
     run `npm install` inside the `engine/` folder.

5. **Verify you're wired up** (needs no credentials, safe to run):
   ```
   python deploy/deploy.py preflight vegas-plumbing
   ```
   It lists anything missing. All green = you're ready.

## Then

- Read **`HANDOFF.md`** — the real, step-by-step pipeline (scout → spec → generate →
  build → deploy). Ignore `PIPELINE.md`'s `siteforge ...` CLI; it doesn't exist.
- Run `python tools/pipeline.py` and open http://localhost:8011 for a visual map of
  every stage and its command.
- The 5 sites under `sites/` (start with `vegas-plumbing`) are your worked examples.

## One thing to sort early

The content-generation step runs through **Claude Code subagents** (they write page copy
from a locked set of approved facts). You'll need your own Claude Code access for that
stage — worth confirming before you get there so it doesn't block you.

## Two cautions

- **`DataForSEO` and `Porkbun` cost real money** (scout API calls, and buying domains).
  Keep scout runs capped with `SCOUT_SPEND_CAP=<dollars>`, and **confirm with the owner
  before buying any domain.**
- **The scorer gate has no override.** If a site fails a gate, fix the page — don't try
  to force it live.
