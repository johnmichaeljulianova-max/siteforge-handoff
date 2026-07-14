#!/usr/bin/env python
"""
SiteForge FACT LEDGER — the single source of truth.

The generator may assert NOTHING that is not in here. This is Layer 0 of
GROUNDING.md: "the model cannot invent what it was never given."

Layout:
    facts/niche.json          trade knowledge  (written ONCE per trade, amortized)
    facts/cities/<slug>.json  local truth      (per market — this is what makes
                                                pages non-interchangeable)
    site-spec.json            business facts   (client-provided)

Every fact carries provenance. A fact with no source CANNOT be used in a claim.

Also implements the two mechanical GROUNDING oracles:
    * NUMBER ORACLE      — every significant number on a page must exist in the ledger
    * PROPER-NOUN ORACLE — every proper noun must exist in the ledger
                           (an LLM will happily invent "Maple Ridge Estates")

CLI:
    python tools/ledger.py stats            # what's in the ledger
    python tools/ledger.py validate         # schema + provenance check
    python tools/ledger.py check <file.txt> # run the oracles against some prose
"""
import json, os, re, sys, glob, io, html
from collections import defaultdict

if __name__ == "__main__":          # a LIBRARY must never rewrap stdout
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

# ROOT = the SITE this tool operates on. Shared from engine/tools, so it is told which
# site via SITEFORGE_SITE; falls back to two-levels-up for the legacy copied-in layout.
ROOT = os.environ.get("SITEFORGE_SITE") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FACTS = os.path.join(ROOT, "facts")
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, REPO_ROOT)
try:
    import factory_policy
except Exception:
    factory_policy = None

# --- provenance classes: which may back a factual claim? (GROUNDING.md Layer 1) ---
USABLE_IN_CLAIMS = {"client-provided", "researched-cited", "derived"}
NOT_USABLE = {"default", "unverified"}
VALID_PROVENANCE = USABLE_IN_CLAIMS | NOT_USABLE
REQUIRED_FIELDS = {"id", "value", "type", "subject", "provenance"}


# ---------------------------------------------------------------- load
def load_spec():
    return json.load(open(os.path.join(ROOT, "site-spec.json"), encoding="utf-8"))


def business_facts(spec):
    """Client-provided business facts, lifted out of site-spec into ledger form."""
    b, out = spec["business"], []

    def f(fid, val, typ):
        out.append({"id": fid, "value": str(val), "type": typ, "subject": "business",
                    "provenance": "client-provided", "source": "site-spec.json",
                    "sourceName": "Client", "retrieved": "2026-07-11", "confidence": "high"})

    f("F-BIZ-NAME", b["name"], "identity")
    f("F-BIZ-PHONE", b["phone"]["display"], "contact")
    f("F-BIZ-CITY", f'{b["address"]["city"]}, {b["address"]["state"]}', "geo")
    if b.get("founded"):
        f("F-BIZ-FOUNDED", b["founded"], "tenure")
    if factory_policy and factory_policy.license_declared_for_site(spec):
        state = b.get("address", {}).get("state", "")
        trade = spec.get("niche", {}).get("category") or spec.get("niche", {}).get("noun", "")
        f("F-BIZ-LICENSE", f"{b['name']} is licensed for {trade} services in {state} and the listed service areas", "credential")
    for i, credential in enumerate(factory_policy.credentials(spec) if factory_policy else [], 1):
        matched = factory_policy.credential_matches_site(credential, spec)
        jurisdiction = credential.get("jurisdiction") or {}
        scope = jurisdiction.get("state", "")
        if jurisdiction.get("localities"):
            scope += ": " + ", ".join(jurisdiction["localities"])
        out.append({
            "id": f"F-CRED-{i:02d}",
            "value": (f"{credential.get('type', 'credential')} {credential.get('number', '')} "
                      f"held by {credential.get('holderLegalName', '')} for {scope}").strip(),
            "type": "credential", "subject": "business",
            "provenance": "researched-cited" if matched and str(credential.get("evidenceUrl", "")).startswith("http") else ("client-provided" if matched else "unverified"),
            "source": credential.get("evidenceUrl") or credential.get("source") or credential.get("evidencePath", ""),
            "sourceName": credential.get("issuer") or "Credential registry",
            "retrieved": credential.get("verifiedAt") or "",
            "confidence": "high" if matched else "low",
        })
    for i, s in enumerate(spec["services"], 1):
        f(f"F-SVC-{i:02d}", s["name"], "service")
    for i, c in enumerate(spec["cities"], 1):
        f(f"F-CITY-{i:02d}", f'{c["name"]}, {c["state"]}', "geo")
    for i, t in enumerate(spec.get("trustBadges", []), 1):
        # NOTE: these are CLAIMS awaiting sign-off. Marked unverified until confirmed.
        out.append({"id": f"F-TRUST-{i:02d}", "value": t, "type": "claim", "subject": "business",
                    "provenance": "unverified", "source": "", "sourceName": "AWAITING SIGN-OFF",
                    "retrieved": "2026-07-11", "confidence": "low"})
    return out


def load_ledger():
    """
    Three fact tiers + business facts:
      niche.json   the trade      — written ONCE, amortised across every city & site
      region.json  the metro/state— true for EVERY page (climate, water, state code)
      cities/*.json one town only — what makes each city page non-interchangeable
    The region tier exists because facts like "Wisconsin's January normals" are true
    everywhere in the market: filing them per-city duplicated them AND hid them from
    the service pages, so a page about frozen pipes could not cite the cold.
    """
    facts, spec = [], load_spec()
    facts += business_facts(spec)
    for name in ("niche.json", "region.json"):
        p = os.path.join(FACTS, name)
        if os.path.exists(p):
            facts += json.load(open(p, encoding="utf-8"))
    for p in sorted(glob.glob(os.path.join(FACTS, "cities", "*.json"))):
        facts += json.load(open(p, encoding="utf-8"))
    return facts, spec


# ---------------------------------------------------------------- validate
def validate(facts):
    errs, ids = [], set()
    for i, f in enumerate(facts):
        missing = REQUIRED_FIELDS - set(f)
        if missing:
            errs.append(f"[{f.get('id','#'+str(i))}] missing fields: {sorted(missing)}")
            continue
        if f["id"] in ids:
            errs.append(f"[{f['id']}] duplicate fact id")
        ids.add(f["id"])
        if f["provenance"] not in VALID_PROVENANCE:
            errs.append(f"[{f['id']}] bad provenance '{f['provenance']}'")
        # THE RULE: a researched fact with no source cannot back a claim.
        if f["provenance"] == "researched-cited" and not f.get("source", "").startswith("http"):
            errs.append(f"[{f['id']}] researched-cited but no source URL -> demote to 'unverified'")
    return errs


# ---------------------------------------------------------------- oracles
# Significant numbers: currency, percent, decimals, multi-digit ints, ranges.
# (Bare single digits are too noisy to gate on.)
# The integer case ends with (?!\d), NOT \b. In "100F" there is no word boundary between
# the 0 and the F -- both are word characters -- so \b\d{2,}\b never saw the 100 in a note
# that read "at or above 100F". Any temperature written without a degree symbol was
# INVISIBLE to the number oracle, so correctly-sourced prose got rejected as invented.
# Comma-grouped thousands FIRST, or "136,901" gets shredded into "136" and "901" and both
# get reported as invented -- the ledger stores it as "136901". That would quietly train a
# writer never to format a number the way a human writes one.
NUM = re.compile(r"\$\s?\d[\d,]*(?:\.\d+)?"
                 r"|\b\d{1,3}(?:,\d{3})+\b"
                 r"|\b\d{1,3}(?:\s*[-–]\s*\d{1,3})?\s?%"
                 r"|\b\d+\.\d+\b"
                 r"|\b\d{2,}(?!\d)")

CAPS_STOP = set("""a an the and or but if then so of to in for on at by with from as is are was were be been
i we our us you your they their it its this that these those he she his her call now get free new more most
best all any each every no not don't we'll we're you'll monday tuesday wednesday thursday friday saturday
sunday january february march april may june july august september october november december home about
contact services service area areas why how what when where who yes learn read see click here today
licensed insured emergency same day upfront pricing quote estimate
am can do does did will would should could may might must have has had need needs
frequently asked questions half is not drains pipes heaters plumber plumbing drain pipe heater water
sewer septic winter older homes permits inspections licensing where work first signs how it what else
routine a-frozen running damp dripping older before replace set rumbling""".split())


def _titlecase_ratio(s):
    """Headings/questions are Title Case -- nearly every word is capitalised there,
    so proper-noun detection must not treat them like running prose."""
    words = [w for w in s.split() if w[:1].isalpha()]
    if len(words) < 3:
        return 1.0
    caps = sum(1 for w in words if w[0].isupper())
    return caps / len(words)


def _norm(s):
    return re.sub(r"[^a-z0-9]+", "", s.lower())


def allowed_tokens(facts, spec):
    """
    Everything the ledger legitimately knows about.

    A fact is not just its VALUE. "[F-HVAC-08] 78" carries a note that says "78 days a
    year at or above 100F" and a source. The 100, the source's name, and any verbatim
    quote all come from THE SAME CITATION -- they are exactly as grounded as the 78 is.
    Scanning only `value` made the oracle reject "100F", "R-22", "45,000 Btu" and
    "Department of Energy" as inventions, which would have pushed the writer to strip out
    true, sourced, useful detail in order to pass. An oracle that punishes accuracy
    trains you to write worse.
    """
    nums, nouns = set(), set()
    corpus = " ".join(
        " ".join(str(f.get(k, "")) for k in ("value", "note", "quote", "sourceName"))
        for f in facts if f["provenance"] in USABLE_IN_CLAIMS)
    # plus structural vocabulary from the spec (these ARE facts)
    corpus += " " + " ".join([
        spec["business"]["name"], spec["business"]["address"]["city"], spec["business"]["address"]["state"],
        spec["niche"]["areaServed"], spec["niche"]["region"], spec["niche"]["category"],
        *[s["name"] for s in spec["services"]],
        *[c["name"] for c in spec["cities"]],
        *spec.get("serviceArea", []),
    ])
    for m in NUM.findall(corpus):
        nums.add(_norm(m))
    for m in re.findall(r"\b[A-Z][a-zA-Z'&.-]+(?:\s+[A-Z][a-zA-Z'&.-]+)*", corpus):
        for tok in m.split():
            if _norm(tok) and tok.lower() not in CAPS_STOP:
                nouns.add(_norm(tok))
        nouns.add(_norm(m))
    return nums, nouns


FACT_TAG = re.compile(r"\[F-[A-Z0-9-]+\]")


def check_prose(text, facts, spec):
    """Run both oracles over some prose. Returns (bad_numbers, bad_nouns)."""
    # Strip our own citation tags first. "[F-HVAC-01]" is MARKUP, not prose -- leaving it
    # in made the oracle report "01", "02", "03" as ungrounded numbers the writer had
    # invented. It was flagging the very tags that prove the sentence is grounded.
    text = FACT_TAG.sub(" ", text)
    nums_ok, nouns_ok = allowed_tokens(facts, spec)
    bad_nums, bad_nouns = [], []

    for m in set(NUM.findall(text)):
        if _norm(m) not in nums_ok:
            bad_nums.append(m)

    # Proper nouns. Two things must NOT be treated as invented names:
    #   (a) sentence-initial words   -- capitalisation is grammatical, not a name
    #   (b) Title Case headings/questions -- nearly every word is capitalised there
    # And a capitalised word whose lowercase form appears elsewhere in the SAME copy
    # is just a common noun being title-cased ("Plumber" vs "a plumber in ...").
    lower_words = set(re.findall(r"\b[a-z]{3,}\b", text))

    for sent in re.split(r"(?<=[.!?])\s+|\n", text):
        if _titlecase_ratio(sent) > 0.6:      # a heading / Title Case line -> skip
            continue
        toks = sent.split()
        for i, tok in enumerate(toks):
            w = tok.strip(".,;:!?()\"'")
            if i == 0 or not w or not w[0].isupper():
                continue
            if not re.match(r"^[A-Z][a-zA-Z'&.-]+$", w):
                continue
            # hyphenated compounds ("Saturday-morning"): judge the leading component
            # possessive of an allowed name is the same name: "Nevada's" -> "Nevada".
            wposs = re.sub(r"'s$", "", w)
            head = w.split("-")[0]
            if w.lower() in CAPS_STOP or head.lower() in CAPS_STOP:
                continue
            if w.lower() in lower_words or head.lower() in lower_words:
                continue                      # used lowercase elsewhere -> common noun
            if (_norm(w) not in nouns_ok and _norm(head) not in nouns_ok
                    and _norm(wposs) not in nouns_ok):
                bad_nouns.append(w)
    return sorted(set(bad_nums)), sorted(set(bad_nouns))


# ---------------------------------------------------------------- cli
def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else "stats"
    facts, spec = load_ledger()

    if cmd == "stats":
        by_subj, by_prov, by_type = defaultdict(int), defaultdict(int), defaultdict(int)
        for f in facts:
            by_subj[f["subject"]] += 1
            by_prov[f["provenance"]] += 1
            by_type[f.get("type", "?")] += 1
        print(f"FACT LEDGER — {len(facts)} facts\n")
        print("  by subject:")
        for k, v in sorted(by_subj.items(), key=lambda x: -x[1]):
            print(f"    {k:20s} {v:3d}")
        print("\n  by provenance:")
        for k, v in sorted(by_prov.items(), key=lambda x: -x[1]):
            mark = "usable" if k in USABLE_IN_CLAIMS else "NOT usable in claims"
            print(f"    {k:20s} {v:3d}   ({mark})")
        usable = sum(1 for f in facts if f["provenance"] in USABLE_IN_CLAIMS)
        print(f"\n  usable in claims: {usable}/{len(facts)}")
        cited = sum(1 for f in facts if f.get("source", "").startswith("http"))
        print(f"  with a live source URL: {cited}")

    elif cmd == "validate":
        errs = validate(facts)
        if errs:
            print(f"INVALID — {len(errs)} problem(s):")
            for e in errs:
                print("  X", e)
            sys.exit(1)
        print(f"VALID — {len(facts)} facts, schema + provenance OK")

    elif cmd == "check":
        text = open(sys.argv[2], encoding="utf-8").read()
        bad_n, bad_p = check_prose(text, facts, spec)
        print(f"GROUNDING CHECK — {len(text.split())} words against {len(facts)} facts\n")
        if bad_n:
            print(f"  X {len(bad_n)} UNGROUNDED NUMBER(S) — not in the ledger:")
            for n in bad_n[:20]:
                print(f"      {n}")
        if bad_p:
            print(f"  X {len(bad_p)} UNGROUNDED PROPER NOUN(S) — invented, or not in the ledger:")
            for n in bad_p[:20]:
                print(f"      {n}")
        if not bad_n and not bad_p:
            print("  OK — every number and proper noun traces to a fact")
        sys.exit(1 if (bad_n or bad_p) else 0)

    else:
        print(__doc__)


if __name__ == "__main__":
    main()
