#!/usr/bin/env python
"""
Write the city pages — one at a time, from each town's OWN facts.

WHY THIS IS NOT A TEMPLATE, AND WHY THAT MATTERS
------------------------------------------------
The first version of this file WAS a template: three prose skeletons (old / middle / new
housing stock) with the numbers slotted in. It passed the grounding oracle perfectly --
every figure traced to a Census fact -- and it FAILED the near-duplicate check at 78%.

    Paradise (1987) vs Sunrise Manor (1991)     78% identical
    Enterprise (2006) vs North Las Vegas (2002) 77% identical

That is a doorway generator. Grounded, cited, and still a doorway. A template with slots
produces the same page wearing a different hat, no matter how true the numbers in the
slots are. Google's scaled-content policy is about exactly this shape.

The fix is not a better template. It is HAVING SOMETHING DIFFERENT TO SAY -- and the
Census gives us that, if we actually read it instead of just interpolating it:

    Paradise        41% owner-occupied  -> MOST READERS ARE TENANTS. Different advice
                                           entirely: it is the landlord's bill, not theirs.
    Sunrise Manor   $55,034 income, $290,900 homes, built 1991
                                        -> repair-vs-replace is a real financial squeeze,
                                           and a fast replacement pitch deserves scrutiny.
    Enterprise      built 2006, $93,980 income
                                        -> newest stock: it is usually a COMPONENT, not a
                                           dead machine. Do not get sold a replacement.
    Henderson       66% owners, $465,000 homes
                                        -> owner's decision, attached to a valuable asset.
    Spring Valley   50% owners          -> half the readers rent. Work out whose bill first.

Same trade, same climate facts, six genuinely different pages -- because six genuinely
different things are true. The uniqueness is a CONSEQUENCE of the grounding, not a coat
of paint over it.
"""
import json, os, sys, io

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from ledger import load_ledger, check_prose

ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "src", "content", "pages")

LIC = [
    {"type": "p", "text": "This site is a referral service and holds no contractor's licence. The contractor holds it, and they are the one to check."},
    {"type": "bullet", "text": "Nevada requires an active state contractor's licence for any work over $1,000 in combined labour and materials [F-HVAC-01]."},
    {"type": "bullet", "text": "Air conditioning work is licence class C-21 [F-HVAC-02]. Ask for the number — the Nevada State Contractors Board register is public."},
    {"type": "bullet", "text": "Unlicensed contracting carries civil penalties of up to $10,000 per violation [F-HVAC-03]."},
]

PAGES = {

"paradise": {
 "name": "Paradise", "kw": "ac repair paradise",
 "desc": "AC repair in Paradise, NV. Most of Paradise rents — so start by working out whose bill this actually is.",
 "blocks": [
  {"type": "section", "heading": "Before anything else: do you rent?", "items": [
    {"type": "p", "text": "Paradise is unusual in this valley. Only 41% of occupied homes here are owner-occupied [F-PARADISE-05], which means most people reading this page are tenants — and a broken air conditioner is not their bill to pay."},
    {"type": "p", "text": "If you rent, contact your landlord or property manager first, in writing, and keep the message. An air conditioner is not a luxury here: the average July high is 105°F [F-HVAC-07] and the valley spends 78 days a year at or above 100°F [F-HVAC-08]. Do not pay a contractor out of pocket and hope to be reimbursed. Get the owner to authorise the work."},
    {"type": "p", "text": "If you own the place — or you are the landlord — read on."}]},
  {"type": "section", "heading": "Paradise has the oldest housing stock around", "items": [
    {"type": "p", "text": "The median Paradise home was built in 1987 [F-PARADISE-02] — 39 years ago [F-PARADISE-03]. Nowhere else in this part of the valley is close. ENERGY STAR's threshold for considering replacement rather than another repair is 10 years [F-HVAC-09], so a typical Paradise system is on its third machine, or overdue for it."},
    {"type": "p", "text": "That age brings one specific problem: refrigerant. If the system still runs R-22, a recharge is punishing. R-22 has not been produced or imported in the United States since 2020 [F-HVAC-04]. Servicing an existing system is still legal, but the supply is reclaimed stock only, and the price moves in one direction. Two or three summers of recharges on a 1987-era system [F-PARADISE-02] can cost more than putting that money toward a replacement."},
    {"type": "p", "text": "Against a median home value of $358,400 [F-PARADISE-04], that decision is not academic. Ask the contractor to quote the repair AND the replacement, and compare them across three summers, not one."}]},
  {"type": "section", "heading": "Check the licence before work starts", "items": LIC},
  {"type": "faq", "heading": "Frequently Asked Questions", "items": [
    {"q": "I rent in Paradise. Do I have to pay for AC repair?", "a": "Almost certainly not — that is between you and the owner, and most of Paradise rents: owner-occupancy is 41% [F-PARADISE-05]. Contact the landlord in writing and keep a record. Given 78 days a year at or above 100°F [F-HVAC-08], a dead air conditioner is not a minor request."},
    {"q": "Why is refrigerant so expensive on my Paradise unit?", "a": "Because the housing here is old. The median home dates from 1987 [F-PARADISE-02], and a system from that era may still run R-22, which has not been produced or imported in the United States since 2020 [F-HVAC-04]. Existing systems can still be serviced, but only from reclaimed stock."},
    {"q": "Is it worth repairing a system this old?", "a": "Sometimes. At a median housing age of 39 years [F-PARADISE-03] it depends entirely on the repair. ENERGY STAR suggests considering replacement past 10 years [F-HVAC-09]. Have a licensed contractor price both, then decide."}]}]},

"sunrise-manor": {
 "name": "Sunrise Manor", "kw": "ac repair sunrise manor",
 "desc": "AC repair in Sunrise Manor, NV. Older homes, tighter budgets. How to judge a replacement pitch before you agree to it.",
 "blocks": [
  {"type": "section", "heading": "The repair-or-replace question is sharper here", "items": [
    {"type": "p", "text": "Sunrise Manor has the lowest median household income in this part of the valley at $55,034 [F-SUNRISE-MAN-07], and the lowest median home value at $290,900 [F-SUNRISE-MAN-04]. It also has old housing: the median home was built in 1991 [F-SUNRISE-MAN-02], which is 35 years ago [F-SUNRISE-MAN-03]."},
    {"type": "p", "text": "That combination matters. A contractor who walks in and immediately recommends a full replacement is asking for a large share of what many households here earn in a month. That is not automatically wrong — but it is a recommendation that has earned a second look, and a written quote for the repair alongside it."},
    {"type": "p", "text": "ENERGY STAR's guidance is to consider replacement once an air conditioner passes 10 years [F-HVAC-09]. Consider is the word. On a 1991-era home [F-SUNRISE-MAN-02] a well-chosen repair can still buy several summers, and in a place that runs 78 days a year at or above 100°F [F-HVAC-08], several summers is real money."}]},
  {"type": "section", "heading": "What to ask for, specifically", "items": [
    {"type": "bullet", "text": "A written quote for the repair, and a separate written quote for the replacement. Compare them across three summers, not one call-out."},
    {"type": "bullet", "text": "If they say it needs refrigerant every year, ask which refrigerant. R-22 has not been produced or imported in the United States since 2020 [F-HVAC-04], so on an older unit those recharges get worse every year — and that genuinely does change the maths."},
    {"type": "bullet", "text": "If they quote a replacement, ask what SEER2 rating it meets. Nevada sits in the Department of Energy Southwest region: new residential central AC under 45,000 Btu must meet SEER2 14.3 [F-HVAC-05], and 45,000 Btu and above must meet SEER2 13.8 [F-HVAC-06]. A suspiciously cheap unit may not be legal to install here at all."}]},
  {"type": "section", "heading": "Check the licence before work starts", "items": LIC},
  {"type": "faq", "heading": "Frequently Asked Questions", "items": [
    {"q": "Should I repair or replace my Sunrise Manor AC?", "a": "Get both quoted in writing before deciding. The median home here was built in 1991 [F-SUNRISE-MAN-02], so many systems are past ENERGY STAR's 10-year consider-replacement mark [F-HVAC-09] — but consider is not must. A good repair on an older unit can be the right answer, especially against a median home value of $290,900 [F-SUNRISE-MAN-04]."},
    {"q": "How do I know a replacement quote is fair?", "a": "Ask what SEER2 rating the unit meets. In Nevada, new central AC under 45,000 Btu must hit SEER2 14.3 [F-HVAC-05]. A quote well below every other one may be for equipment that cannot legally be installed here."},
    {"q": "Is the contractor licensed?", "a": "Ask, and check. Nevada requires a licence for work over $1,000 [F-HVAC-01], air conditioning is class C-21 [F-HVAC-02], and unlicensed contracting carries penalties of up to $10,000 per violation [F-HVAC-03]. This site is not the contractor — we connect you with one."}]}]},

"henderson": {
 "name": "Henderson", "kw": "ac repair henderson",
 "desc": "AC repair in Henderson, NV. Two-thirds of Henderson owns, and the systems are hitting the replacement window. How to judge the quote.",
 "blocks": [
  {"type": "section", "heading": "Henderson is an owner's market, and that changes the decision", "items": [
    {"type": "p", "text": "Henderson has the highest owner-occupancy in this part of the valley — 66% of occupied homes [F-HENDERSON-05] — and the highest median home value at $465,000 [F-HENDERSON-04]. If the AC dies here, it is your call and your bill, and it is attached to an asset worth protecting."},
    {"type": "p", "text": "The median Henderson home was built in 2000 [F-HENDERSON-02], making it 26 years old [F-HENDERSON-03]. That puts the typical system squarely past ENERGY STAR's 10-year threshold for considering replacement [F-HVAC-09] — often on a second unit that is itself middle-aged."},
    {"type": "p", "text": "With 136,901 housing units [F-HENDERSON-06] all cooling against an average July high of 105°F [F-HVAC-07], Henderson contractors are stretched in summer. Book earlier in the day if you can."}]},
  {"type": "section", "heading": "If you are being quoted a replacement", "items": [
    {"type": "p", "text": "Nevada sits in the Department of Energy Southwest region, which sets a higher efficiency floor than most of the country. Since January 2023, a new residential central AC under 45,000 Btu must meet SEER2 14.3 [F-HVAC-05]; 45,000 Btu and above must meet SEER2 13.8 [F-HVAC-06]. Ask which rating the proposed unit carries. A system that does not meet the floor cannot legally be installed here."},
    {"type": "p", "text": "On a $465,000 home [F-HENDERSON-04] running against 78 days a year of 100°F-plus heat [F-HVAC-08], the efficiency of the replacement is not a detail. It is most of what you will pay to run it for the next decade."}]},
  {"type": "section", "heading": "Check the licence before work starts", "items": LIC},
  {"type": "faq", "heading": "Frequently Asked Questions", "items": [
    {"q": "Is my Henderson AC due for replacement?", "a": "The median home here dates from 2000 [F-HENDERSON-02] — 26 years old [F-HENDERSON-03] — so many systems are well past ENERGY STAR's 10-year consider-replacement mark [F-HVAC-09]. Yours may differ. Have a licensed contractor quote the repair and the replacement so you can compare."},
    {"q": "What efficiency must a new unit meet in Henderson?", "a": "Nevada is in the Department of Energy Southwest region. New residential central AC under 45,000 Btu must meet SEER2 14.3 [F-HVAC-05]; 45,000 Btu and above must meet SEER2 13.8 [F-HVAC-06]."},
    {"q": "Do you service Henderson?", "a": "We connect Henderson homeowners with licensed HVAC contractors covering the valley. We are not the contractor — we pass the job to one, and they quote it."}]}]},

"enterprise": {
 "name": "Enterprise", "kw": "ac repair enterprise",
 "desc": "AC repair in Enterprise, NV. The newest housing in the valley — so it is usually a failed part, not a dead machine. Do not get sold a replacement.",
 "blocks": [
  {"type": "section", "heading": "Enterprise has the newest homes in the valley", "items": [
    {"type": "p", "text": "The median Enterprise home was built in 2006 [F-ENTERPRISE-02] — 20 years ago [F-ENTERPRISE-03], the youngest housing stock in this part of the valley. That one fact should shape how you read any quote you are handed."},
    {"type": "p", "text": "ENERGY STAR suggests considering replacement once an air conditioner is more than 10 years old [F-HVAC-09]. Plenty of Enterprise systems are only now crossing that line, and many are on their first or second unit rather than their third. At that age, a failure is more often a component — a capacitor, a contactor, a fan motor — than a machine at the end of its life."},
    {"type": "p", "text": "So if the first thing you hear is that you need an entirely new system, ask exactly what failed and what the repair would cost. Get it in writing. On 2006-era housing [F-ENTERPRISE-02] that answer should be specific."}]},
  {"type": "section", "heading": "Newer does not mean untroubled", "items": [
    {"type": "p", "text": "Enterprise has 88,750 housing units [F-ENTERPRISE-06] and the highest median household income in this part of the valley at $93,980 [F-ENTERPRISE-07] — which, unfortunately, also makes it a good neighbourhood in which to be oversold."},
    {"type": "p", "text": "And the climate does not care how new the house is. The average July high is 105°F [F-HVAC-07], and the valley runs 78 days a year at or above 100°F [F-HVAC-08]. A 2006 system here has done far more work than a 2006 system somewhere mild. It can absolutely fail. It just usually fails in a way that can be repaired."}]},
  {"type": "section", "heading": "Check the licence before work starts", "items": LIC},
  {"type": "faq", "heading": "Frequently Asked Questions", "items": [
    {"q": "My Enterprise AC stopped. Do I need a new system?", "a": "Probably not, and it is fair to make them prove it. The median home here was built in 2006 [F-ENTERPRISE-02] — 20 years old [F-ENTERPRISE-03] — so many systems are only just past ENERGY STAR's 10-year consider-replacement mark [F-HVAC-09]. Ask what component failed and what the repair costs, in writing."},
    {"q": "Is a 2006-era system too old for Las Vegas?", "a": "Not automatically. It has worked harder than the same unit would elsewhere — 78 days a year at or above 100°F [F-HVAC-08] — but age alone is not the answer. The specific failure is."},
    {"q": "Do you do the repair yourselves?", "a": "No. This is a referral service. We connect you with a licensed HVAC contractor, and they do the work and quote it."}]}]},

"north-las-vegas": {
 "name": "North Las Vegas", "kw": "ac repair north las vegas",
 "desc": "AC repair in North Las Vegas, NV. Newer homes running first-generation systems. What that means for the quote you get.",
 "blocks": [
  {"type": "section", "heading": "A lot of North Las Vegas is still on its first system", "items": [
    {"type": "p", "text": "The median North Las Vegas home was built in 2002 [F-NORTH-LAS-V-02] — 24 years ago [F-NORTH-LAS-V-03]. That is young for this valley, and it has a practical consequence: a great many homes here are running an air conditioner that is either original to the house or its first replacement."},
    {"type": "p", "text": "ENERGY STAR suggests considering replacement past 10 years [F-HVAC-09], so a 2002-era system [F-NORTH-LAS-V-02] is well into that window — but it is not automatically finished. The right question is what failed, not how old the house is."},
    {"type": "p", "text": "North Las Vegas has 91,524 housing units [F-NORTH-LAS-V-06] and 63% owner-occupancy [F-NORTH-LAS-V-05], so for most people here this is their own decision and their own bill."}]},
  {"type": "section", "heading": "If a replacement is on the table", "items": [
    {"type": "p", "text": "Ask what SEER2 rating the unit meets. Nevada sits in the Department of Energy Southwest region: new residential central AC under 45,000 Btu must meet SEER2 14.3 [F-HVAC-05], and 45,000 Btu and above must meet SEER2 13.8 [F-HVAC-06]. A unit below that floor cannot legally be installed here, so a quote that undercuts every other one by a wide margin deserves a second question."},
    {"type": "p", "text": "Against a median home value of $372,300 [F-NORTH-LAS-V-04] and an average July high of 105°F [F-HVAC-07], the efficiency of what goes in now is most of what you will pay to run it later."}]},
  {"type": "section", "heading": "Check the licence before work starts", "items": LIC},
  {"type": "faq", "heading": "Frequently Asked Questions", "items": [
    {"q": "How old is a typical North Las Vegas AC?", "a": "The median home dates from 2002 [F-NORTH-LAS-V-02], making it 24 years old [F-NORTH-LAS-V-03]. Many systems are original or a first replacement — past ENERGY STAR's 10-year consider-replacement threshold [F-HVAC-09], but not necessarily at the end of their life."},
    {"q": "What SEER2 does a new unit need here?", "a": "Under 45,000 Btu: SEER2 14.3 [F-HVAC-05]. 45,000 Btu and above: SEER2 13.8 [F-HVAC-06]. Nevada is in the Department of Energy Southwest region, which sets a higher floor than most of the country."},
    {"q": "Are you the contractor?", "a": "No. This is a referral service. We connect you with a licensed HVAC contractor who performs the work."}]}]},

"spring-valley": {
 "name": "Spring Valley", "kw": "ac repair spring valley",
 "desc": "AC repair in Spring Valley, NV. Half the homes here are rented — so the first question is whose bill this is.",
 "blocks": [
  {"type": "section", "heading": "First: is this your repair to pay for?", "items": [
    {"type": "p", "text": "Spring Valley is split almost exactly down the middle. 50% of occupied homes here are owner-occupied [F-SPRING-VALL-05], which means half the people on this page are tenants, and a broken air conditioner is the owner's problem rather than theirs."},
    {"type": "p", "text": "If you rent, contact the landlord or property manager in writing before you call anyone out, and keep the message. With an average July high of 105°F [F-HVAC-07] and 78 days a year at or above 100°F [F-HVAC-08], a dead AC is not a repair that can wait for the next inspection."}]},
  {"type": "section", "heading": "If you own, here is where Spring Valley sits", "items": [
    {"type": "p", "text": "The median Spring Valley home was built in 1998 [F-SPRING-VALL-02] — 28 years ago [F-SPRING-VALL-03]. That is the middle of the valley's range, and it puts the typical system at the decision point rather than obviously past it: ENERGY STAR suggests considering replacement once an air conditioner is more than 10 years old [F-HVAC-09]."},
    {"type": "p", "text": "At that age the honest answer is usually that it depends on the repair. A cheap fix is worth doing. A large one, on a system that has been fighting this climate for a decade or more, may not be. Ask the contractor to quote both — and to tell you which refrigerant it uses. If it is R-22, that has not been produced or imported in the United States since 2020 [F-HVAC-04], and every future recharge gets more expensive."},
    {"type": "p", "text": "Spring Valley has 94,377 housing units [F-SPRING-VALL-06] and a median home value of $407,900 [F-SPRING-VALL-04]."}]},
  {"type": "section", "heading": "Check the licence before work starts", "items": LIC},
  {"type": "faq", "heading": "Frequently Asked Questions", "items": [
    {"q": "I rent in Spring Valley. Who pays for AC repair?", "a": "Generally the owner. Half the homes here are rented — owner-occupancy is 50% [F-SPRING-VALL-05] — so this comes up constantly. Contact the landlord in writing first, and keep a record."},
    {"q": "Repair or replace in Spring Valley?", "a": "The median home dates from 1998 [F-SPRING-VALL-02], which is 28 years [F-SPRING-VALL-03] — the decision point rather than a foregone conclusion. ENERGY STAR suggests considering replacement past 10 years [F-HVAC-09]. Get both quoted."},
    {"q": "Do you carry a Nevada contractor's licence?", "a": "No. This site is a referral service. The contractor we connect you with carries the licence — class C-21 for air conditioning work [F-HVAC-02] — and you should ask them for the number."}]}]},
}


def main():
    facts, spec = load_ledger()
    ok = 0
    for slug, p in PAGES.items():
        pg = {"slug": slug, "focusKeyword": p["kw"],
              "h1": f"AC Repair in {p['name']}, NV",
              "heroSub": (f"Describe the problem and we will connect you with a licensed HVAC "
                          f"contractor covering {p['name']}. Free quote, no obligation. This is a "
                          f"referral service — the contractor does the work."),
              "title": f"AC Repair {p['name']} NV | Free Quote, Licensed Contractor",
              "description": p["desc"], "blocks": p["blocks"]}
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
        print(f"  OK {slug:18s} {len(text.split()):>4} words — grounded")
        ok += 1
    print(f"\n  {ok}/{len(PAGES)} city pages written")


if __name__ == "__main__":
    main()
