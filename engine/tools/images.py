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

C = {"ink": "#16202b", "muted": "#5b6a78", "line": "#e2e8f0",
     "bar": "#0b4f6c", "hot": "#e07a3f", "bg": "#ffffff"}


def esc(s):
    return (s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))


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

    # W widened + barw trimmed so the longest bar's "NN yrs · built YYYY" label never runs off
    # the right edge (it did at W=720/barw=420 -- Paradise's "built 1987" was clipped).
    W, rowh, top = 780, 34, 96
    H = top + rowh * len(rows) + 62
    maxage = max(r[2] for r in rows)
    x0, barw = 175, 360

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
         f'<rect width="{W}" height="{H}" fill="{C["bg"]}"/>',
         f'<text x="24" y="34" font-family="system-ui,sans-serif" font-size="17" font-weight="600" '
         f'fill="{C["ink"]}">How old are the homes where you live?</text>',
         f'<text x="24" y="58" font-family="system-ui,sans-serif" font-size="13" fill="{C["muted"]}">'
         f'{subtitle}</text>',
         f'<line x1="24" y1="74" x2="{W-24}" y2="74" stroke="{C["line"]}"/>']

    if is_hvac:
        # ENERGY STAR's 10-year line -- the whole point of the chart, for HVAC only.
        x10 = x0 + int(barw * (10 / maxage))
        s.append(f'<line x1="{x10}" y1="{top-12}" x2="{x10}" y2="{top + rowh*len(rows) - 8}" '
                 f'stroke="{C["hot"]}" stroke-width="1.5" stroke-dasharray="4 3"/>')
        s.append(f'<text x="{x10+6}" y="{top-16}" font-family="system-ui,sans-serif" font-size="11" '
                 f'fill="{C["hot"]}" font-weight="600">10 yrs — consider replacing</text>')

    for i, (name, yr, age) in enumerate(rows):
        y = top + i * rowh
        w = max(3, int(barw * (age / maxage)))
        s.append(f'<text x="{x0-10}" y="{y+15}" text-anchor="end" font-family="system-ui,sans-serif" '
                 f'font-size="13" fill="{C["ink"]}">{esc(name)}</text>')
        s.append(f'<rect x="{x0}" y="{y+3}" width="{w}" height="17" rx="2" fill="{C["bar"]}"/>')
        s.append(f'<text x="{x0+w+8}" y="{y+16}" font-family="system-ui,sans-serif" font-size="12" '
                 f'fill="{C["muted"]}">{age} yrs · built {yr}</text>')

    s.append(f'<text x="24" y="{H-20}" font-family="system-ui,sans-serif" font-size="11" '
             f'fill="{C["muted"]}">Source: U.S. Census Bureau, American Community Survey 2023 '
             f'5-Year Estimates (table B25035).</text>')
    s.append("</svg>")
    return "\n".join(s)


def cooling_load_chart(facts):
    """The Las Vegas duty cycle, from NOAA. This is the argument, drawn."""
    hi = next((f for f in facts if f["id"] == "F-HVAC-07"), None)     # 105F July avg high
    days = next((f for f in facts if f["id"] == "F-HVAC-08"), None)   # 78 days at 100F+
    if not (hi and days):
        return None
    n, H, W = int(days["value"]), 250, 720
    cols, cell, gap = 26, 18, 4
    gx, gy = 24, 108

    s = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
         f'role="img" aria-label="Las Vegas averages 78 days a year at or above 100 degrees Fahrenheit">',
         f'<rect width="{W}" height="{H}" fill="{C["bg"]}"/>',
         f'<text x="24" y="34" font-family="system-ui,sans-serif" font-size="17" font-weight="600" '
         f'fill="{C["ink"]}">What your air conditioner is up against</text>',
         f'<text x="24" y="58" font-family="system-ui,sans-serif" font-size="13" fill="{C["muted"]}">'
         f'Las Vegas averages <tspan font-weight="600" fill="{C["hot"]}">{n} days a year</tspan> '
         f'at or above 100°F. Average July high: {hi["value"]}°F.</text>',
         f'<text x="24" y="84" font-family="system-ui,sans-serif" font-size="12" fill="{C["muted"]}">'
         f'Each square is one of those days. A unit here does not have a season — it has a siege.</text>']
    for i in range(n):
        cx = gx + (i % cols) * (cell + gap)
        cy = gy + (i // cols) * (cell + gap)
        s.append(f'<rect x="{cx}" y="{cy}" width="{cell}" height="{cell}" rx="3" fill="{C["hot"]}" '
                 f'opacity="{0.55 + 0.45*(i/n):.2f}"/>')
    s.append(f'<text x="24" y="{H-14}" font-family="system-ui,sans-serif" font-size="11" '
             f'fill="{C["muted"]}">Source: NOAA / NCEI 1991–2020 Climate Normals, Las Vegas.</text>')
    s.append("</svg>")
    return "\n".join(s)


def water_hardness_chart(facts):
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
    n = int(gr["value"])
    W, H = 720, 250
    x0, barw = 210, 430
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
         f'role="img" aria-label="Las Vegas tap water is about {n} grains per gallon, the hardest '
         f'major municipal water supply in the United States">',
         f'<rect width="{W}" height="{H}" fill="{C["bg"]}"/>',
         f'<text x="24" y="34" font-family="system-ui,sans-serif" font-size="17" font-weight="600" '
         f'fill="{C["ink"]}">Why plumbing wears out fast here</text>',
         f'<text x="24" y="58" font-family="system-ui,sans-serif" font-size="13" fill="{C["muted"]}">'
         f'Water hardness, grains per gallon. Las Vegas has the '
         f'<tspan font-weight="600" fill="{C["hot"]}">hardest major supply in the U.S.</tspan></text>',
         f'<line x1="24" y1="74" x2="{W-24}" y2="74" stroke="{C["line"]}"/>']
    # Las Vegas bar -- the one cited number, drawn full-width and labelled.
    y1 = 104
    s.append(f'<text x="{x0-10}" y="{y1+19}" text-anchor="end" font-family="system-ui,sans-serif" '
             f'font-size="13" fill="{C["ink"]}">Las Vegas</text>')
    s.append(f'<rect x="{x0}" y="{y1}" width="{barw}" height="28" rx="3" fill="{C["hot"]}"/>')
    s.append(f'<text x="{x0+barw-10}" y="{y1+20}" text-anchor="end" font-family="system-ui,sans-serif" '
             f'font-size="14" font-weight="700" fill="#fff">{n} grains / gallon</text>')
    # U.S. average -- NO number (fact only says "more than twice"), so <half width, qualitative.
    y2 = 150
    s.append(f'<text x="{x0-10}" y="{y2+18}" text-anchor="end" font-family="system-ui,sans-serif" '
             f'font-size="13" fill="{C["ink"]}">U.S. average</text>')
    s.append(f'<rect x="{x0}" y="{y2}" width="{int(barw*0.42)}" height="26" rx="3" fill="{C["bar"]}"/>')
    s.append(f'<text x="{x0+int(barw*0.42)+10}" y="{y2+18}" font-family="system-ui,sans-serif" '
             f'font-size="12" fill="{C["muted"]}">less than half as hard</text>')
    s.append(f'<text x="24" y="{H-16}" font-family="system-ui,sans-serif" font-size="11" '
             f'fill="{C["muted"]}">Source: Las Vegas Valley Water District — Water Quality Facts.</text>')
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
                      ("cooling-load.svg", cooling_load_chart(facts)),
                      ("water-hardness.svg", water_hardness_chart(facts))):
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
