# Deploy Setup — what I need from you to make a site earn

**Status:** the deploy chain is **built and proven in dry-run.** Preflight → build → score → attach lead endpoint → upload. It refuses to ship a site that can't earn.

Everything below is a credential or an account. **None of it is code.** Once these exist, `python deploy/deploy.py ship <site>` puts a site live.

---

## 🔴 1. THE TRACKING NUMBER — nothing else matters without this

> **A site with no tracking number earns $0 no matter how well it ranks.**
> The call happens, the contractor books the job, and **nobody pays us**, because nobody can prove the call came from us.

**And the number on the page must BE the tracked line.** The caller dials it → the network records it → it forwards to the contractor. If the site displays a different number, the call is invisible and unpaid. `preflight` hard-blocks on both.

**Two ways to get one:**

| Route | What you get | Trade-off |
|---|---|---|
| **From a network** (Service Direct / Marketcall / eLocal) | They issue a number per campaign. Simple. | **They own you.** Cut your payout or drop your account and you have no recourse — the numbers are theirs. |
| **🟢 Your own layer (Ringba)** | **You** own the numbers and the call data. Route each call to whoever pays most. | Small monthly cost. **But no single buyer can hold you hostage, and you can run several buyers at once.** |

**Recommendation: Ringba.** With 100 sites, being able to switch buyers *without touching a single website* is worth far more than the fee. (Colin's repo already had a Ringba client — that's the most valuable thing in it.)

**→ Get me ONE number to prove the chain. Then we scale.**

---

## 🟡 2. Accounts to open

| # | What | Where | Why |
|---|---|---|---|
| 1 | **Cloudflare** (free) | `dash.cloudflare.com` | Hosting. Free tier, unlimited bandwidth, global CDN. Need: **API token** + **Account ID** |
| 2 | **Brevo** (free tier) | `brevo.com` | Form → lead capture + instant owner alert. Need: **API key**, a **list ID**, a **verified sender email** |
| 3 | **Ringba** | `ringba.com` | Call tracking (see above) |
| 4 | **A pay-per-call network** | Service Direct / Marketcall / eLocal | Somebody to buy the calls |
| 5 | **Domain registrar** | Namecheap / Cloudflare Registrar | ~$12/yr each. **Register early — domain age accrues whether the site is finished or not.** |
| 6 | 🔴 **DataForSEO** *(scout, not deploy)* | `dataforseo.com` | Real SERPs + **real domain authority**. **This is now the scout's blocking dependency** — see below. |

---

## 🔴 3. DataForSEO — the scout can no longer honestly recommend a market without it

The scout used to grade page-1 competitors by the **shape of their URL**. It called
`infinityroofing.com/wi/service-areas/waukesha/windows` **BEATABLE** — because the URL
*looks* like a templated city page. But **Infinity Exteriors is a real, established
company.** A thin *page* on a *strong domain* is nothing like a thin page on
`sturtevant-wi.peoplesplumbinghouston.com`. The model was guessing on exactly the slots
that decide whether a market is winnable.

That's fixed — the scout now takes real link data and **fails closed without it**. An
unmeasured slot is no longer scored as a free win. The consequence is blunt:

> **The board's "3.7x WALKOVER" was fiction.** With nothing measured, no market on our
> current board clears a confident build. The scout is now telling us the truth: *it
> does not know yet.*

**What the key buys is the deletion of a guess**, not a nicer number.

**Two env vars:**
```bash
SCOUT_PROVIDER=dataforseo
DATAFORSEO_LOGIN=...
DATAFORSEO_PASSWORD=...
```
Without them the scout falls back to fixtures and **says so, loudly, in its output**
(`AUTHORITY COVERAGE: 0%`).

**What it will actually cost** — I'm not going to quote you a price I haven't verified.
Here is the **exact call count**, so you can multiply it by whatever their rate card says:

| Call | When | Count for a 500-market hunt |
|---|---|---|
| SERP (live advanced) | once per keyword | **~500** |
| Backlinks summary | once per **unique root domain**, then cached forever | **~1,500** (page-1 domains repeat heavily across a metro) |
| Search volume | batched, many keywords per call | **~50** |

Everything is cached to `scout/cache/` on first fetch, so **re-running a hunt is free** —
we only ever pay for a question once. Start with a **small deposit** and run one metro.

---

## The env vars

Set these and `preflight` goes green:

```bash
CLOUDFLARE_API_TOKEN=...      # Cloudflare -> My Profile -> API Tokens -> "Edit Cloudflare Workers"
CLOUDFLARE_ACCOUNT_ID=...     # right sidebar of the Cloudflare dashboard
BREVO_API_KEY=...             # Brevo -> SMTP & API -> API Keys
BREVO_LIST_ID=...             # Brevo -> Contacts -> Lists (a number)
OWNER_EMAIL=...               # who gets the instant "NEW LEAD" alert
SENDER_EMAIL=...              # a sender address VERIFIED in Brevo
```

And per site, in `site-spec.json`:
```json
"phone": {
  "display":        "(262) 555-0142",
  "trackingNumber": "(262) 555-0142"    <- MUST be identical. It IS the tracked line.
}
```

---

## What happens when you run it

```
python deploy/deploy.py preflight <site>     # what's missing (no creds needed)
python deploy/deploy.py ship <site> --dry-run # full rehearsal
python deploy/deploy.py ship <site>           # live
```

**The order is not negotiable:** the **scorer runs before the upload, every time.** A site failing COMPLIANCE, INTEGRITY or GROUNDING does not ship — and **there is no override flag**, because the entire point of a gate is that you can't argue with it at 2am.

---

## The one-site plan

**Don't ship 100. Ship one.**

Every number in every model we built today is a **guess** — click-through rate, time-to-rank, visitor→call rate, billable share. **One live site turns all four into measurements.** Then the other 99 get built on data instead of on my assumptions.

**Fastest path:** Cloudflare + Brevo + **one Ringba number** + one domain → ship the best market off the hunt → wait → measure.

**And register domains early regardless.** They age whether we've built on them or not. Plant the potatoes.
