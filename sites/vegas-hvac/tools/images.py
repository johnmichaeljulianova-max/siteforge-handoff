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

ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "public", "img")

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

    W, rowh, top = 720, 34, 96
    H = top + rowh * len(rows) + 62
    maxage = max(r[2] for r in rows)
    x0, barw = 190, 420

    s = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
         f'role="img" aria-label="Median home age by area in the Las Vegas Valley, from US Census data">',
         f'<rect width="{W}" height="{H}" fill="{C["bg"]}"/>',
         f'<text x="24" y="34" font-family="system-ui,sans-serif" font-size="17" font-weight="600" '
         f'fill="{C["ink"]}">How old are the homes where you live?</text>',
         f'<text x="24" y="58" font-family="system-ui,sans-serif" font-size="13" fill="{C["muted"]}">'
         f'Median year built, by area. An air conditioner is worth replacing past 10 years (ENERGY STAR).</text>',
         f'<line x1="24" y1="74" x2="{W-24}" y2="74" stroke="{C["line"]}"/>']

    # ENERGY STAR's 10-year line -- the whole point of the chart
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


def main():
    facts, spec = load_ledger()
    os.makedirs(OUT, exist_ok=True)
    made = []
    for name, svg in (("housing-age.svg", housing_age_chart(spec, facts)),
                      ("cooling-load.svg", cooling_load_chart(facts))):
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
