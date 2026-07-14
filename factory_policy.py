#!/usr/bin/env python
"""Shared portfolio policy and per-site business-profile validation.

Capital authorization belongs in a deterministic repository policy, not in an LLM
prompt. Public claims remain evidence-gated per legal entity and jurisdiction.
"""
from __future__ import annotations

import copy
import datetime as _dt
import json
import os
import re


ROOT = os.path.dirname(os.path.abspath(__file__))
POLICY_PATH = os.path.join(ROOT, "factory-policy.json")

OPERATING_MODELS = {"licensed_operator", "referral_service", "hybrid"}
MONETIZATION_MODELS = {"owned_operator", "lead_sale", "hybrid"}
CREDENTIAL_STATUSES = {"declared", "verified"}
ECONOMICS_MODES = {"advisory", "required"}

DEFAULT_POLICY = {
    "capitalization": {
        "funded": False,
        "economicsMode": "required",
        "maxConcurrentBuilds": 1,
        "maxActiveSites": None,
        "maxConcurrentGeneration": None,
        "maxConcurrentResearch": None,
        "scoutSpendCapUsd": 0.50,
    },
    "defaults": {
        "operatingModel": "licensed_operator",
        "monetizationModel": "owned_operator",
        "siteCostMonthly": 60,
        "minMargin": 2.0,
    },
    "licenseCoverage": {
        "status": "not_declared",
        "states": [],
        "niches": [],
        "localities": [],
        "allowsGenericPublicClaim": False,
    },
}


def _merge(base, override):
    out = copy.deepcopy(base)
    for key, value in (override or {}).items():
        if isinstance(value, dict) and isinstance(out.get(key), dict):
            out[key] = _merge(out[key], value)
        else:
            out[key] = copy.deepcopy(value)
    return out


def load_repo_env(path=None):
    """Load an ignored repo .env without overriding the calling process."""
    path = path or os.path.join(ROOT, ".env")
    loaded = []
    try:
        with open(path, encoding="utf-8-sig") as fh:
            lines = fh
            for raw in lines:
                line = raw.strip()
                if not line or line.startswith("#"):
                    continue
                if line.startswith("export "):
                    line = line[7:].lstrip()
                key, sep, value = line.partition("=")
                key = key.strip()
                if not sep or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", key):
                    continue
                value = value.strip()
                if len(value) >= 2 and value[0] == value[-1] and value[0] in {chr(34), chr(39)}:
                    value = value[1:-1]
                if key not in os.environ:
                    os.environ[key] = value
                    loaded.append(key)
    except FileNotFoundError:
        return []
    except OSError as exc:
        raise ValueError(f"cannot read repository environment file {path}: {exc}") from exc
    return loaded


def load_policy(path=POLICY_PATH):
    try:
        with open(path, encoding="utf-8") as fh:
            raw = json.load(fh)
    except OSError as exc:
        raise ValueError(f"cannot read factory policy {path}: {exc}") from exc
    except ValueError as exc:
        raise ValueError(f"invalid JSON in factory policy {path}: {exc}") from exc
    if not isinstance(raw, dict):
        raise ValueError(f"factory policy {path} must contain a JSON object")
    policy = _merge(DEFAULT_POLICY, raw)
    errors = validate_policy(policy)
    if errors:
        raise ValueError("invalid factory policy: " + "; ".join(errors))
    return policy


def validate_policy(policy):
    errors = []
    cap = policy.get("capitalization", {})
    defaults = policy.get("defaults", {})
    if not isinstance(cap.get("funded"), bool):
        errors.append("capitalization.funded must be boolean")
    if cap.get("economicsMode") not in ECONOMICS_MODES:
        errors.append("capitalization.economicsMode must be advisory|required")
    if defaults.get("operatingModel") not in OPERATING_MODELS:
        errors.append("defaults.operatingModel is invalid")
    if defaults.get("monetizationModel") not in MONETIZATION_MODELS:
        errors.append("defaults.monetizationModel is invalid")
    for key in ("maxConcurrentBuilds", "maxActiveSites", "maxConcurrentGeneration", "maxConcurrentResearch"):
        value = cap.get(key)
        if value is not None and (not isinstance(value, int) or value < 1):
            errors.append(f"capitalization.{key} must be null or a positive integer")
    try:
        if float(cap.get("scoutSpendCapUsd", 0)) < 0:
            errors.append("capitalization.scoutSpendCapUsd must be >= 0")
    except (TypeError, ValueError):
        errors.append("capitalization.scoutSpendCapUsd must be numeric")
    for key in ("siteCostMonthly", "minMargin"):
        try:
            if float(defaults.get(key)) <= 0:
                errors.append(f"defaults.{key} must be > 0")
        except (TypeError, ValueError):
            errors.append(f"defaults.{key} must be numeric")
    coverage = policy.get("licenseCoverage", {})
    if coverage.get("status") not in {"not_declared", "declared_by_owner", "verified"}:
        errors.append("licenseCoverage.status is invalid")
    for key in ("states", "niches", "localities"):
        if not isinstance(coverage.get(key), list):
            errors.append(f"licenseCoverage.{key} must be an array")
    if not isinstance(coverage.get("allowsGenericPublicClaim"), bool):
        errors.append("licenseCoverage.allowsGenericPublicClaim must be boolean")
    if coverage.get("status") != "not_declared":
        for key in ("states", "niches", "localities"):
            if isinstance(coverage.get(key), list) and not coverage.get(key):
                errors.append(f"licenseCoverage.{key} cannot be empty when coverage is declared")
    return errors


def operating_model(spec, policy=None):
    business = spec.get("business", {})
    value = business.get("operatingModel") or spec.get("operatingModel")
    # Backward-compatible migration for the existing referral sites.
    if not value and business.get("isReferralService") is True:
        value = "referral_service"
    value = value or (policy or load_policy())["defaults"]["operatingModel"]
    if value not in OPERATING_MODELS:
        raise ValueError("business.operatingModel must be licensed_operator|referral_service|hybrid")
    return value


def monetization_model(spec, policy=None):
    value = (spec.get("monetization") or {}).get("model")
    if not value and spec.get("business", {}).get("isReferralService") is True:
        value = "lead_sale"
    value = value or (policy or load_policy())["defaults"]["monetizationModel"]
    if value not in MONETIZATION_MODELS:
        raise ValueError("monetization.model must be owned_operator|lead_sale|hybrid")
    return value


def infer_scout_monetization(inp, policy=None):
    """Old Scout fixtures with buyers are lead-sale jobs; new work uses policy defaults."""
    explicit = (inp.get("monetization") or {}).get("model")
    if explicit:
        if explicit not in MONETIZATION_MODELS:
            raise ValueError("monetization.model must be owned_operator|lead_sale|hybrid")
        return explicit
    if inp.get("buyers"):
        return "lead_sale"
    return (policy or load_policy())["defaults"]["monetizationModel"]


def license_declared_for_site(spec, policy=None):
    """Whether the owner declaration covers this entire site's trade and geography."""
    policy = policy or load_policy()
    if operating_model(spec, policy) == "referral_service":
        return False
    coverage = policy.get("licenseCoverage") or {}
    if coverage.get("status") not in {"declared_by_owner", "verified"}:
        return False
    if not coverage.get("allowsGenericPublicClaim"):
        return False

    def covered(values, allowed):
        allowed = allowed or []
        allowed_norm = {_norm(x) for x in allowed}
        if "*" in allowed or "all" in allowed_norm:
            return True
        return bool(values) and values.issubset(allowed_norm)

    business = spec.get("business", {})
    states = {_norm((business.get("address") or {}).get("state"))}
    states.update(_norm(c.get("state")) for c in spec.get("cities", []) if isinstance(c, dict))
    states.discard("")
    niche = spec.get("niche", {})
    niches = {_norm(niche.get(k)) for k in ("noun", "plural", "category")}
    niches.discard("")
    localities = {_norm((business.get("address") or {}).get("city"))}
    localities.update(_norm(x) for x in spec.get("serviceArea", []))
    localities.update(_norm(c.get("name")) for c in spec.get("cities", []) if isinstance(c, dict))
    localities.discard("")
    if not states or not niches or not localities:
        return False
    return (covered(states, coverage.get("states"))
            and covered(niches, coverage.get("niches"))
            and covered(localities, coverage.get("localities")))


def credentials(spec):
    value = spec.get("business", {}).get("credentials", spec.get("credentials", []))
    return value if isinstance(value, list) else []


def _norm(value):
    return re.sub(r"[^a-z0-9]+", "", str(value or "").lower())


def _evidence(credential):
    return credential.get("evidenceUrl") or credential.get("source") or credential.get("evidencePath")


def _not_expired(credential, today=None):
    value = credential.get("expiresAt")
    if not value:
        return True
    try:
        expires = _dt.date.fromisoformat(str(value)[:10])
    except ValueError:
        return False
    return expires >= (today or _dt.date.today())


def credential_matches_site(credential, spec, today=None):
    """True only for verified evidence matching this entity and service jurisdiction."""
    if credential.get("status") != "verified" or not _evidence(credential):
        return False
    if not _not_expired(credential, today=today):
        return False

    business = spec.get("business", {})
    valid_holders = {_norm(business.get("legalName")), _norm(business.get("name"))}
    valid_holders.discard("")
    if _norm(credential.get("holderLegalName")) not in valid_holders:
        return False

    jurisdiction = credential.get("jurisdiction") or {}
    site_states = {_norm((business.get("address") or {}).get("state"))}
    site_states.update(_norm(city.get("state")) for city in spec.get("cities", [])
                       if isinstance(city, dict))
    site_states.discard("")
    cred_state = _norm(jurisdiction.get("state"))
    if cred_state not in {"us", "nationwide", "federal"} and (
            not cred_state or not site_states or site_states != {cred_state}):
        return False

    localities = {_norm(x) for x in jurisdiction.get("localities", []) if _norm(x)}
    if localities:
        served = {_norm((business.get("address") or {}).get("city"))}
        served.update(_norm(x) for x in spec.get("serviceArea", []))
        served.update(_norm(x.get("name")) for x in spec.get("cities", []) if isinstance(x, dict))
        served.discard("")
        if not served.issubset(localities):
            return False
    return True


def verified_credentials(spec, kind=None, today=None):
    out = [c for c in credentials(spec) if credential_matches_site(c, spec, today=today)]
    if kind:
        out = [c for c in out if _norm(c.get("type")) == _norm(kind)]
    return out


def validate_spec(spec):
    errors = []
    try:
        operating_model(spec)
    except ValueError as exc:
        errors.append(str(exc))
    try:
        monetization_model(spec)
    except ValueError as exc:
        errors.append(str(exc))

    raw = spec.get("business", {}).get("credentials", spec.get("credentials", []))
    if raw is not None and not isinstance(raw, list):
        return errors + ["business.credentials must be an array"]
    for i, credential in enumerate(raw or []):
        path = f"business.credentials[{i}]"
        if not isinstance(credential, dict):
            errors.append(f"{path} must be an object")
            continue
        for key in ("type", "holderLegalName", "number", "status"):
            if not credential.get(key):
                errors.append(f"{path}.{key} is required")
        if credential.get("status") not in CREDENTIAL_STATUSES:
            errors.append(f"{path}.status must be declared|verified")
        jurisdiction = credential.get("jurisdiction")
        if not isinstance(jurisdiction, dict) or not jurisdiction.get("state"):
            errors.append(f"{path}.jurisdiction.state is required")
        elif jurisdiction.get("localities") is not None and not isinstance(jurisdiction.get("localities"), list):
            errors.append(f"{path}.jurisdiction.localities must be an array")
        if credential.get("status") == "verified" and not _evidence(credential):
            errors.append(f"{path} verified credentials require evidenceUrl|source|evidencePath")
        if credential.get("expiresAt") and not _not_expired(credential, today=_dt.date.min):
            errors.append(f"{path}.expiresAt must be an ISO date")
    return errors


def normalize_spec(spec, policy=None):
    """Canonicalize a site spec while preserving all site-specific data."""
    policy = policy or load_policy()
    out = copy.deepcopy(spec)
    out.setdefault("business", {})
    out["business"]["operatingModel"] = operating_model(out, policy)
    out.setdefault("monetization", {})
    out["monetization"]["model"] = monetization_model(out, policy)
    out["business"].setdefault("credentials", credentials(out))
    out["_factoryPolicy"] = {
        "path": "factory-policy.json",
        "capitalization": copy.deepcopy(policy["capitalization"]),
        "licenseCoverage": copy.deepcopy(policy.get("licenseCoverage", {})),
    }
    errors = validate_spec(out)
    if errors:
        raise ValueError("invalid business profile: " + "; ".join(errors))
    return out


def scout_economics(inp, policy=None):
    policy = policy or load_policy()
    defaults = policy["defaults"]
    economics = dict(inp.get("economics") or {})
    return {
        **economics,
        "siteCostMonthly": float(economics.get("siteCostMonthly", defaults["siteCostMonthly"])),
        "minMargin": float(economics.get("minMargin", defaults["minMargin"])),
        "mode": economics.get("mode", policy["capitalization"]["economicsMode"]),
    }

