#!/usr/bin/env python
"""
SERVICE SHORTS — the one-line descriptor under each service card, generated the engine's way.

THE GAP THIS CLOSES. `service.short` was read in two places (the home page service cards and the
service<->city internal links) but written NOWHERE, so every generated site shipped cards with no
description and links with a dangling "— ". The service PAGES were already rich; only this
card-level descriptor was missing.

WHY IT IS NOT FAKE CONTENT. A short is DEFINITIONAL — "Clearing slow drains, blocked sewer lines
and backed-up fixtures" describes what the service *is*, the same register as the service NAME the
engine already renders uncited. It is NOT a claim about the business, so it needs no fact citation.
The danger is that a writer (human or model) sneaks a CLAIM into it — "24/7 licensed pros, best in
Vegas, 500+ 5-star jobs". So every short is validated against the SAME patterns the scorer already
polices, imported from scorer.py so the two can never drift:

    - FORBIDDEN_CLAIM / _META_HYPE   -> rank/award/hype/guarantee/star language  (hard reject)
    - SOFT_SUPERLATIVE               -> best/finest/premier/leading               (hard reject here:
                                        a 12-word descriptor has no room to earn "best")
    - _META_CREDENTIAL               -> licensed/insured/bonded/certified          (reject: that is
                                        the credentials block's job, evidence-gated, not a card)
    - digits                         -> any number is a stat; stats need the ledger (reject)

This mirrors the Reviews component: fail closed. A short that cannot pass is dropped, not shipped.

USAGE
    python tools/shorts.py brief  <site-dir>          # the cage: each service + the rules
    python tools/shorts.py check  "<one short>"       # validate a single line
    python tools/shorts.py accept <site-dir> shorts.json   # {slug: short} -> validated -> spec
    python tools/shorts.py floor  <site-dir>          # fill any MISSING short with a safe default
"""
import json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCORER_PY = os.path.join(ROOT, "engine", "tools", "scorer.py")

MAX_WORDS = 14
MAX_CHARS = 90
_DIGIT = re.compile(r"\d")

# ---------------------------------------------------------------------------------------------
# CLAIM / HYPE DETECTORS — MIRRORED VERBATIM from engine/tools/scorer.py.
#
# scorer.py is a SCRIPT, not a library: it globs the built dist and runs the whole scorer at import
# time (sys.exit on no build), so it cannot be imported for its constants. Rather than invent a
# second, drifting blocklist, these four patterns are copied from scorer.py, and
# tests/test_factory_workflow.py::test_shorts_patterns_match_scorer re-execs scorer.py's own pattern
# definitions in isolation and asserts they behave identically to these across a fixed corpus of
# hype/claim strings — so editing scorer without updating shorts (or vice versa) FAILS the suite.
# ---------------------------------------------------------------------------------------------
FORBIDDEN_CLAIM = re.compile(
    r"(#\s*1\b|\bnumber one\b|\btop[- ]rated\b|\baward[- ]winning\b|\bvoted best\b|"
    r"\bhighest[- ]rated\b|\bfive[- ]star\b|\b5[- ]star\b|\bbest (?:window|windows|"
    r"contractor|installer|company|choice) (?:in|of)\b)", re.I)
SOFT_SUPERLATIVE = re.compile(r"[^.]*\b(?:best|finest|premier|leading|exclusively)\b[^.]*\.", re.I)
_META_HYPE = re.compile(
    r"#\s*1\b|\bnumber one\b|\btop[- ]?rated\b|\baward[- ]?winning\b|\bvoted\b"
    r"|\b5[- ]?star\b|[★⭐]|\bbest\b|\bbest[- ]in[- ]class\b|\bunbeatable\b"
    r"|\bcheapest\b|\blowest[- ]price\b|\bguarantee(?:d|s)?\b|\b100%\b", re.I)
_META_CREDENTIAL = re.compile(r"\b(licensed|insured|bonded|certified)\b", re.I)


def validate_short(text):
    """(ok, reason). A short must be a plain descriptor: no claim, no hype, no credential, no
    number, and genuinely short. Reasons are human-facing so a rejected line is easy to fix."""
    t = (text or "").strip()
    if not t:
        return False, "empty"
    if len(t) > MAX_CHARS:
        return False, f"too long ({len(t)} > {MAX_CHARS} chars)"
    if len(t.split()) > MAX_WORDS:
        return False, f"too many words ({len(t.split())} > {MAX_WORDS})"
    if _DIGIT.search(t):
        return False, "contains a number — stats belong in the fact ledger, not a card"
    if FORBIDDEN_CLAIM.search(t):
        return False, "rank/award/star claim (scorer FORBIDDEN_CLAIM)"
    if _META_HYPE.search(t):
        return False, "hype/guarantee language (scorer _META_HYPE)"
    if SOFT_SUPERLATIVE.search(t + "."):
        return False, "superlative (best/finest/premier/leading) — no room to earn it in a card"
    if _META_CREDENTIAL.search(t):
        return False, "credential word — that is the credentials block's job, evidence-gated"
    return True, "ok"


def default_short(service_name):
    """Deterministic FLOOR — never AI, never a claim, always non-empty. Used by plan.py so a fresh
    site is never blank even before a writer pass. Deliberately plain; a writer improves on it."""
    name = (service_name or "Service").strip().rstrip(".")
    return f"{name} for local homes and businesses."


def _load_spec(site_dir):
    p = os.path.join(site_dir, "site-spec.json")
    with open(p, encoding="utf-8") as fh:
        return p, json.load(fh)


def brief(site_dir):
    """Emit the cage a writer works inside: each service, plus the hard rules. The cage is the
    product; the sentence is the cheap part (see engine/tools/generate.py)."""
    _, spec = _load_spec(site_dir)
    niche = spec.get("niche", {})
    print(f"CAGE for service shorts — {spec['business']['name']} ({niche.get('category','?')})")
    print(f"Write ONE line per service. Describe WHAT THE SERVICE COVERS, nothing else.")
    print(f"RULES: <= {MAX_WORDS} words, <= {MAX_CHARS} chars, present tense, no numbers, no")
    print(f"       superlatives, no guarantees, no 'licensed/insured', no star/review words.")
    print(f"Return JSON: {{slug: short}}. Each line is validated before it is accepted.\n")
    for s in spec.get("services", []):
        cur = s.get("short")
        print(f"  {s['slug']:26} name={s['name']!r}  current={cur!r}")


def accept(site_dir, shorts_json):
    """Validate a {slug: short} mapping and write the survivors into the spec. Fail closed: a short
    that does not pass is reported and left unset, never forced in."""
    path, spec = _load_spec(site_dir)
    with open(shorts_json, encoding="utf-8") as fh:
        mapping = json.load(fh)
    by_slug = {s["slug"]: s for s in spec.get("services", [])}
    ok, bad = 0, 0
    for slug, text in mapping.items():
        if slug not in by_slug:
            print(f"  SKIP  {slug}: no such service"); bad += 1; continue
        good, reason = validate_short(text)
        if good:
            by_slug[slug]["short"] = text.strip(); ok += 1
            print(f"  OK    {slug}: {text.strip()}")
        else:
            bad += 1
            print(f"  REJECT {slug}: {reason}  <- {text!r}")
    if ok:
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(spec, fh, indent=2, ensure_ascii=False)
    print(f"\n{ok} accepted, {bad} rejected. Spec {'updated' if ok else 'unchanged'}.")
    return bad == 0


def floor(site_dir):
    """Fill only the MISSING shorts with the deterministic default. Guarantees non-empty; never
    overwrites a real (writer-authored) short."""
    path, spec = _load_spec(site_dir)
    filled = 0
    for s in spec.get("services", []):
        if not (s.get("short") or "").strip():
            s["short"] = default_short(s["name"]); filled += 1
    if filled:
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(spec, fh, indent=2, ensure_ascii=False)
    print(f"filled {filled} missing short(s) with the deterministic default.")
    return filled


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "brief"
    if cmd == "check":
        good, reason = validate_short(sys.argv[2])
        print(("PASS" if good else "FAIL") + ": " + reason)
        sys.exit(0 if good else 1)
    elif cmd == "brief":
        brief(sys.argv[2])
    elif cmd == "accept":
        sys.exit(0 if accept(sys.argv[2], sys.argv[3]) else 1)
    elif cmd == "floor":
        floor(sys.argv[2])
    else:
        print(__doc__)
