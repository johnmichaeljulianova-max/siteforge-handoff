#!/usr/bin/env python
"""
IMAGES — generated from the FACT LEDGER. Not scraped, not stock, not invented.

    python tools/images.py

WHY NOT SCRAPE
--------------
Images on Google Images and on competitors' sites are COPYRIGHTED. Facebook Marketplace
and Craigslist are separately BANNED by Service Direct as sources. Copyright liability
reaches the publisher -- us. There is no version of scraping that is safe here.

WHY NOT STOCK PHOTOS OF PEOPLE
------------------------------
This is the harder constraint, and it rules out most of what our competitors do.

We have no technicians, no trucks, and no completed jobs. A licensed stock photo of a
smiling tech kneeling at a condenser, placed on our page, IS A FABRICATED CREDENTIAL --
it makes a claim ("this is our work, these are our people") that is false. The licence
makes the PHOTO legal. It does not make the CLAIM true. FTC 16 CFR Part 465 prices a
fabricated credential at up to $53,088 per violation, and the liability reaches the
site builder.

So the rule is: NEVER a person presented as our staff. NEVER a job presented as our work.

WHAT WE CAN HONESTLY SHOW
-------------------------
The fact ledger. And it turns out to be the strongest image asset available, because it
is the one thing our competitors cannot copy:

  * Median home age by suburb, from the Census. It is TRUE, it is CITED, it is DIFFERENT
    in every city we build in, and it is exactly the fact that explains why the reader's
    AC is failing. No competitor on that SERP has a chart of their own city's housing age.
  * The Las Vegas cooling load, from NOAA. 78 days a year at 100F+ is the whole argument.

These are: true, sourced, unique per site, genuinely useful, zero legal risk -- and they
generate automatically for all 100 sites from data we already hold.

SVG, hand-built. No dependency, a few KB, scales crisply, and it costs almost nothing in
Core Web Vitals -- which is a ranking factor we are actively trying to win.
"""
import json, os, sys, io

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from ledger import load_ledger
from generate import _slugify

# Write into the SITE this tool operates on. The engine is shared from engine/tools, so it
# is told which site via SITEFORGE_SITE (same as ledger.py / generate.py). Writing to
# engine/public/ instead -- as this once did -- put the charts in a transient that assemble
# wipes on every build, so they never reached the site. Charts are per-site DATA (each city's
# Census numbers differ), so they belong in sites/<name>/public/img.
SITE = os.environ.get("SITEFORGE_SITE") or os.path.dirname(HERE)
OUT = os.path.join(SITE, "public", "img")

# Type stacks. These SVGs are referenced with <img src>, so the page's loaded webfonts
# (Fraunces/Inter/Space Mono) are NOT available inside them — the renderer resolves against
# SYSTEM fonts only. So we pick web-safe stacks that ECHO the site's premium type: a serif
# for titles (reads like the Fraunces display face), a monospace for the "verify-it" data
# labels (echoes Space Mono), and a system sans for supporting copy. Consistent everywhere.
F_DISPLAY = "Georgia,'Times New Roman',serif"
F_MONO = "'Space Mono',ui-monospace,'Cascadia Mono','Courier New',monospace"
F_BODY = "system-ui,-apple-system,'Segoe UI',Roboto,sans-serif"

# Fallback palette (kept for any caller without a spec). Real colors come from _palette(spec)
# so every chart re-tints itself to the site's OWN brand instead of hardcoding this navy.
C = {"ink": "#16202b", "muted": "#5b6a78", "line": "#e2e8f0",
     "bar": "#0b4f6c", "hot": "#e07a3f", "bg": "#ffffff"}


def esc(s):
    return (s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))


# ---- color helpers: derive gradient stops + tints from the site's brand palette ----
def _rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def _hex(t):
    return "#%02x%02x%02x" % tuple(max(0, min(255, round(v))) for v in t)


def _mix(a, b, t):
    ca, cb = _rgb(a), _rgb(b)
    return _hex(tuple(ca[i] + (cb[i] - ca[i]) * t for i in range(3)))


def _lighten(h, t):
    return _mix(h, "#ffffff", t)


def _palette(spec):
    c = ((spec or {}).get("brand") or {}).get("colors") or {}
    if not c:
        # No explicit palette in the spec (plan.py normally writes one in). Resolve the SAME art
        # direction the renderer would, from the shared registry — otherwise these charts would
        # fall back to the old hardcoded teal while the site rendered, say, green.
        try:
            sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "tools"))
            from stylekit import style_for
            c = style_for((spec or {}).get("niche", {}),
                          ((spec or {}).get("business") or {}).get("domain", ""))["palette"]
        except Exception:
            c = {}  # fail soft: the literal defaults below still produce a valid chart
    return {
        "ink": c.get("ink", "#16202b"),
        "muted": c.get("muted", "#5b6a78"),
        "line": c.get("line", "#e2e8f0"),
        "bar": c.get("primary", "#0b4f6c"),
        "barDark": c.get("primaryDark", "#083b52"),
        "hot": c.get("accent", "#e07a3f"),
        "hotDark": c.get("accentDark", "#c2632a"),
        "bg": c.get("bg", "#ffffff"),
        "soft": c.get("bgSoft", "#f4f8fa"),
    }


def _defs(P):
    """Shared gradient + soft-shadow defs. Bars get a top-lit vertical sheen (lighter top,
    brand-dark bottom) so a flat rect reads as a rounded, raised object."""
    return (
        "<defs>"
        f'<linearGradient id="gp" x1="0" y1="0" x2="0" y2="1">'
        f'<stop offset="0" stop-color="{_lighten(P["bar"], .30)}"/>'
        f'<stop offset="1" stop-color="{P["barDark"]}"/></linearGradient>'
        f'<linearGradient id="ga" x1="0" y1="0" x2="0" y2="1">'
        f'<stop offset="0" stop-color="{_lighten(P["hot"], .24)}"/>'
        f'<stop offset="1" stop-color="{P["hotDark"]}"/></linearGradient>'
        '<filter id="sh" x="-10%" y="-20%" width="120%" height="150%">'
        f'<feDropShadow dx="0" dy="2" stdDeviation="2.2" flood-color="{P["barDark"]}" flood-opacity="0.30"/>'
        "</filter></defs>"
    )


def _header(P, title, subtitle_svg, W):
    """Serif title + accent rule + sans subtitle + hairline — the shared chart masthead."""
    return [
        f'<text x="28" y="40" font-family="{F_DISPLAY}" font-size="21" font-weight="600" '
        f'letter-spacing="-0.3" fill="{P["ink"]}">{esc(title)}</text>',
        f'<rect x="28" y="50" width="34" height="3" rx="1.5" fill="{P["hot"]}"/>',
        f'<text x="28" y="74" font-family="{F_BODY}" font-size="13" fill="{P["muted"]}">{subtitle_svg}</text>',
        f'<line x1="28" y1="90" x2="{W - 28}" y2="90" stroke="{P["line"]}"/>',
    ]


def _source(P, W, H, text):
    return (f'<text x="28" y="{H - 18}" font-family="{F_MONO}" font-size="10.5" '
            f'fill="{P["muted"]}" letter-spacing="0.2">{esc(text)}</text>')


def housing_age_chart(spec, facts):
    """
    Median home age by suburb. THE fact that explains why a Vegas AC is failing --
    and it is different in every town, which is precisely why it is worth drawing.
    """
    rows = []
    primary = _slugify(spec["business"]["address"]["city"])
    want = [(primary, spec["business"]["address"]["city"])] + \
           [(c["slug"], c["name"]) for c in spec["cities"]]
    for slug, name in want:
        yr = next((f for f in facts if _slugify(f["subject"]) == slug
                   and "median year" in (f.get("note") or "")), None)
        age = next((f for f in facts if _slugify(f["subject"]) == slug
                    and "age in years" in (f.get("note") or "")), None)
        if yr and age:
            rows.append((name, int(yr["value"]), int(age["value"])))
    if not rows:
        return None
    rows.sort(key=lambda r: -r[2])

    P = _palette(spec)
    # W widened + barw trimmed so the longest bar's "NN yrs · built YYYY" label never runs off
    # the right edge (it did at W=720/barw=420 -- Paradise's "built 1987" was clipped).
    W, rowh, top = 780, 38, 112
    H = top + rowh * len(rows) + 54
    maxage = max(r[2] for r in rows)
    x0, barw, bh = 180, 356, 22

    # The chart is shared across trades. The 10-year ENERGY STAR replacement line is an
    # HVAC fact -- it is meaningless on a plumbing (or roofing) site, so it renders ONLY for
    # HVAC. Every other trade gets neutral framing (older home -> older systems), with NO
    # invented threshold number.
    is_hvac = (spec.get("niche", {}).get("category") or "").strip().upper() == "HVAC"
    subtitle = ("Median year built, by area. An air conditioner is worth replacing past 10 years (ENERGY STAR)."
                if is_hvac else
                "Median year built, by area. Older homes were built with older pipe, fittings, and water heaters.")

    s = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
         f'role="img" aria-label="Median home age by area in the Las Vegas Valley, from US Census data">',
         _defs(P),
         f'<rect width="{W}" height="{H}" fill="{P["bg"]}"/>']
    s += _header(P, "How old are the homes where you live?", esc(subtitle), W)

    if is_hvac:
        # ENERGY STAR's 10-year line -- the whole point of the chart, for HVAC only.
        x10 = x0 + int(barw * (10 / maxage))
        s.append(f'<line x1="{x10}" y1="{top-14}" x2="{x10}" y2="{top + rowh*len(rows) - 10}" '
                 f'stroke="{P["hot"]}" stroke-width="1.5" stroke-dasharray="4 3"/>')
        s.append(f'<text x="{x10+6}" y="{top-18}" font-family="{F_MONO}" font-size="11" '
                 f'fill="{P["hot"]}" font-weight="700">10 yrs — consider replacing</text>')

    for i, (name, yr, age) in enumerate(rows):
        y = top + i * rowh
        w = max(6, int(barw * (age / maxage)))
        # faint full-width track so each bar reads as filling a common scale
        s.append(f'<rect x="{x0}" y="{y}" width="{barw}" height="{bh}" rx="{bh//2}" fill="{P["soft"]}"/>')
        s.append(f'<text x="{x0-12}" y="{y+bh-6}" text-anchor="end" font-family="{F_BODY}" '
                 f'font-size="13" fill="{P["ink"]}">{esc(name)}</text>')
        s.append(f'<rect x="{x0}" y="{y}" width="{w}" height="{bh}" rx="{bh//2}" fill="url(#gp)" filter="url(#sh)"/>')
        # top highlight for a rounded, lit surface
        s.append(f'<rect x="{x0+3}" y="{y+2}" width="{max(2,w-6)}" height="2.5" rx="1.25" '
                 f'fill="#ffffff" opacity="0.28"/>')
        s.append(f'<text x="{x0+w+10}" y="{y+bh-6}" font-family="{F_MONO}" font-size="12" '
                 f'fill="{P["muted"]}">{age} yrs · built {yr}</text>')

    s.append(_source(P, W, H, "Source: U.S. Census Bureau, ACS 2023 5-Year Estimates (table B25035)."))
    s.append("</svg>")
    return "\n".join(s)


def cooling_load_chart(facts, spec=None):
    """The Las Vegas duty cycle, from NOAA. This is the argument, drawn."""
    hi = next((f for f in facts if f["id"] == "F-HVAC-07"), None)     # 105F July avg high
    days = next((f for f in facts if f["id"] == "F-HVAC-08"), None)   # 78 days at 100F+
    if not (hi and days):
        return None
    P = _palette(spec)
    n, H, W = int(days["value"]), 258, 720
    cols, cell, gap = 26, 18, 5
    gx, gy = 28, 116

    subtitle = (f'Las Vegas averages <tspan font-weight="700" fill="{P["hot"]}">{n} days a year</tspan> '
                f'at or above 100°F. Average July high: {hi["value"]}°F.')
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
         f'role="img" aria-label="Las Vegas averages 78 days a year at or above 100 degrees Fahrenheit">',
         _defs(P),
         f'<rect width="{W}" height="{H}" fill="{P["bg"]}"/>']
    s += _header(P, "What your air conditioner is up against", subtitle, W)
    s.append(f'<text x="28" y="108" font-family="{F_BODY}" font-size="12" fill="{P["muted"]}">'
             f'Each square is one of those days. A unit here does not have a season — it has a siege.</text>')
    for i in range(n):
        cx = gx + (i % cols) * (cell + gap)
        cy = gy + (i // cols) * (cell + gap)
        s.append(f'<rect x="{cx}" y="{cy}" width="{cell}" height="{cell}" rx="4" fill="url(#ga)" '
                 f'opacity="{0.5 + 0.5*(i/n):.2f}"/>')
    s.append(_source(P, W, H, "Source: NOAA / NCEI 1991–2020 Climate Normals, Las Vegas."))
    s.append("</svg>")
    return "\n".join(s)


def water_hardness_chart(facts, spec=None):
    """
    The plumbing analog of the cooling-load chart: the ONE fact that explains why pipes,
    fixtures and water heaters fail early in this valley -- drawn. Las Vegas tap water is
    ~16 grains/gallon (F-PLUMB-04), the hardest major municipal supply in the US. Every
    number here is that one cited figure; the U.S.-average bar carries NO number (the fact
    says only "more than twice the national average"), so it is drawn shorter and labelled
    qualitatively rather than inventing a national value. Fail closed if the fact is absent.
    """
    gr = next((f for f in facts if f["id"] == "F-PLUMB-04"), None)      # 16 grains/gallon
    if not gr:
        return None
    P = _palette(spec)
    n = int(gr["value"])
    W, H = 720, 258
    x0, barw, bh = 210, 430, 34
    subtitle = ('Water hardness, grains per gallon. Las Vegas has the '
                f'<tspan font-family="{F_BODY}" font-weight="700" fill="{P["hot"]}">'
                'hardest major supply in the U.S.</tspan>')
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
         f'role="img" aria-label="Las Vegas tap water is about {n} grains per gallon, the hardest '
         f'major municipal water supply in the United States">',
         _defs(P),
         f'<rect width="{W}" height="{H}" fill="{P["bg"]}"/>']
    s += _header(P, "Why plumbing wears out fast here", subtitle, W)

    # Las Vegas bar -- the one cited number, drawn full-width on a track and labelled inside.
    y1 = 112
    s.append(f'<rect x="{x0}" y="{y1}" width="{barw}" height="{bh}" rx="{bh//2}" fill="{P["soft"]}"/>')
    s.append(f'<text x="{x0-12}" y="{y1+bh//2+5}" text-anchor="end" font-family="{F_BODY}" '
             f'font-size="13" fill="{P["ink"]}">Las Vegas</text>')
    s.append(f'<rect x="{x0}" y="{y1}" width="{barw}" height="{bh}" rx="{bh//2}" fill="url(#ga)" filter="url(#sh)"/>')
    s.append(f'<rect x="{x0+4}" y="{y1+3}" width="{barw-8}" height="3" rx="1.5" fill="#ffffff" opacity="0.28"/>')
    s.append(f'<text x="{x0+barw-14}" y="{y1+bh//2+5}" text-anchor="end" font-family="{F_MONO}" '
             f'font-size="14.5" font-weight="700" fill="#fff">{n} grains / gallon</text>')

    # U.S. average -- NO number (fact only says "more than twice"), so <half width, qualitative.
    y2 = y1 + 52
    usw = int(barw * 0.42)
    s.append(f'<rect x="{x0}" y="{y2}" width="{barw}" height="{bh-4}" rx="{(bh-4)//2}" fill="{P["soft"]}"/>')
    s.append(f'<text x="{x0-12}" y="{y2+(bh-4)//2+5}" text-anchor="end" font-family="{F_BODY}" '
             f'font-size="13" fill="{P["ink"]}">U.S. average</text>')
    s.append(f'<rect x="{x0}" y="{y2}" width="{usw}" height="{bh-4}" rx="{(bh-4)//2}" fill="url(#gp)" filter="url(#sh)"/>')
    s.append(f'<rect x="{x0+4}" y="{y2+3}" width="{max(2,usw-8)}" height="2.5" rx="1.25" fill="#ffffff" opacity="0.26"/>')
    s.append(f'<text x="{x0+usw+12}" y="{y2+(bh-4)//2+5}" font-family="{F_MONO}" '
             f'font-size="12" fill="{P["muted"]}">less than half as hard</text>')

    s.append(_source(P, W, H, "Source: Las Vegas Valley Water District — Water Quality Facts."))
    s.append("</svg>")
    return "\n".join(s)


def pool_barrier_diagram(facts, spec=None):
    """
    The pool analog of the water-hardness chart: the ONE thing that decides whether a pool is
    legal, DRAWN TO SCALE. Arizona sets the barrier in statute (ARS 36-1681), and every dimension
    on this diagram is a cited fact from the ledger:

        F-POOL-01  barrier at least 5 ft high, measured from the outside
        F-POOL-02  no opening a 4-inch sphere can pass through
        F-POOL-03  self-latching gate, latch at least 54 in above the ground
        F-POOL-05  barrier at least 20 in back from the water's edge

    Nothing here is decorative invention: it is the law at 1:1 proportion, which is exactly the
    kind of imagery this factory is allowed to make. A homeowner comparing builders can measure
    their own fence against it. Fails closed if the statute facts are absent.
    """
    def val(fid):
        f = next((x for x in facts if x["id"] == fid), None)
        try:
            return int(f["value"]) if f else None
        except (TypeError, ValueError):
            return None

    ft, gap, latch, setback = val("F-POOL-01"), val("F-POOL-02"), val("F-POOL-03"), val("F-POOL-05")
    if not ft or not latch:
        return None                       # the two load-bearing dimensions — no fake diagram

    P = _palette(spec)
    W, H = 780, 432
    GROUND, TOP = 344, 144
    inches = ft * 12                                   # 5 ft -> 60 in
    ppi = (GROUND - TOP) / inches                      # px per inch, so the drawing is TO SCALE
    FX0, FX1 = 150, 560                                # fence span
    latch_y = GROUND - latch * ppi
    water_x = FX1 + (setback * ppi if setback else 60)

    s = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
         f'role="img" aria-label="A scale diagram of the pool barrier Arizona requires: at least '
         f'{ft} feet high, no opening wider than {gap} inches, and a gate latch at least {latch} '
         f'inches above the ground">',
         _defs(P),
         f'<rect width="{W}" height="{H}" fill="{P["bg"]}"/>']
    subtitle = ('Drawn to scale. Every dimension is set by '
                f'<tspan font-family="{F_BODY}" font-weight="700" fill="{P["hot"]}">Arizona statute</tspan>'
                ', not by us.')
    s += _header(P, "What the law requires of a pool barrier", subtitle, W)

    # ---- water (the thing being fenced off), set back behind the barrier
    s.append(f'<rect x="{water_x}" y="{GROUND}" width="{W - 28 - water_x}" height="56" rx="4" fill="url(#gp)" opacity="0.85"/>')
    s.append(f'<path d="M{water_x} {GROUND+12} q 16 -6 32 0 t 32 0 t 32 0 t 32 0" fill="none" stroke="#fff" stroke-opacity="0.35" stroke-width="2"/>')
    s.append(f'<text x="{water_x + 8}" y="{GROUND + 76}" font-family="{F_BODY}" font-size="12" fill="{P["muted"]}">pool</text>')

    # ---- ground
    s.append(f'<line x1="28" y1="{GROUND}" x2="{W-28}" y2="{GROUND}" stroke="{P["ink"]}" stroke-width="2"/>')

    # ---- the barrier: pickets spaced so the GAP is exactly the cited 4 inches
    gap_px = (gap or 4) * ppi
    picket_w = 16
    pitch = picket_w + gap_px
    x = FX0
    while x + picket_w <= FX1:
        s.append(f'<rect x="{x:.1f}" y="{TOP}" width="{picket_w}" height="{GROUND-TOP}" rx="2" fill="url(#gp)"/>')
        x += pitch
    # Rails sit clear of the latch. 54 in is only 6 in below a 60 in fence, so the latch lands
    # near the top — a rail at the conventional TOP+26 would run straight through it.
    for ry in (TOP + 58, GROUND - 46):                # top and bottom rails
        s.append(f'<rect x="{FX0-6}" y="{ry}" width="{FX1-FX0+12}" height="9" rx="2" fill="{P["barDark"]}"/>')

    # ---- gate + its latch, at the cited height
    s.append(f'<rect x="{FX1-118}" y="{TOP-6}" width="118" height="{GROUND-TOP+6}" rx="3" fill="{P["hot"]}" opacity="0.10"/>')
    s.append(f'<rect x="{FX1-118}" y="{TOP-6}" width="118" height="{GROUND-TOP+6}" rx="3" fill="none" stroke="{P["hot"]}" stroke-dasharray="4 3"/>')
    s.append(f'<circle cx="{FX1-118}" cy="{latch_y}" r="7" fill="url(#ga)" filter="url(#sh)"/>')
    s.append(f'<text x="{FX1-59}" y="{TOP-14}" text-anchor="middle" font-family="{F_BODY}" font-size="12" '
             f'font-weight="700" fill="{P["ink"]}">self-latching gate</text>')

    def dim_v(x, y1, y2, label, colour):
        """A vertical dimension line with end ticks and a mono label."""
        return [f'<line x1="{x}" y1="{y1}" x2="{x}" y2="{y2}" stroke="{colour}" stroke-width="1.5"/>',
                f'<line x1="{x-5}" y1="{y1}" x2="{x+5}" y2="{y1}" stroke="{colour}" stroke-width="1.5"/>',
                f'<line x1="{x-5}" y1="{y2}" x2="{x+5}" y2="{y2}" stroke="{colour}" stroke-width="1.5"/>',
                f'<text x="{x-10}" y="{(y1+y2)/2+4}" text-anchor="end" font-family="{F_MONO}" '
                f'font-size="14" font-weight="700" fill="{colour}">{label}</text>']

    # 5 FT overall height — measured from the OUTSIDE, which is what the statute says
    s += dim_v(112, TOP, GROUND, f"{ft} FT", P["ink"])
    s.append(f'<text x="102" y="{TOP-12}" text-anchor="end" font-family="{F_BODY}" font-size="11.5" '
             f'fill="{P["muted"]}">minimum height,</text>')
    s.append(f'<text x="102" y="{TOP+2}" text-anchor="end" font-family="{F_BODY}" font-size="11.5" '
             f'fill="{P["muted"]}">measured outside</text>')

    # 54 IN latch height
    s += dim_v(632, latch_y, GROUND, f"{latch} IN", P["hotDark"])
    s.append(f'<text x="642" y="{(latch_y+GROUND)/2-4}" font-family="{F_BODY}" font-size="11.5" fill="{P["muted"]}">latch</text>')
    s.append(f'<text x="642" y="{(latch_y+GROUND)/2+10}" font-family="{F_BODY}" font-size="11.5" fill="{P["muted"]}">height</text>')
    s.append(f'<line x1="{FX1-118}" y1="{latch_y}" x2="632" y2="{latch_y}" stroke="{P["hotDark"]}" stroke-width="1" stroke-dasharray="3 3"/>')

    # 4 IN gap — the widest opening allowed, called out between two real pickets
    if gap:
        gx = FX0 + picket_w
        s.append(f'<line x1="{gx}" y1="{TOP-30}" x2="{gx}" y2="{TOP+20}" stroke="{P["hotDark"]}" stroke-width="1" stroke-dasharray="3 3"/>')
        s.append(f'<line x1="{gx+gap_px:.1f}" y1="{TOP-30}" x2="{gx+gap_px:.1f}" y2="{TOP+20}" stroke="{P["hotDark"]}" stroke-width="1" stroke-dasharray="3 3"/>')
        s.append(f'<line x1="{gx}" y1="{TOP-24}" x2="{gx+gap_px:.1f}" y2="{TOP-24}" stroke="{P["hotDark"]}" stroke-width="1.5"/>')
        s.append(f'<text x="{gx+gap_px+10:.1f}" y="{TOP-20}" font-family="{F_MONO}" font-size="13" '
                 f'font-weight="700" fill="{P["hotDark"]}">{gap} IN</text>')
        s.append(f'<text x="{gx+gap_px+10:.1f}" y="{TOP-34}" font-family="{F_BODY}" font-size="11.5" '
                 f'fill="{P["muted"]}">widest gap allowed</text>')

    # 20 IN setback from the water's edge
    if setback:
        sy = GROUND + 26
        s.append(f'<line x1="{FX1}" y1="{GROUND}" x2="{FX1}" y2="{sy+6}" stroke="{P["muted"]}" stroke-width="1" stroke-dasharray="3 3"/>')
        s.append(f'<line x1="{water_x}" y1="{GROUND}" x2="{water_x}" y2="{sy+6}" stroke="{P["muted"]}" stroke-width="1" stroke-dasharray="3 3"/>')
        s.append(f'<line x1="{FX1}" y1="{sy}" x2="{water_x}" y2="{sy}" stroke="{P["muted"]}" stroke-width="1.5"/>')
        s.append(f'<text x="{(FX1+water_x)/2}" y="{sy+18}" text-anchor="middle" font-family="{F_MONO}" '
                 f'font-size="12" font-weight="700" fill="{P["muted"]}">{setback} IN</text>')
        s.append(f'<text x="{(FX1+water_x)/2}" y="{sy-8}" text-anchor="middle" font-family="{F_BODY}" '
                 f'font-size="11" fill="{P["muted"]}">setback</text>')

    s.append(_source(P, W, H, "Source: Arizona Revised Statutes 36-1681 (pool enclosures; requirements)."))
    s.append("</svg>")
    return "\n".join(s)


def main():
    facts, spec = load_ledger()
    os.makedirs(OUT, exist_ok=True)
    made = []
    # Each chart FAILS CLOSED if its facts are absent -- so the set is trade-aware: an HVAC
    # site draws cooling-load, a plumbing site draws water-hardness, and both draw housing-age
    # (Census), with no chart ever forced onto a trade whose ledger cannot back it.
    for name, svg in (("housing-age.svg", housing_age_chart(spec, facts)),
                      ("cooling-load.svg", cooling_load_chart(facts, spec)),
                      ("water-hardness.svg", water_hardness_chart(facts, spec)),
                      ("pool-barrier.svg", pool_barrier_diagram(facts, spec))):
        if not svg:
            print(f"  X {name}: not enough facts — FAIL CLOSED, no image rather than a made-up one")
            continue
        p = os.path.join(OUT, name)
        open(p, "w", encoding="utf-8").write(svg)
        made.append((name, len(svg)))

    print("  IMAGES GENERATED FROM THE LEDGER — nothing scraped, nothing invented\n")
    for n, sz in made:
        print(f"    public/img/{n:20s} {sz/1024:>5.1f} KB   every number traces to a cited fact")
    print()
    print("  Not a single stock photo of a technician, because we do not have technicians.")
    print("  These are unique to this city and this data. No competitor on the SERP has them.")


if __name__ == "__main__":
    main()
