"""
SiteForge content pipeline — Waukesha windows (site #1).

Parses the client-provided .docx (already extracted to .md) into structured
page JSON that the Astro engine renders as typed blocks.

Key transforms applied here (per CONTENT_RULES.md):
  * "Page Information" header block -> page meta (title / description / focusKeyword)
  * Bare comma-dumps of city names -> a `serviceAreas` block the template renders
    as REAL LINKS (Google bans "blocks of text that list cities and regions").
  * Emoji CTA banner lines -> `cta` blocks.
  * [IMAGE: x] placeholders -> `image` slots (never fabricated photos).
  * FAQ sections -> q/a pairs (drives FAQPage schema).
"""
import json, re, glob, os, sys

SRC = r"C:\Users\thirt\Downloads\siteforge-content-1"
OUT = os.path.join(os.path.dirname(__file__), "..", "src", "content", "pages")

# file -> (slug, page type)
PAGES = {
    "Waukesha-Homepage-Final.md":                    ("index", "home"),
    "Waukesha-Window-Installation-Updated-CTAs.md":  ("window-installation", "service"),
    "Waukesha-Window-Replacement-Final.md":          ("window-replacement", "service"),
    "Waukesha-Window-Repair-Final.md":               ("window-repair", "service"),
    "Waukesha-About-Final.md":                       ("about", "about"),
    "Waukesha-Contact-Final.md":                     ("contact", "contact"),
    "Brookfield-City-Page-Waukesha (1).md":          ("brookfield", "city"),
    "Menomonee-Falls-City-Page-Waukesha.md":         ("menomonee-falls", "city"),
    "Muskego-City-Page-Waukesha.md":                 ("muskego", "city"),
    "New-Berlin-City-Page-FIXED (1).md":             ("new-berlin", "city"),
    "Oconomowoc-City-Page-Waukesha.md":              ("oconomowoc", "city"),
    "Pewaukee-City-Page-Waukesha.md":                ("pewaukee", "city"),
}

# ---------------------------------------------------------------------------
# META OVERRIDES (the central "control panel" from the data model).
#
# FIX 2026-07-11 — KEYWORD CANNIBALIZATION:
# The source content gave BOTH the homepage and /window-installation the same H1
# ("Professional Window Installation Waukesha") and the same focus keyword
# ("window installation waukesha"). Two pages targeting one intent is the pattern
# that manufactures doorway/near-duplicate risk (CONTENT_RULES §1: cluster variants
# onto ONE page). Resolution:
#   * homepage        = the HUB. Owns the head term, covers all three services.
#   * /window-installation = the deep page for the installation service specifically.
# Titles are also trimmed to survive mobile truncation (~50-60 chars) and front-load
# service + city, per the evidence-backed title rule.
# ---------------------------------------------------------------------------
OVERRIDES = {
    "index": {
        "h1": "Window Installation, Replacement & Repair in Waukesha, WI",
        "title": "Window Installation Waukesha WI | Replacement & Repair",
        "heroSub": "Licensed, insured window installers serving Waukesha County since 2014. "
                   "Free estimates, no high-pressure sales.",
    },
    "window-installation": {
        "h1": "Professional Window Installers in Waukesha, WI",
        "title": "Window Installers Waukesha WI | New & Egress Windows",
    },
    # --- TITLE-LENGTH FIXES (2026-07-11) -----------------------------------
    # All of these blew past the ~60-char mobile-truncation budget, and the six city
    # pages shared the suffix "| Professional Window Services" — repetitive boilerplate
    # that adds nothing and is a documented Google title-REWRITE trigger (a rewrite means
    # we lose control of the line the customer actually reads).
    # New titles: front-load service + city so the load-bearing words survive truncation,
    # then say what the page ACTUALLY covers. No CTA/power words — the research found
    # zero surviving evidence that "Free Estimate"/stars/etc. in a title lift CTR.
    "window-replacement": {"title": "Window Replacement Waukesha WI | Full-Frame & Insert"},
    "about":              {"title": "Window Contractor Waukesha WI | About Our Company"},
    "brookfield":         {"title": "Window Installation Brookfield WI | Replacement & Repair"},
    "muskego":            {"title": "Window Installation Muskego WI | Replacement & Repair"},
    "pewaukee":           {"title": "Window Installation Pewaukee WI | Replacement & Repair"},
    "new-berlin":         {"title": "Window Installation New Berlin WI | Replacement & Repair"},
    "oconomowoc":         {"title": "Window Installation Oconomowoc WI | Replacement & Repair"},
    "menomonee-falls":    {"title": "Window Installation Menomonee Falls WI | Repair"},
}

# Cities that have their own page (everything else stays plain prose)
CITY_SLUGS = {
    "brookfield": "Brookfield", "menomonee falls": "Menomonee Falls", "muskego": "Muskego",
    "new berlin": "New Berlin", "oconomowoc": "Oconomowoc", "pewaukee": "Pewaukee",
}
PHONE_RE = re.compile(r"\(262\)\s*333-5478")
EMOJI_RE = re.compile(r"[\U0001F300-\U0001FAFF☀-➿⭐\ud83c\ud83d\ud83e]")
IMG_RE = re.compile(r"\[(?:HERO )?IMAGE:\s*([^\]]+)\]", re.I)
# A "city dump" = a sentence naming 4+ of our known towns in a comma list.
ALL_TOWNS = ["Waukesha","Brookfield","New Berlin","Pewaukee","Muskego","Menomonee Falls",
             "Delafield","Hartland","Sussex","Oconomowoc","Elm Grove","Butler","Wales","Dousman"]


def is_section_marker(txt):
    """Top-level '# ALL CAPS SECTION' markers in the source, vs a real H1 headline."""
    core = re.sub(r"[^A-Za-z ]", "", txt).strip()
    return core.isupper() and len(core) > 2


def parse_meta(lines):
    meta, i = {}, 0
    for ln in lines:
        m = re.match(r"^(URL|Title|Meta Description|Focus Keywords?|Secondary Keywords?|Phone(?: Number)?|Business Name|Address|Hours):\s*(.+)$", ln)
        if m:
            k, v = m.group(1).lower(), m.group(2).strip()
            if k == "title": meta["title"] = v
            elif k == "meta description": meta["description"] = v
            elif k.startswith("focus"):
                # strip the "(90 vol, $87.5 CPC)" parenthetical FIRST, then take the
                # first keyword -- splitting on the comma first left "(90 vol" attached.
                clean = re.sub(r"\s*\([^)]*\)?", "", v)
                meta["focusKeyword"] = clean.split(",")[0].strip()
    return meta


def count_towns(t):
    return sum(1 for town in ALL_TOWNS if re.search(r"\b" + re.escape(town) + r"\b", t))


def main():
    os.makedirs(OUT, exist_ok=True)
    built = []
    for fname, (slug, ptype) in PAGES.items():
        path = os.path.join(SRC, fname)
        raw = open(path, encoding="utf-8").read()
        lines = [l.strip() for l in raw.split("\n\n") if l.strip()]

        meta = parse_meta(lines)
        page = {"slug": slug, "type": ptype, **meta, "blocks": []}

        h1 = None
        badges = []
        hero_sub = None
        cur = None          # current section {heading, items[]}
        in_faq = False
        pending_q = None

        for ln in lines:
            # --- headings ---
            if ln.startswith("## "):
                txt = ln[3:].strip()
                if cur: page["blocks"].append(cur)
                in_faq = "frequently asked" in txt.lower() or "faq" in txt.lower()
                cur = {"type": "faq" if in_faq else "section", "heading": txt,
                       "items": [] if in_faq else []}
                pending_q = None
                continue
            if ln.startswith("# "):
                txt = ln[2:].strip()
                if is_section_marker(txt) or txt.lower().startswith("page information"):
                    in_faq = "faq" in txt.lower()
                    if in_faq:
                        if cur: page["blocks"].append(cur)
                        cur = {"type": "faq", "heading": "Frequently Asked Questions", "items": []}
                        pending_q = None
                    continue  # drop the ALL-CAPS scaffolding markers
                if not h1:
                    h1 = txt      # the real page H1 (city/service pages)
                continue

            # --- meta lines already captured; skip them + junk ---
            if re.match(r"^(URL|Title|Meta Description|Focus|Secondary|Phone|Business Name|Address|Hours):", ln):
                continue
            if ln.lower().startswith("headline:"):
                h1 = ln.split(":", 1)[1].strip(); continue
            if ln.lower().startswith("subheadline:"):
                hero_sub = ln.split(":", 1)[1].strip(); continue
            if ln.lower().startswith("cta button:"):
                continue

            # --- image placeholders ---
            im = IMG_RE.search(ln)
            if im:
                blk = {"type": "image", "src": im.group(1).strip()}
                (cur["items"] if cur else page["blocks"]).append(blk) if cur else page["blocks"].append(blk)
                continue

            # --- emoji CTA banner lines (⭐ / 📞 / 💼 / 🏆 / ✅) ---
            if EMOJI_RE.search(ln) and PHONE_RE.search(ln):
                clean = EMOJI_RE.sub("", ln).strip(" |")
                # The hero badge strip is the first one on the page
                if not badges and not cur:
                    badges = [b.strip() for b in clean.split("|") if b.strip()]
                else:
                    blk = {"type": "cta", "text": clean}
                    (cur["items"] if cur else page["blocks"]).append(blk)
                continue
            # city-link teaser lines (🏘️ / 📍) -> skip; we render a real city grid instead
            if EMOJI_RE.search(ln):
                continue

            # --- FAQ q/a pairing ---
            if cur and cur["type"] == "faq":
                if ln.endswith("?"):
                    pending_q = ln
                elif pending_q:
                    cur["items"].append({"q": pending_q, "a": ln})
                    pending_q = None
                continue

            # --- SPAM FIX: a comma-dump of towns becomes a linked serviceAreas block ---
            if count_towns(ln) >= 4:
                blk = {"type": "serviceAreas", "text": ln}
                (cur["items"] if cur else page["blocks"]).append(blk)
                continue

            # --- bullets / plain paragraphs ---
            if ln.startswith(("•", "-", "*")):
                item = {"type": "bullet", "text": ln.lstrip("•-* ").strip()}
            elif re.match(r"^\d+\.\s", ln):
                item = {"type": "step", "text": re.sub(r"^\d+\.\s*", "", ln)}
            else:
                item = {"type": "p", "text": ln}

            if cur:
                cur["items"].append(item)
            else:
                page["blocks"].append({"type": "section", "heading": None, "items": [item]})

        if cur: page["blocks"].append(cur)

        # merge stray leading sections (intro prose before the first ##)
        page["h1"] = h1 or page.get("title", "").split("|")[0].strip()
        page["heroSub"] = hero_sub
        page["badges"] = badges

        # apply central meta overrides (cannibalization / title-length fixes)
        page.update(OVERRIDES.get(slug, {}))
        # drop empty blocks
        page["blocks"] = [b for b in page["blocks"]
                          if b.get("items") or b["type"] in ("image", "cta", "serviceAreas")]

        with open(os.path.join(OUT, slug + ".json"), "w", encoding="utf-8") as f:
            json.dump(page, f, indent=2, ensure_ascii=False)
        nb = len(page["blocks"])
        nfaq = sum(len(b["items"]) for b in page["blocks"] if b["type"] == "faq")
        built.append(f"  {slug:22s} {ptype:8s} blocks={nb:3d} faq={nfaq:2d}  h1={page['h1'][:44]}")

    print("built %d pages ->" % len(built), os.path.normpath(OUT))
    print("\n".join(built))


if __name__ == "__main__":
    main()
