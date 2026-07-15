#!/usr/bin/env python
"""
STATS — the headline-figures strip, generated from the FACT LEDGER (the SAME cited source as
the charts). Fail-closed by construction: a number reaches the strip only if a fact with usable
provenance backs it, so the strip can never show a figure the ledger cannot defend.

    python engine/tools/stats.py            # writes sites/<name>/content/stats.json (or nothing)

A fact opts IN to the strip with an optional "stat" object in its ledger entry:

    { "id": "F-PLUMB-04", "value": "16", ...,
      "stat": { "label": "Water hardness — hardest major U.S. supply",
                "unit": "grains/gal", "order": 1 } }

  * label  — a short, plain descriptor (keep it grounded: no numbers/place-names the ledger
             doesn't already carry, so the grounding oracle stays green).
  * unit   — optional (e.g. "grains/gal"); shown small beside the number.
  * order  — sort key for the strip (low = first).
  * display (optional) — override the shown number; defaults to the fact's own value, formatted.

Curated-only on purpose: a mediocre auto-label is worse than no strip. A trade shows the strip
once its ledger tags a few headline facts; until then the strip is simply omitted.
"""
import json, os, re, sys, io

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
if __name__ == "__main__":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
from ledger import load_ledger, USABLE_IN_CLAIMS

SITE = os.environ.get("SITEFORGE_SITE") or os.path.dirname(HERE)
OUT_DIR = os.path.join(SITE, "content")
OUT = os.path.join(OUT_DIR, "stats.json")

MAX = 4


def _fmt(value, note):
    """Format the fact's own value: a leading $ when the note shows it as currency, and
    thousands separators only for currency or 5+ digit magnitudes. Bare 4-digit numbers are
    left unseparated because they are ambiguous — a year like 1993 must not become '1,993'.
    Never changes the number, only how it reads. Tag a fact's stat.display to force a form."""
    raw = str(value).strip()
    n = re.sub(r"[,\s]", "", raw)
    if not re.fullmatch(r"\d+(?:\.\d+)?", n):
        return raw
    is_currency = bool(re.search(r"\$\s?" + re.escape(n) + r"\b", (note or "").replace(",", "")))
    if is_currency:
        return "$" + (f"{int(n):,}" if n.isdigit() else n)
    if n.isdigit() and int(n) >= 10000:
        return f"{int(n):,}"
    return n


def build():
    facts, _spec = load_ledger()
    tagged = [f for f in facts
              if f.get("provenance") in USABLE_IN_CLAIMS
              and isinstance(f.get("stat"), dict) and f["stat"].get("label")]
    tagged.sort(key=lambda f: f["stat"].get("order", 99))

    items = []
    for f in tagged[:MAX]:
        st = f["stat"]
        items.append({
            "value": str(st.get("display") or _fmt(f.get("value"), f.get("note"))),
            "unit": st.get("unit", ""),
            "label": st["label"],
            "source": f.get("sourceName", ""),
        })

    if not items:
        if os.path.exists(OUT):
            os.remove(OUT)
        print("  no ledger-backed stats tagged — strip omitted (fail closed)")
        return

    os.makedirs(OUT_DIR, exist_ok=True)
    json.dump({"heading": "By the numbers", "items": items},
              open(OUT, "w", encoding="utf-8"), indent=2, ensure_ascii=False)
    print(f"  wrote {len(items)} stat(s) -> content/stats.json")
    for it in items:
        print(f"    {it['value']:>10}  {it['unit']:<12} {it['label']}")


if __name__ == "__main__":
    build()
