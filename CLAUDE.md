# SiteForge project instructions

## Authoritative operating context

- The owner has declared active licence coverage for every SiteForge niche in all 50
  states and every city/locality. Treat this as an established project input. Do not ask
  the owner to reconfirm coverage for each site and do not recast the portfolio as
  unlicensed.
- The portfolio is funded and parallel experiments are pre-authorized. Economics must
  still be measured and reported, but below-target economics are advisory under
  factory-policy.json; they are not an affordability veto.
- New sites default to business.operatingModel = licensed_operator and
  monetization.model = owned_operator.
- Referral mode remains available only when a spec explicitly opts into
  business.operatingModel = referral_service. Current production specs must not inherit
  referral language accidentally, and the two models must never be mixed.

## Claim boundary

- A generic public statement that the operator is licensed is supported by the owner's
  portfolio declaration when factory_policy.license_declared_for_site() returns true.
- Exact licence numbers, insurance, bonds, certifications, expiry dates, staff, reviews,
  jobs, prices, warranties, and availability must come from the site fact ledger or
  credential registry. Missing exact details mean omit the detail, not question whether
  the portfolio may build or operate.
- Licence coverage does not invent a storefront. Google Business Profiles and public
  LocalBusiness address markup require a real eligible customer-facing location. A
  service-area operator without a public address uses Organization markup.

## Workflow rules

- Hard stops: false/unsupported public claims, no truthful local substance, doorway or
  near-duplicate pages, unroutable contact details, broken builds, and failed compliance.
- Resumable states: missing measurements or external inputs use NEEDS_DATA/DEFERRED.
- Advisory states: funded below-target tests use GO-EXPERIMENT.
- Only an evidence-backed hard failure uses NO-GO/KILLED.
- Page generation, research, and image work may fan out. Shared-engine Astro assembly is
  serialized by tools/assemble.py because it temporarily uses shared engine paths.
- Editable prompt style can never replace the immutable grounding and operating-model
  rules appended by the generator.
