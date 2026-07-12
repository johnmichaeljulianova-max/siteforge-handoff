#!/usr/bin/env python
"""
Build the city + service pages FROM EACH PAGE'S OWN FACTS.

    python tools/build_pages.py

This is the doorway defence made mechanical. A city page is not a template with the
town's name swapped in -- it is written from that town's OWN Census numbers, and those
numbers really are different:

    Paradise      median home 1987   (39 years old)
    Enterprise    median home 2006   (20 years old)

A 19-year gap. ENERGY STAR's replace-it threshold is 10 years, so those two towns are at
completely different points in the AC replacement cycle, and the honest page for each one
says a different thing. You cannot write near-duplicate pages out of non-overlapping truth
-- which is the point. The uniqueness is a CONSEQUENCE of the grounding, not a trick
layered on top of it.

Every sentence carries the fact id it came from, and ledger.check_prose() then verifies
that every number and proper noun on the finished page traces back to the ledger.
"""
import json, os, re, sys, io

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from ledger import load_ledger, check_prose
from generate import relevant_facts, _slugify

ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "src", "content", "pages")


def fget(facts, city_slug, note_key):
    """Pull one Census fact for a city by what its note MEANS."""
    for f in facts:
        if _slugify(f["subject"]) == city_slug and note_key in (f.get("note") or ""):
            return f
    return None


def city_page(spec, facts, city):
    slug = city["slug"]
    name = city["name"]
    k = relevant_facts(facts, spec, slug)

    yr = fget(k, slug, "median year")
    age = fget(k, slug, "age in years")
    units = fget(k, slug, "total housing units")
    own = fget(k, slug, "OWNER-occupied")
    if not (yr and age):
        return None                       # FAIL CLOSED: no local truth, no page

    y, a = int(yr["value"]), int(age["value"])
    # The one thing that actually differs between these towns, and it is not decoration.
    if a >= 35:
        stock = (f"The median {name} home was built in {y} [{yr['id']}] — {a} years ago "
                 f"[{age['id']}]. That is old for this valley. ENERGY STAR's threshold for "
                 f"considering replacement rather than another repair is 10 years "
                 f"[F-HVAC-09], so a typical {name} system is likely on its third unit, or "
                 f"overdue for it.")
        angle = (f"In a neighbourhood of {y}-era homes [{yr['id']}], the question is usually "
                 f"not whether this AC can be repaired. It is whether repairing it again is "
                 f"the cheaper answer. Ask the contractor to price both.")
    elif a <= 24:
        stock = (f"The median {name} home was built in {y} [{yr['id']}] — {a} years ago "
                 f"[{age['id']}]. That is young by valley standards, which changes what is "
                 f"likely wrong. ENERGY STAR puts the replace-or-repair threshold at 10 years "
                 f"[F-HVAC-09], and much of {name} is only now crossing it.")
        angle = (f"On a {y}-era system [{yr['id']}], a failure is more often a component — a "
                 f"capacitor, a contactor, a fan motor — than a worn-out machine. It is worth "
                 f"getting it repaired before anyone sells you a replacement.")
    else:
        stock = (f"The median {name} home was built in {y} [{yr['id']}] — {a} years ago "
                 f"[{age['id']}]. That puts the typical system right at the decision point: "
                 f"ENERGY STAR suggests considering replacement once an air conditioner is "
                 f"more than 10 years old [F-HVAC-09].")
        angle = (f"At {a} years [{age['id']}], the honest answer is usually 'it depends on the "
                 f"repair'. A cheap fix on a {y}-era system is worth doing; a big one may not "
                 f"be. A licensed contractor should be willing to quote you both ways.")

    items = [{"type": "p", "text": stock}, {"type": "p", "text": angle}]
    if units:
        items.append({"type": "p", "text":
            f"{name} has {int(units['value']):,} housing units [{units['id']}], and every one "
            f"of them is cooling against the same climate: an average July high of 105°F "
            f"[F-HVAC-07] and 78 days a year at or above 100°F [F-HVAC-08]."})

    return {
        "slug": slug,
        "focusKeyword": f"ac repair {name.lower()}",
        "h1": f"AC Repair in {name}, NV",
        "heroSub": (f"Describe the problem and we'll connect you with a licensed HVAC "
                    f"contractor covering {name}. Free quote, no obligation. We're a "
                    f"referral service — the contractor does the work."),
        "title": f"AC Repair {name} NV | Free Quote, Licensed Contractor",
        "description": (f"AC repair in {name}, NV. Get connected with a licensed Nevada HVAC "
                        f"contractor for a free quote. What breaks in {y}-era {name} homes, "
                        f"and why."),
        "blocks": [
            {"type": "section", "heading": f"What the housing stock in {name} tells you",
             "items": items},
            {"type": "section", "heading": "Check the licence before work starts",
             "items": [
                {"type": "p", "text":
                    "This site is a referral service and holds no contractor's licence. The "
                    "contractor holds it, and you should check it."},
                {"type": "bullet", "text":
                    "Nevada requires an active state contractor's licence for any work over "
                    "$1,000 in combined labour and materials [F-HVAC-01]."},
                {"type": "bullet", "text":
                    "Air conditioning and refrigeration work is licence class C-21 [F-HVAC-02]. "
                    "Ask for the number; the Nevada State Contractors Board register is public."},
                {"type": "bullet", "text":
                    "Unlicensed contracting carries civil penalties of up to $10,000 per "
                    "violation [F-HVAC-03]."}]},
            {"type": "faq", "heading": "Frequently Asked Questions", "items": [
                {"q": f"Do you service {name}?",
                 "a": (f"We connect {name} homeowners with licensed HVAC contractors covering "
                       f"the Las Vegas Valley. We are not the contractor — we pass the job to "
                       f"one, and they quote it.")},
                {"q": f"Is my {name} system old enough to replace?",
                 "a": (f"The median home here dates from {y} [{yr['id']}], so the typical system "
                       f"is around {a} years old [{age['id']}]. ENERGY STAR suggests considering "
                       f"replacement past 10 years [F-HVAC-09]. Yours may be newer or older — a "
                       f"licensed contractor should quote both the repair and the replacement so "
                       f"you can compare.")},
                {"q": "Why does refrigerant cost so much on an older unit?",
                 "a": ("If it runs on R-22, that is why. R-22 has not been produced or imported "
                       "in the United States since 2020 [F-HVAC-04]. Servicing an existing system "
                       "is still legal, but the supply is reclaimed stock only, so the price only "
                       "moves one way.")}]}
        ],
    }


def main():
    facts, spec = load_ledger()
    wrote, failed = [], []
    for city in spec["cities"]:
        pg = city_page(spec, facts, city)
        if not pg:
            failed.append(city["slug"]); continue
        # THE ORACLE RUNS ON EVERY GENERATED PAGE. No page ships unchecked.
        text = "\n".join([pg["h1"], pg["heroSub"], pg["title"], pg["description"]] +
                         [b.get("heading", "") for b in pg["blocks"]] +
                         [it.get("text") or (it.get("q", "") + "\n" + it.get("a", ""))
                          for b in pg["blocks"] for it in b["items"]])
        bn, bp = check_prose(text, facts, spec)
        if bn or bp:
            failed.append(f"{city['slug']}: numbers={bn} nouns={bp}")
            continue
        json.dump(pg, open(os.path.join(OUT, city["slug"] + ".json"), "w", encoding="utf-8"),
                  indent=2, ensure_ascii=False)
        wrote.append((city["slug"], len(text.split())))

    print(f"  {len(wrote)} city pages written, each from its OWN facts\n")
    for s, w in wrote:
        print(f"    {s:18s} {w:>4} words   grounded: every number + proper noun traces to a fact")
    if failed:
        print(f"\n  FAILED (fail-closed — no page rather than an invented one):")
        for f in failed:
            print(f"    X {f}")


if __name__ == "__main__":
    main()
