#!/usr/bin/env python
"""Service pages + about + contact. Same cage, same oracles, no exceptions."""
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from ledger import load_ledger, check_prose

OUT = os.path.join(os.path.dirname(HERE), "src", "content", "pages")

LIC = [
    {"type": "bullet", "text": "Nevada requires an active state contractor's licence for any work over $1,000 in combined labour and materials [F-HVAC-01]."},
    {"type": "bullet", "text": "Air conditioning work is licence class C-21 [F-HVAC-02]. Ask for the number — the Nevada State Contractors Board register is public."},
    {"type": "bullet", "text": "Unlicensed contracting carries civil penalties of up to $10,000 per violation [F-HVAC-03]."},
]

P = {

"ac-repair": {
 "h1": "AC Repair in Las Vegas", "kw": "ac repair las vegas",
 "title": "AC Repair Las Vegas | Free Quote from a Licensed Contractor",
 "desc": "AC repair in Las Vegas. Get connected with a licensed Nevada HVAC contractor for a free quote. What usually fails here, and when a repair stops being worth it.",
 "sub": "Tell us what the system is doing and we will connect you with a licensed Las Vegas HVAC contractor. Free quote, no obligation.",
 "blocks": [
  {"type": "section", "heading": "Check these three things first", "items": [
    {"type": "p", "text": "The most useful thing this page can do is save you a call-out fee. Before anyone comes out, check the thermostat is actually calling for cool, check the breaker has not tripped, and pull the filter. A filter that has been through a Las Vegas summer without a change can choke airflow badly enough to look exactly like a dead system."},
    {"type": "p", "text": "If all three are fine and it still will not cool, that is a real fault and worth a contractor."}]},
  {"type": "section", "heading": "When a repair stops making sense", "items": [
    {"type": "p", "text": "ENERGY STAR's threshold for considering replacement rather than another repair is 10 years [F-HVAC-09]. That is a guideline, not a rule — but Las Vegas is hard on the guideline. The average July high is 105°F [F-HVAC-07] and the valley runs 78 days a year at or above 100°F [F-HVAC-08], so a unit here has done considerably more work per year than the same unit in a mild climate."},
    {"type": "p", "text": "The clearest signal is refrigerant. If your system runs R-22 and needs topping up every summer, the maths has genuinely changed underneath you: R-22 has not been produced or imported in the United States since 2020 [F-HVAC-04]. Servicing is still legal, but supply is reclaimed stock only, so each recharge costs more than the last. Ask the contractor to price the repair and the replacement together."}]},
  {"type": "section", "heading": "Check the licence before work starts", "items": LIC},
  {"type": "faq", "heading": "Frequently Asked Questions", "items": [
    {"q": "How much does AC repair cost in Las Vegas?", "a": "We will not quote you a price we cannot stand behind — we are a referral service, not the contractor, and the cost depends entirely on what failed. The contractor quotes it, free and with no obligation, and you decide from there."},
    {"q": "How do I know if it is worth repairing?", "a": "ENERGY STAR suggests considering replacement once an air conditioner is more than 10 years old [F-HVAC-09]. Ask for both quotes — the repair and the replacement — and compare them over three summers rather than one."},
    {"q": "Are you an HVAC contractor?", "a": "No. This site is a referral service. We connect you with a licensed Nevada HVAC contractor, and they do the work."}]}]},

"ac-installation": {
 "h1": "AC Installation in Las Vegas", "kw": "ac installation las vegas",
 "title": "AC Installation Las Vegas | Free Quote, Licensed Contractor",
 "desc": "AC installation in Las Vegas. Nevada has a higher efficiency floor than most of the US — here is what a new system must legally meet, and how to check the quote.",
 "sub": "Get connected with a licensed Las Vegas HVAC contractor for a free installation quote. No obligation.",
 "blocks": [
  {"type": "section", "heading": "Nevada has a higher legal floor than most of the country", "items": [
    {"type": "p", "text": "This is the single most useful thing to know before you accept an installation quote. Nevada sits in the Department of Energy Southwest region, which sets a stricter efficiency minimum than most of the United States."},
    {"type": "bullet", "text": "New residential central air under 45,000 Btu must meet SEER2 14.3 [F-HVAC-05]."},
    {"type": "bullet", "text": "45,000 Btu and above must meet SEER2 13.8 [F-HVAC-06]."},
    {"type": "p", "text": "Both took effect in January 2023 [F-HVAC-05]. A system that does not meet the floor cannot legally be installed here — so if one quote is dramatically cheaper than the others, the first question is which unit it is for."}]},
  {"type": "section", "heading": "Why efficiency matters more here than almost anywhere", "items": [
    {"type": "p", "text": "An air conditioner in this valley runs against an average July high of 105°F [F-HVAC-07], for 78 days a year at or above 100°F [F-HVAC-08]. The efficiency rating you accept at installation is most of what you will pay to run the thing for the next decade. It is not a specification-sheet detail; it is the bill."}]},
  {"type": "section", "heading": "Check the licence before work starts", "items": LIC},
  {"type": "faq", "heading": "Frequently Asked Questions", "items": [
    {"q": "What SEER2 rating do I legally need in Las Vegas?", "a": "Under 45,000 Btu: SEER2 14.3 [F-HVAC-05]. 45,000 Btu and above: SEER2 13.8 [F-HVAC-06]. Nevada is in the Department of Energy Southwest region, which is stricter than most of the country."},
    {"q": "Should I replace rather than repair?", "a": "ENERGY STAR suggests considering replacement once a system passes 10 years [F-HVAC-09]. If yours also runs R-22 — unavailable new in the United States since 2020 [F-HVAC-04] — the running cost of keeping it alive climbs every year."},
    {"q": "Do you install the system?", "a": "No. We are a referral service. A licensed Nevada contractor quotes and performs the installation."}]}]},

"heating-repair": {
 "h1": "Heating & Furnace Repair in Las Vegas", "kw": "furnace repair las vegas",
 "title": "Furnace Repair Las Vegas | Free Quote, Licensed Contractor",
 "desc": "Heating and furnace repair in Las Vegas. Get connected with a licensed Nevada contractor for a free quote — and check the licence before work starts.",
 "sub": "Get connected with a licensed Las Vegas HVAC contractor for a free heating quote. No obligation.",
 "blocks": [
  {"type": "section", "heading": "Heating in a cooling town", "items": [
    {"type": "p", "text": "Las Vegas is a cooling market first — the valley runs 78 days a year at or above 100°F [F-HVAC-08] — and heating equipment here often gets far less attention than the air conditioning it shares ductwork with. That is exactly why a heating fault tends to show up as a surprise on the first genuinely cold night."},
    {"type": "p", "text": "If the system is a heat pump rather than a furnace, the same unit does both jobs, and the same age logic applies: ENERGY STAR suggests considering replacement once a heat pump or air conditioner is more than 10 years old [F-HVAC-09]."}]},
  {"type": "section", "heading": "Check the licence before work starts", "items": LIC},
  {"type": "faq", "heading": "Frequently Asked Questions", "items": [
    {"q": "Do you repair furnaces?", "a": "We do not — we are a referral service. We connect you with a licensed Nevada HVAC contractor who does the work and gives you the quote."},
    {"q": "Does my heating contractor need a licence?", "a": "In Nevada, any contracting work over $1,000 in combined labour and materials requires an active state licence [F-HVAC-01]. Air conditioning and refrigeration work is class C-21 [F-HVAC-02]. Unlicensed contracting carries penalties of up to $10,000 per violation [F-HVAC-03]."}]}]},

"emergency-ac-repair": {
 "h1": "Emergency AC Repair in Las Vegas", "kw": "emergency ac repair las vegas",
 "title": "Emergency AC Repair Las Vegas | Licensed Contractor",
 "desc": "Emergency AC repair in Las Vegas. A dead air conditioner in a 105°F July is not a maintenance issue. Get connected with a licensed contractor now.",
 "sub": "Air conditioner dead? Tell us what happened and we will connect you with a licensed Las Vegas HVAC contractor.",
 "blocks": [
  {"type": "section", "heading": "In this valley, a dead AC is a safety problem", "items": [
    {"type": "p", "text": "The average July high in Las Vegas is 105°F [F-HVAC-07], and the valley spends 78 days a year at or above 100°F [F-HVAC-08]. An indoor space without working cooling does not stay comfortable-but-warm here; it climbs. Treat a failure in high summer as urgent, particularly if anyone in the house is elderly, very young, or unwell."},
    {"type": "p", "text": "Two checks worth thirty seconds before you call: has the breaker tripped, and is the filter completely blocked? Both are common, both look like total failure, and neither needs a contractor."}]},
  {"type": "section", "heading": "Check the licence before work starts", "items": [
    {"type": "p", "text": "Urgency is exactly when people skip this, and it is exactly when it matters. Ask for the licence number even at 9pm."}] + LIC},
  {"type": "faq", "heading": "Frequently Asked Questions", "items": [
    {"q": "Can someone come out tonight?", "a": "That depends on the contractor's availability, and we will not promise you a response time we do not control. We are a referral service — we pass the job to a licensed Las Vegas HVAC contractor, and they tell you when they can be there."},
    {"q": "What should I do while I wait?", "a": "Check the breaker and the filter — both are common causes that look like total failure. Beyond that, in a valley that runs 78 days a year at or above 100°F [F-HVAC-08], get out of the heat if the house is climbing."}]}]},

"about": {
 "h1": "About Vegas HVAC Quotes", "kw": "vegas hvac quotes",
 "title": "About | Vegas HVAC Quotes",
 "desc": "We are a referral service, not an HVAC contractor. Here is exactly what that means, and why we tell you things that lose us the call.",
 "sub": "What this site is, plainly.",
 "blocks": [
  {"type": "section", "heading": "What we are, and what we are not", "items": [
    {"type": "p", "text": "This page is not going to tell you we are the best HVAC company in Las Vegas. We are not an HVAC company at all."},
    {"type": "p", "text": "Vegas HVAC Quotes is a referral service. We hold no Nevada contractor's licence, employ no technicians, own no trucks, and have never repaired an air conditioner. When you call or send the form, the job goes to a licensed HVAC contractor working in the valley. They quote it, and they do the work. That is the whole arrangement, and you should know it before you use the site."},
    {"type": "p", "text": "We get paid when a contractor takes the call. So the incentive to overstate things exists, which is exactly why the rest of this site is written the way it is."}]},
  {"type": "section", "heading": "How to check the contractor — not us", "items": [
    {"type": "p", "text": "The credential that matters is theirs, not ours, and it is public."},
    ] + LIC},
  {"type": "section", "heading": "Why we tell you when not to call", "items": [
    {"type": "p", "text": "Several pages here tell you to check your breaker and your filter before booking anyone. That advice costs us money — a homeowner who fixes it themselves is a call we do not get paid for."},
    {"type": "p", "text": "We do it anyway, because the alternative is being one more site that gets a contractor into your house on a problem that did not need one. The valley runs 78 days a year at or above 100°F [F-HVAC-08]. There is plenty of genuine work here. We do not need to manufacture any."}]}]},

"contact": {
 "h1": "Contact Vegas HVAC Quotes", "kw": "contact vegas hvac quotes",
 "title": "Contact | Vegas HVAC Quotes",
 "desc": "Tell us what your air conditioner is doing and we will connect you with a licensed Las Vegas HVAC contractor. Free quote, no obligation.",
 "sub": "Tell us what the system is doing. We will pass it to a licensed contractor covering the Las Vegas Valley.",
 "blocks": [
  {"type": "section", "heading": "What happens when you send this", "items": [
    {"type": "p", "text": "Your details go to a licensed HVAC contractor working in the Las Vegas Valley. They contact you, look at the problem, and quote it. The quote is free and there is no obligation to accept it."},
    {"type": "p", "text": "We are a referral service, not the contractor. We will not be the ones turning up."}]},
  {"type": "section", "heading": "Ask them for the licence number", "items": LIC}]},
}


def main():
    facts, spec = load_ledger()
    ok = 0
    for slug, p in P.items():
        pg = {"slug": slug, "focusKeyword": p["kw"], "h1": p["h1"], "heroSub": p["sub"],
              "title": p["title"], "description": p["desc"], "blocks": p["blocks"]}
        text = "\n".join([pg["h1"], pg["heroSub"], pg["title"], pg["description"]] +
                         [b.get("heading", "") for b in pg["blocks"]] +
                         [it.get("text") or (it.get("q", "") + "\n" + it.get("a", ""))
                          for b in pg["blocks"] for it in b["items"]])
        bn, bp = check_prose(text, facts, spec)
        if bn or bp:
            print(f"  X {slug}: numbers={bn} nouns={bp}")
            continue
        json.dump(pg, open(os.path.join(OUT, slug + ".json"), "w", encoding="utf-8"),
                  indent=2, ensure_ascii=False)
        print(f"  OK {slug:22s} {len(text.split()):>4} words — grounded")
        ok += 1
    print(f"\n  {ok}/{len(P)} pages written")


if __name__ == "__main__":
    main()
