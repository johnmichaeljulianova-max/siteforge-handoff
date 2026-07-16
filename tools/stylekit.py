#!/usr/bin/env python
"""
STYLE KIT (Python side) — the factory's automatic art direction.

Reads the SAME registry as the renderer: engine/src/lib/stylekit.json. That file is the single
source of truth; a second copy of the trade data in Python would drift from the TypeScript one,
which is exactly the failure that made the engine itself shared. Read that file's header for the
research behind the colours and for WHY the mapping is not simply "plumbing = blue".

Used by:
  tools/plan.py       — writes the resolved palette + theme INTO a freshly scaffolded site-spec,
                        so every downstream consumer (renderer, charts, scorer) reads one
                        explicit palette and nothing can disagree.
  engine/tools/images.py — falls back to the resolved palette when a spec carries no colours, so
                        the ledger charts can never be teal while the site renders green.

    python tools/stylekit.py "Plumbing" vegasplumbingco.com     # preview a resolution

The hash MUST stay identical to hash() in engine/src/lib/stylekit.ts — tests/test_factory_workflow
pins them together.
"""
import json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REGISTRY = os.path.join(ROOT, "engine", "src", "lib", "stylekit.json")

_MASK = 0xFFFFFFFF


def load_registry(path=REGISTRY):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def _hash(s):
    """djb2-xor + murmur3-style avalanche. Mirrors hash() in stylekit.ts exactly.

    The avalanche matters: plain djb2 %2/%3 clusters on similar inputs (every domain ends
    '.com'), which had three different plumbers resolving to the SAME palette.
    """
    h = 5381
    for ch in s:
        h = (((h << 5) + h) ^ ord(ch)) & _MASK
    h ^= h >> 16
    h = (h * 0x7FEB352D) & _MASK
    h ^= h >> 15
    h = (h * 0x846CA68B) & _MASK
    h ^= h >> 16
    return h & _MASK


def trade_for(niche, reg=None):
    """First matching trade wins (registry order is significant); else the safe default."""
    reg = reg or load_registry()
    hay = " ".join(str(niche.get(k, "") or "") for k in ("category", "noun", "plural")).lower()
    for t in reg["trades"]:
        if t.get("match") and re.search(t["match"], hay, re.I):
            return t
    return reg["default"]


def style_for(niche, seed="", reg=None):
    """Resolve {palette, theme, layout, texture, hero, atmos, motif, icon, type, why} for a site.

    `seed` should be the site's own domain: two sites in the same trade resolve to different but
    equally on-convention looks, so the factory never stamps out twins. Deterministic — the same
    site resolves the same way forever.

    Colour, treatment, structure and material draw on FOUR INDEPENDENT seeds (bare, '#theme',
    '#layout', '#texture'). Independence is the point: off one seed, palette 2 would always arrive
    with theme 2 and layout 2, capping a trade at as many looks as it has palettes. Separate seeds
    multiply them instead.
    """
    reg = reg or load_registry()
    t = trade_for(niche, reg)
    s = str(seed or f"{niche.get('category','')}{niche.get('noun','')}" or "siteforge")
    palette = dict(reg["neutrals"])
    palette.update(t["palettes"][_hash(s) % len(t["palettes"])])
    layouts = t.get("layouts") or ["stack"]
    textures = t.get("textures") or ["none"]
    heroes = t.get("heroes") or ["split"]
    atmospheres = t.get("atmospheres") or ["weave"]
    imagery = t.get("imagery") or ["natural"]
    grids = t.get("grids") or ["even"]
    motions = t.get("motions") or ["none"]
    return {
        "palette": palette,
        "theme": t["themes"][_hash(s + "#theme") % len(t["themes"])],
        "layout": layouts[_hash(s + "#layout") % len(layouts)],
        "texture": textures[_hash(s + "#texture") % len(textures)],
        "hero": heroes[_hash(s + "#hero") % len(heroes)],
        "atmos": atmospheres[_hash(s + "#atmos") % len(atmospheres)],
        "imagery": imagery[_hash(s + "#imagery") % len(imagery)],
        "grid": grids[_hash(s + "#grid") % len(grids)],
        "motion": motions[_hash(s + "#motion") % len(motions)],
        "motif": t.get("motif"),
        "icon": t.get("icon", "check"),
        # see stylekit.ts: the default trade offers types[]; a researched trade pins one.
        "type": (t.get("types") or [t["type"]])[_hash(s + "#type") % len(t.get("types") or [t["type"]])],
        "why": t["why"],
    }


if __name__ == "__main__":
    category = sys.argv[1] if len(sys.argv) > 1 else "Plumbing"
    seed = sys.argv[2] if len(sys.argv) > 2 else ""
    r = style_for({"category": category, "noun": category}, seed)
    print(f"  trade   : {category}   seed: {seed or '(trade)'}")
    print(f"  why     : {r['why']}")
    print(f"  type    : {r['type']}    theme: {r['theme']}    layout: {r['layout']}"
          f"    texture: {r['texture']}    motif: {r['motif'] or '-'}")
    print(f"  palette : primary {r['palette']['primary']}  accent {r['palette']['accent']}")
