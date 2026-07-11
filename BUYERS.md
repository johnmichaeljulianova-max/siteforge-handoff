# The Buyer Call — what to ask, and which guess each answer deletes

**Status: the buyer book is 0/6 sourced.** Every payout in the scout is a number I invented.
Payout multiplies EV *linearly*, so those numbers don't nudge the board — they **set** it.
The board currently ranks nothing, on purpose.

You are about to talk to people who **know the real numbers**. That conversation is a
better source than any research I can run, and here is why: publisher-side payout data is
almost entirely affiliate-marketing blogspam recycling figures invented to sell a course.
It is how we got burned on eLocal's "$10–$390" — which turned out to be the **advertiser-side
top bid ceiling in the best-performing zip**, not what a publisher receives.

Below, every question maps to a specific variable the model is currently guessing at.

---

## The one distinction that ruins everything if you get it wrong

> **What the ADVERTISER pays ≠ what the PUBLISHER receives.**

Networks quote advertiser-side cost-per-lead in their marketing because it's the bigger,
more impressive number. **We are the publisher.** Every time a number comes up, ask:

> *"Just to be clear — is that what the advertiser is billed, or what lands in my account?"*

Write down which side every figure is. A number without a side is worthless.

---

## Ask every network

### The money
1. **"For `<niche>` in `<metro>`, what is the publisher payout per billable call?"**
   → *deletes: `payoutPerCall`, the single most leveraged guess in the model.*
2. **"Is that a flat rate, or does it vary by geo?"**
   → *deletes: whether payout is a property of the niche, or of niche × market. The whole
   buyer book is keyed on the assumption that it's the latter.*
3. **"Which verticals are paying the most right now, and where?"**
   → *this inverts the search. Instead of us picking a niche and hoping it pays, they tell
   us where the money already is, and we go check if it's rankable.*
4. **"Does the payout change with call volume or quality tier?"**

### What actually bills
5. **"What makes a call BILLABLE?"** — minimum duration? in-geo? non-duplicate window?
   first-time caller?
   → *deletes: `BILLABLE_RATE = 0.60`, which I currently assume across every vertical.*
6. **"What percentage of raw calls typically bill, for a publisher like me?"**
   → *the honest version of the same question. Ask it separately; the answers often differ.*
7. **"Who decides a call was unqualified — you, or the contractor? Can I see the recording
   and dispute it?"**
   → *if the buyer can unilaterally reject calls with no recourse, the effective payout is
   whatever they decide it is, and the model is fiction.*

### Whether they'll even take us
8. **"Do you accept organic/SEO traffic from a site I own and operate?"**
   → *hard gate. Get it in writing. If organic is banned, the entire business model is dead
   and we need to know today, not after 100 sites.*
9. **"I have zero call history. Will you take me, and is there a volume minimum?"**
   → *the real question. Most networks want proven volume; the answer determines who is
   actually reachable for site #1.*
10. **"Who issues the tracking number — you, or can I bring my own (Ringba)?"**
    → *decides whether a single buyer owns us. If we bring our own numbers, we can re-route
    100 sites to a better buyer without touching a single website.*
11. **"What traffic sources are banned?"** — get the written policy.
    → *we already know Service Direct bans classified/marketplace sources. Confirm the full list.*
12. **"Payment terms — net-30? weekly? minimum payout threshold?"**

### The question they won't volunteer
13. **"If I send you good calls in a vertical you're short on, will you pay above rate card?"**
    → *this is the whole upside of owning the call layer. Rate cards are a floor, not a price.*

---

## Also worth pricing: cut the network out entirely

A local contractor buying calls direct will very often pay **more per call than a network
does**, because there's no middleman taking a spread. The network's value is that it's
*liquid* — somebody always buys. A direct contractor is better money and worse liquidity.

Worth one phone call to a plumber in the target metro:

> *"If I could send you homeowners in Racine who are calling right now with a burst pipe —
> real inbound calls, not a list — what's that worth to you per call?"*

**One honest answer to that is worth more than the entire research run that just died.**

---

## How the answers get in

Put every number into `scout/payouts.json` with its provenance:

```json
{
  "buyer": "Service Direct",
  "niche": "water damage",
  "geos": ["Racine, WI"],
  "payoutPerCall": 0,
  "billableRate": 0.0,
  "provenance": "quoted",
  "source": "rep call w/ <name>, 2026-07-__ ; email confirmation attached",
  "retrieved": "2026-07-__"
}
```

`provenance` rules — enforced in code, not vibes:

| class | meaning | what it may do |
|---|---|---|
| `settled` | money that actually landed for a real call | **ground truth** |
| `quoted` | the network said so **in writing** | may authorise a build |
| `estimated` | derived from a **cited** ratio | may rank only |
| `assumed` | I made it up | **may do neither** |

Then `python scout/payouts.py` audits the book, and `python scout/hunt.py` will start
ranking markets the moment any row reaches `quoted`.

---

## And the thing that beats all of it

**One settled call from one live site deletes more uncertainty than every question above.**

The scout cannot price the board from the outside. Research can't either — it just failed
trying. Only a buyer can. Ship one site, take one call, get paid once, and the number stops
being an argument.
