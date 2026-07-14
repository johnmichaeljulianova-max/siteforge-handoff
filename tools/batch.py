#!/usr/bin/env python
"""
BATCH — the factory floor. Turns "we can build a site" into "we can build a hundred."

    python tools/batch.py status                 # where every site is
    python tools/batch.py run                    # advance every site as far as it can go
    python tools/batch.py work                   # what agent work is pending (the expensive bit)

STATE MACHINE (per site).  Deterministic stages run here; the two AGENT stages emit
work orders. A site that fails a gate is KILLED and costs nothing downstream -- which is
the entire economics of doing this 100 times:

    QUEUED -> SCOUTED -> PLANNED -> FACTS -> GENERATED -> AUDITED -> SCORED -> READY
                  |          |         |          |           |         |
                  +----------+---------+----------+-----------+---------+--> KILLED (reason)

THE AMORTISATION THAT MAKES 100 SITES POSSIBLE
-----------------------------------------------
A naive build is 100 sites x ~5 towns = 500 city fact packs. Brutal.
But a city fact is one of two kinds:

  GENERIC  "median Caledonia home built 1978"      -> true for EVERY trade in that town
  TRADE    "half of Caledonia is on septic"        -> plumbing only

So the fact store is layered, and the generic layer is researched ONCE PER TOWN and
reused by every niche we ever build there:

    facts/niche/<trade>.json              once per TRADE, forever
    facts/region/<metro>.json             once per METRO (climate, state code, water)
    facts/city/<state>/<city>.json        once per TOWN  <- shared by every trade
    facts/city/<state>/<city>.<trade>.json  thin trade layer per town

Build plumbing + roofing + HVAC in one metro and you research the towns ONCE.
That is the difference between feasible and not.
"""
import json, os, re, sys, io, subprocess
from collections import defaultdict

if __name__ == "__main__":          # a LIBRARY must never rewrap stdout
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORTFOLIO = os.path.join(ROOT, "portfolio.json")
FACTS = os.path.join(ROOT, "facts")          # the SHARED, amortised fact store

STAGES = ["QUEUED", "SCOUTED", "PLANNED", "FACTS", "GENERATED", "AUDITED", "SCORED", "READY", "DEFERRED", "ERROR", "KILLED"]


def load():
    if not os.path.exists(PORTFOLIO):
        return {"sites": []}
    return json.load(open(PORTFOLIO, encoding="utf-8"))


def save(p):
    json.dump(p, open(PORTFOLIO, "w", encoding="utf-8"), indent=2, ensure_ascii=False)


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


# ---------------------------------------------------------------- fact store
def niche_pack(trade):
    return os.path.join(FACTS, "niche", f"{slug(trade)}.json")

def region_pack(metro):
    return os.path.join(FACTS, "region", f"{slug(metro)}.json")

def city_pack(state, city):
    return os.path.join(FACTS, "city", state.lower(), f"{slug(city)}.json")

def city_trade_pack(state, city, trade):
    return os.path.join(FACTS, "city", state.lower(), f"{slug(city)}.{slug(trade)}.json")


def missing_facts(site):
    """What still needs researching -- and CRUCIALLY, what does NOT because another
    site already paid for it."""
    need, have = [], []
    t, m = site["niche"], site["metro"]
    (need if not os.path.exists(niche_pack(t)) else have).append(("niche", t, niche_pack(t)))
    (need if not os.path.exists(region_pack(m)) else have).append(("region", m, region_pack(m)))
    for c in site.get("cities", []):
        st = c["state"]
        for kind, path, label in [
            ("city",       city_pack(st, c["name"]),              f"{c['name']}, {st}"),
            ("city-trade", city_trade_pack(st, c["name"], t),     f"{c['name']} / {t}"),
        ]:
            (need if not os.path.exists(path) else have).append((kind, label, path))
    return need, have


# ---------------------------------------------------------------- stages
def advance(site, p):
    """Push one site as far down the pipeline as it can go without an agent."""
    s = site["status"]

    if s == "QUEUED":
        if not site.get("serpFile") or not os.path.exists(os.path.join(ROOT, site["serpFile"])):
            site["status"] = "DEFERRED"
            site["reason"] = "NEEDS_DATA: no SERP artifact"
            return "DEFERRED"
        r = subprocess.run([sys.executable, os.path.join(ROOT, "scout", "site.py"),
                            os.path.join(ROOT, site["serpFile"])],
                           capture_output=True, text=True, cwd=ROOT)
        out = os.path.join(ROOT, "scout", "out",
                           "site-" + slug(site["metro"].split(",")[0] + "-" + site["niche"]) + ".json")
        if not os.path.exists(out):
            site["status"] = "ERROR"
            site["reason"] = "Scout process produced no artifact"
            return "ERROR"
        v = json.load(open(out, encoding="utf-8"))
        site["scout"] = {"verdict": v["verdict"], "ev": [v["evLow"], v["evHigh"]],
                         "pages": len(v["pages"]), "dropped": len(v["dropped"]),
                         "economicsStatus": v.get("economicsStatus"),
                         "monetization": v.get("monetization", {})}
        site["cities"] = [{"name": pg["city"].split(",")[0], "state": pg["city"].split(",")[-1].strip()}
                          for pg in v["pages"]]
        if not v.get("buildAuthorized", v["verdict"] in ("GO", "GO-EXPERIMENT")):
            if v["verdict"] in ("NEEDS_DATA", "DEFERRED"):
                site["status"] = "DEFERRED"
                site["reason"] = f"scout {v['verdict']}: {v['why'][:120]}"
                return "DEFERRED"
            site["status"] = "KILLED"
            site["reason"] = f"scout hard NO-GO: {v['why'][:120]}"
            return "KILLED"
        site["scoutFile"] = os.path.relpath(out, ROOT)
        site["status"] = "SCOUTED"
        return "SCOUTED"

    if s == "SCOUTED":
        site["status"] = "PLANNED"          # plan.py runs here in the real pipeline
        return "PLANNED"

    if s == "PLANNED":
        need, have = missing_facts(site)
        site["factsNeeded"] = len(need)
        site["factsReused"] = len(have)
        if need:
            return f"waiting: {len(need)} fact pack(s) to research ({len(have)} reused free)"
        site["status"] = "FACTS"
        return "FACTS"

    if s == "FACTS":
        return f"waiting: generate {len(site.get('cities', [])) + 5} pages (agent work)"

    if s in ("GENERATED", "AUDITED"):
        return "waiting: audit/score (deterministic, run tools/audit.py + tools/scorer.py)"

    return s


def cmd_status(p):
    bar = "=" * 88
    print(bar)
    print("  PORTFOLIO")
    print(bar)
    by = defaultdict(list)
    for s in p["sites"]:
        by[s["status"]].append(s)
    print(f"  {'SITE':30s} {'STATUS':10s} {'SCOUT':8s} {'FACTS':>14s}  NOTE")
    print("  " + "-" * 84)
    for s in p["sites"]:
        need = s.get("factsNeeded", "?")
        reuse = s.get("factsReused", 0)
        sc = s.get("scout", {}).get("verdict", "-")
        note = s.get("reason", "")[:30]
        print(f"  {s['name']:30s} {s['status']:10s} {sc:8s} "
              f"{str(need) + ' new / ' + str(reuse) + ' reused':>14s}  {note}")
    print("  " + "-" * 84)
    live = [s for s in p["sites"] if s["status"] not in ("KILLED", "ERROR", "DEFERRED")]
    killed = [s for s in p["sites"] if s["status"] == "KILLED"]
    deferred = [s for s in p["sites"] if s["status"] == "DEFERRED"]
    errors = [s for s in p["sites"] if s["status"] == "ERROR"]
    ready = [s for s in p["sites"] if s["status"] == "READY"]
    print(f"  {len(p['sites'])} sites   {len(live)} active   {len(deferred)} deferred   {len(killed)} hard-rejected   {len(errors)} errors   {len(ready)} ready")
    if killed:
        print()
        print("  KILLED BY THE GATES (cost us nothing -- no facts, no generation, no domain):")
        for s in killed:
            print(f"    X {s['name']:28s} {s.get('reason','')[:56]}")
    print(bar)


def cmd_work(p):
    """The expensive stages. Shows exactly what agent work is pending -- and what we get free."""
    all_need = defaultdict(list)
    reused = 0
    for s in p["sites"]:
        if s["status"] in ("KILLED", "ERROR", "DEFERRED", "QUEUED"):
            continue
        need, have = missing_facts(s)
        reused += len(have)
        for kind, label, path in need:
            all_need[kind].append((label, path, s["name"]))

    bar = "=" * 88
    print(bar)
    print("  PENDING AGENT WORK  (the expensive stage -- everything else is free)")
    print(bar)
    total = 0
    for kind in ("niche", "region", "city", "city-trade"):
        items = all_need.get(kind, [])
        # dedupe: two sites in the same metro need the SAME town researched ONCE
        uniq = {}
        for label, path, site in items:
            uniq.setdefault(path, (label, []))[1].append(site)
        if not uniq:
            continue
        total += len(uniq)
        print(f"\n  {kind.upper()}  ({len(uniq)} to research)")
        for path, (label, sites) in sorted(uniq.items()):
            shared = f"  <- shared by {len(sites)} sites" if len(sites) > 1 else ""
            print(f"    - {label}{shared}")
    print()
    print("  " + "-" * 84)
    print(f"  {total} fact packs to research.   {reused} reused for FREE from earlier sites.")
    if reused:
        print(f"  (the amortisation: a town researched once serves every trade we ever build there)")
    print(bar)


def cmd_run(p):
    print("advancing every site as far as it can go without an agent...\n")
    for s in p["sites"]:
        if s["status"] in ("KILLED", "ERROR", "DEFERRED", "READY"):
            continue
        before = s["status"]
        msg = advance(s, p)
        if msg != before:
            print(f"  {s['name']:30s} {before:10s} -> {msg}")
    save(p)
    print()
    cmd_status(p)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "status"
    p = load()
    {"status": cmd_status, "work": cmd_work, "run": cmd_run}.get(cmd, cmd_status)(p)
