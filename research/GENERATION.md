# Content generation — the reusable loop (subagent-driven)

Chosen: generation is driven by CLAUDE SUBAGENTS (no API key, same writer that produced
vegas, fans out across pages). The orchestrator spawns a writer per page; the ledger
oracle disposes. PROVEN end-to-end on the Paradise page (537 words, grounded, passes the
doorway gate).

## The loop, per page
1. `SITEFORGE_SITE=<site> python engine/tools/generate.py brief <slug>`
   -> builds THE CAGE: the ONLY facts this page may use (relevant_facts withholds the
   rest), plus the hard rules. The primary city == the homepage (index).
2. Spawn a writer SUBAGENT with the cage as its prompt. It returns STRICT page JSON
   (h1/heroSub/title/description/blocks with [F-...] tags). It may use ONLY the caged facts.
3. `SITEFORGE_SITE=<site> python engine/tools/generate.py accept <slug> <json>`
   -> THE ORACLE GATE. Rejects the page unless every number + proper noun traces to a fact
   (check_prose) AND it makes no contractor claim (banned-phrase scan). Installs to
   content/pages/<slug>.json only if clean. The writer proposes; the ledger disposes.
4. Floor: Build + Score. The scorer's doorway + phantom-citation + local-substance gates
   confirm the page is genuinely city-specific and every citation resolves.

## Page list for a site
`generate.py pages` -> index, <each city>, <each service>, about, contact.

## Amortization (the bulk lever)
Facts are shared (per-trade niche pack + per-city Census, reused by every trade in that
city). Review amortizes the same way: approve a per-trade claim/image ONCE, it clears for
every site of that trade. So bulk generation = for each site, for each page: brief ->
subagent -> accept. Cages and oracle are deterministic and free; only the writing fans out.

## Why this is safe
The cage is the product; the prose is cheap. A writer that never SEES an ungrounded fact
cannot repeat one, and `accept` blocks anything that slips through. This is GROUNDING.md
Layers 0 (cage) + the number/proper-noun oracles, made a repeatable tool.
