# SiteForge — Service Direct Compliance & Rules

**Date:** 2026-07-11
**Why this exists:** Our lead-gen sites feed calls into **Service Direct's Pay-Per-Call affiliate network**. That makes us a **Service Direct affiliate/publisher**, and their affiliate rules + Terms of Service are binding on how we generate calls. Breaking them = non-billable calls (we don't get paid) or account termination. These rules must gate content generation.
**Sources:** servicedirect.com/terms, servicedirect.com/pay-per-lead-affiliate-program, blog.servicedirect.com/affiliate-marketing-faqs, support.servicedirect.com (public pages, read 2026-07-11).

> ⚠️ **GAP TO CLOSE:** The full, current **Affiliate Quality Control Guidelines** live behind the affiliate portal login (mysd.servicedirect.com). Colin has the account — he should export the exact current guidelines doc so we build against the real, complete list, not just the public pages. Treat everything below as the verified-public subset, not the whole rulebook.

---

## 1. The model (who we are)

- **We = affiliate/publisher.** We build SEO/lead-gen sites that produce **phone calls**.
- **Service Direct** routes each call to a local-business "call buyer" and pays us **per qualified call** (public figure: **~$40 per home-services call**, rate varies by demand + geography).
- The **phone number on our sites is a Service Direct tracking number** for that campaign — that's how calls get attributed and paid. Our `callTracking` parameter = the SD-provided number, not a random one.
- Payment: ACH/wire, real-time reporting, dedicated account manager.

## 2. PROHIBITED — hard "do not" list

- **Free marketplace directories as a traffic source are BANNED — explicitly Craigslist, Facebook Marketplace, "and others."** (This double-confirms our no-FB-Marketplace rule: banned as a *channel*, and separately illegal to scrape for *images*.)
- **No misrepresentation / impersonation.** ToS: cannot "impersonate any person or entity" or "falsely state or otherwise misrepresent your affiliation." → no fake identities, fake claims, or implying we ARE the contractor if we aren't.
- **No spam / junk / unsolicited material.** No "junk mail, spam, chain letters, pyramid schemes."
- **No scraping Service Direct's own site**, reverse-engineering, reselling, framing/mirroring, or copying their platform.
- **No use of Service Direct trademarks/logos** without permission. Our sites must NOT display SD branding.
- **Inaccurate info is a breach.** ToS: "required...to provide accurate information." Accuracy is contractual, not just our own ethic.
- **Non-billable calls** (we don't get paid for): robocalls, spam, wrong numbers, solicitors, out-of-service-area, no-genuine-need calls.

## 3. REQUIRED — call quality standards (the money rules)

Service Direct **listens to and scores calls across dozens of criteria.** To stay billable, our sites must drive:
- **Caller Need** — genuine potential customers with a real service need, in-area. Not curiosity clicks, not tricked calls.
- **Booked Appointment Rate** — calls must convert to booked appointments above their thresholds.
- **Right service, right area** — the caller wants the service the buyer sells, in the buyer's geography.

**Public conversion benchmarks (use these as our rubric targets):**
- A well-converting landing page turns **10–15% of unique visitors into phone calls.**
- ~**60% of those calls are "monetizable"** (billable).

→ Our CONVERSION_MODEL scorecard should target ≥10% visitor→call and design every page to produce *high-intent, in-area, real-need* callers. Thin/tricky/doorway pages fail BOTH Google's spam policies AND SD's call scoring — the honest, high-clarity conversion spine IS the compliance strategy.

## 4. ALLOWED channels (our model is welcome)

Explicitly recommended high-intent channels include **content marketing (SEO sites — that's us)**, hyper-targeted paid search, display, social, email, video, influencer. Organic local-SEO content sites are a first-class, encouraged channel. ✓

## 5. Legal compliance we own

- **TCPA (Telephone Consumer Protection Act):** consent required to contact people. Any **form that captures a phone number and leads to a callback needs a consent disclosure** (checkbox + language). Bake a TCPA consent line into the form component.
- **FTC Rule on Consumer Reviews & Testimonials (16 CFR Part 465, effective Oct 21, 2024)** — researched 2026-07-11:
  - Bans creating/buying/selling/**disseminating** fake or false reviews & testimonials, incl. AI-generated. Civil penalty **up to $53,088 per violation** (rises annually); each fake = a separate violation.
  - **Posting testimonials on our own site = "disseminating"** (no hosting safe-harbor), and **liability extends to the party that builds/supplies them — us.** A fabricated "customer reviews" block exposes SiteForge itself, not just the buyer.
  - Also bans **incentivizing a sentiment** (discount-for-5-stars) and requires **disclosing insider reviews** (staff/owner/relatives).
  - **Affiliate nuance:** on a lead-gen site there's no single "our" whose reviews/photos we can honestly show → trust layer must be honest-by-construction (verifiable credentials, real offers), never fabricated social proof. See CONVERSION_MODEL §10 B′.
- **Jurisdiction:** Texas law, binding arbitration.

## 6. How this gates content generation (build rules)

Turn the above into enforceable build-gates in the SiteForge scorer:

1. **No FB Marketplace / Craigslist** anywhere — not as image source, not as linked channel. (Already a hard rule; now contractually reinforced.)
2. **No invented data** — accuracy is contractual here. Fake reviews/claims/credentials = ToS breach + FTC risk. Missing fact → RFI, never fabricate. (Ties to no-invented-data hard rule.)
3. **No Service Direct branding/trademarks** on generated sites.
4. **Phone = SD tracking number** per campaign (a required spec field; flag if missing — a site with the wrong number earns nothing).
5. **Honest, high-intent, in-area copy** — the page must attract real customers who need *this service* in *this area*. No bait, no fake urgency, no out-of-area targeting.
6. **TCPA consent** on every lead form.
7. **Truthful claims only** — every USP/guarantee must be true for the buyer who takes the calls, or omit it.

## 7. Open items

- [ ] Colin exports the **full current Affiliate Quality Control Guidelines** from the portal → reconcile against this doc.
- [ ] Confirm the **SD tracking number** provisioning flow (one per niche/city campaign? how issued?).
- [ ] Confirm whether SD requires any **specific disclosure/footer** on affiliate sites.
- [ ] Confirm **allowed vs. restricted niches** (some verticals may be off-limits or regulated).
