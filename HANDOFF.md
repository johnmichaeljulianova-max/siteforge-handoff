# SiteForge — Operator Handoff

You're taking over running **SiteForge**: a pipeline that finds a local-service market
(the *Scout*), then generates, scores, and ships a small SEO website for it (the
*engine* + *deploy*). This doc is the operational spine — the single source of truth for
what you actually type. Deeper design lives in `PIPELINE.md`, `SCOUT.md`, `GROUNDING.md`,
but you can run everything from here.

> ⚠️ The `siteforge plan/spec/generate` CLI mentioned in `PIPELINE.md` **does not exist.**
> Every stage is a plain `python <script>`. Follow the commands in THIS file, not that one.

---

## 1. One-time setup

```bash
git clone https://github.com/tomcat955/siteforge.git
cd siteforge
```

- **Python 3.12** — every Python script is **stdlib-only**. There is nothing to
  `pip install` (no requirements.txt by design).
- **Node + npm** — only for the Astro build. The real app is in `engine/`. If
  `engine/node_modules` is missing, run `npm install` inside `engine/`.
- **`.env`** — the owner gives you a filled `.env` file. Drop it in the repo root
  (`siteforge/.env`). It is gitignored, so it never gets committed — **keep it that way,
  never commit or paste it anywhere.**

Verify you're wired up (needs no credentials):

```bash
python deploy/deploy.py preflight vegas-plumbing
```

That prints what's missing. Green = you're ready.

**Visual map while you work:** `python tools/pipeline.py` → open http://localhost:8011.
It shows every stage and the exact command behind it, and is the repo's de-facto runbook.

---

## 2. Credentials (in `.env`) — two of them spend real money

| Key | What it's for | Note |
|---|---|---|
| `DATAFORSEO_LOGIN` / `_PASSWORD` | Scout: real SERPs + search volume | **💵 costs money per call.** Balance IS the cap — see below |
| `OPENPAGERANK_KEY` | Scout: page-1 domain authority | free |
| `CENSUS_API_KEY` | Scout: demographics / truthfulness gate | free |
| `CLOUDFLARE_API_TOKEN` / `_ACCOUNT_ID` | Deploy: hosting (Pages) | can edit live sites — handle with care |
| `BREVO_API_KEY` / `BREVO_LIST_ID` | Lead form → email capture + owner alert | one list per site |
| `SENDER_EMAIL` / `OWNER_EMAIL` | verified sender + who gets lead alerts | not secret |
| `PORKBUN_API_KEY` / `_SECRET_API_KEY` | Domain registrar API | **💵 BUYS DOMAINS = real money.** Confirm with the owner before buying |

> **Money guardrail:** the Scout can fan out over hundreds of markets and every SERP is a
> charge. There's a hard spend cap — set `SCOUT_SPEND_CAP=<dollars>` in the environment
> before a run (e.g. `SCOUT_SPEND_CAP=2.00`), and it *raises* past that instead of
> draining the account. Everything the Scout fetches is cached to `scout/cache/`, so
> **re-running a hunt is free** — you only pay for each question once.

---

## 3. Ship a site — start to finish

New site called `<name>` (e.g. `reno-roofing`). Everything lives in `sites/<name>/`.

Steps 3–5 use the **shared** `engine/tools/*` scripts, which need `SITEFORGE_SITE` set to
the site's absolute path first:

- **PowerShell:** `$env:SITEFORGE_SITE = "C:\Users\thirt\siteforge\sites\<name>"`
- **git-bash:** `export SITEFORGE_SITE=/c/Users/thirt/siteforge/sites/<name>`

(`deploy.py build` sets this itself; you only set it by hand for generate/ledger/images/scorer.)

```bash
# 1. SCOUT — find/confirm a market.
python scout/site.py <input.json>        # a whole metro → one site verdict
#   ( or scout.py for one city×niche, or hunt.py to rank many candidates )
#   → winner + verdict lands in scout/out/site-*.json  (buildAuthorized: true = go)

# 2. SCAFFOLD — derive the spec, place it at sites/<name>/site-spec.json
python tools/plan.py scout/out/site-<metro>-<niche>.json <business-profile.json> \
       -o sites/<name>/site-spec.json
#   ( or copy an existing sites/*/site-spec.json and edit it — that's how the 5 live
#     sites were built ). Then add a sites/<name>/facts/ folder for that business's facts.

# 3. FACTS — validate the ledger (the source of truth all copy is checked against)
python engine/tools/ledger.py validate

# 4. CONTENT — per page: build the "cage", write JSON, then oracle-accept it
python engine/tools/generate.py pages           # list every page slug
python engine/tools/generate.py brief <slug>    # writes cage-<slug>.txt (allowed facts + rules)
#   → a Claude subagent reads the cage and produces <slug>.json (prose from approved facts only)
python engine/tools/generate.py accept <slug> <slug>.json   # gate: rejects any invented fact

# 5. MEDIA (optional) — honest charts + photos
python engine/tools/images.py                   # deterministic SVG charts from the ledger
python tools/genimages.py <name>                # photos → review sites/<name>/_review/ …
python tools/genimages.py <name> --wire         # … then place the approved ones

# 6. BUILD + SCORE — one command; the scorer gate is mandatory and has no override
python deploy/deploy.py build <name>

# 7. DEPLOY
python deploy/deploy.py preflight <name>
python deploy/deploy.py ship <name> --dry-run   # full rehearsal, uploads nothing
python deploy/deploy.py ship <name>             # live to Cloudflare Pages
python deploy/deploy.py wire <name>             # push env vars + attach the custom domain
python deploy/deploy.py ship <name>             # re-ship so env vars reach the live lead function
```

---

## 4. The two manual Cloudflare clicks (per site — unavoidable)

The Cloudflare API token **cannot** create a zone or write DNS records (a documented
Cloudflare limitation — don't waste time re-rolling the token trying to fix it). So for
each new domain, two clicks in the Cloudflare dashboard:

1. **Add the domain / create the zone** — "+ Add" → *Existing domain* → Free plan.
2. **Add two DNS records** — `CNAME @` and `CNAME www`, both → `<project>.pages.dev`,
   **Proxied**. (`<project>` = the domain's first label, e.g. `renogaragedoorco`.)

Everything else (Pages deploy, custom-domain attach, env vars, Brevo) the token does
automatically. Also: **the Cloudflare Pages project must exist before the first `ship`** —
`npx wrangler pages project create <project> --production-branch main`.

---

## 5. Rules that will block a ship (by design — this is a feature)

- **The scorer runs before every upload and has no override flag.** A site that fails
  COMPLIANCE, INTEGRITY, SEO, GROUNDING, or CONVERSION does not go live. Don't try to
  force it — fix the page.
- **No invented facts.** The generator can only write from facts in the ledger; the
  `accept` gate rejects any number, proper noun, or claim it wasn't given. If a required
  fact is missing, that's an RFI to resolve with the owner — not something to guess.
- **The phone number on the page must BE the tracking number.** A site with no tracked
  line earns nothing. `preflight` hard-blocks on this.

---

## 6. Where things are

| Path | What |
|---|---|
| `scout/` | market-finding scripts; outputs in `scout/out/`, paid results cached in `scout/cache/` |
| `sites/<name>/` | one site: `site-spec.json`, `facts/`, generated `content/pages/*.json`, `dist/` |
| `engine/` | the shared Astro app + `engine/tools/*` (ledger, generate, scorer, images) |
| `deploy/deploy.py` | build + score + ship + wire |
| `tools/` | `plan.py` (spec from scout), `genimages.py` (photos), `pipeline.py` (visual map), `batch.py` (many sites) |
| `factory-policy.json` | spend caps + license/operating defaults |

**Current active branch is `scout`** — that's the latest work; build from it.
The 5 existing sites (`vegas-plumbing`, `vegas-hvac`, `racine-plumbing`,
`waukesha-windows`, `renton-garage-door`) are your worked examples — copy their structure.
