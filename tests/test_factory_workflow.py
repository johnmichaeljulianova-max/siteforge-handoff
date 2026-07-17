import copy
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "engine", "tools"))
sys.path.insert(0, os.path.join(ROOT, "scout"))
sys.path.insert(0, os.path.join(ROOT, "tools"))

import factory_policy
import generate
import ledger
import hunt
import stylekit
import shorts
from gates import gate_buyer
from deploy import deploy as deploy_tool

spec_obj = importlib.util.spec_from_file_location("scout_site_under_test", os.path.join(ROOT, "scout", "site.py"))
scout_site = importlib.util.module_from_spec(spec_obj)
spec_obj.loader.exec_module(scout_site)


def operator_spec():
    return {
        "business": {
            "name": "National Service Co",
            "legalName": "National Service Co",
            "operatingModel": "licensed_operator",
            "phone": {"display": "(262) 555-0100", "tel": "+12625550100", "href": "tel:+12625550100"},
            "address": {"city": "Racine", "state": "WI"},
            "credentials": [],
        },
        "monetization": {"model": "owned_operator"},
        "niche": {"noun": "plumber", "plural": "plumbing", "category": "Plumbing",
                  "areaServed": "Racine County", "region": "Racine County"},
        "services": [{"name": "Drain Cleaning", "slug": "drain-cleaning"}],
        "cities": [{"name": "Mount Pleasant", "slug": "mount-pleasant", "state": "WI"}],
        "serviceArea": ["Racine", "Mount Pleasant"],
    }


def page(text):
    return {
        "h1": text,
        "heroSub": "Help for homeowners",
        "title": "Plumbing in Racine",
        "description": "Plumbing in Racine with clear service information for local homeowners who need help today.",
        "blocks": [],
    }


class FactoryPolicyTests(unittest.TestCase):
    def test_owner_declaration_covers_operator_site(self):
        self.assertTrue(factory_policy.license_declared_for_site(operator_spec()))

    def test_referral_does_not_inherit_operator_license_declaration(self):
        spec = operator_spec()
        spec["business"]["operatingModel"] = "referral_service"
        spec["business"]["isReferralService"] = True
        self.assertFalse(factory_policy.license_declared_for_site(spec))

    def test_wildcard_coverage_still_requires_complete_site_dimensions(self):
        spec = operator_spec()
        spec["business"]["address"]["state"] = ""
        for city in spec["cities"]:
            city["state"] = ""
        self.assertFalse(factory_policy.license_declared_for_site(spec))
        spec = operator_spec()
        spec["niche"] = {}
        self.assertFalse(factory_policy.license_declared_for_site(spec))
        spec = operator_spec()
        spec["business"]["address"]["city"] = ""
        spec["cities"] = []
        spec["serviceArea"] = []
        self.assertFalse(factory_policy.license_declared_for_site(spec))

    def test_malformed_policy_returns_validation_errors(self):
        policy = factory_policy.load_policy()
        policy["licenseCoverage"]["states"] = "all"
        policy["capitalization"]["scoutSpendCapUsd"] = "many"
        errors = factory_policy.validate_policy(policy)
        self.assertTrue(any("states" in error for error in errors))
        self.assertTrue(any("scoutSpendCapUsd" in error for error in errors))

    def test_repo_env_loads_missing_values_without_overriding_process(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch.dict(
                os.environ, {"SITEFORGE_TEST_KEEP": "process"}, clear=False):
            os.environ.pop("SITEFORGE_TEST_FROM_FILE", None)
            path = os.path.join(tmp, ".env")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write("SITEFORGE_TEST_FROM_FILE='file value'\n")
                fh.write("SITEFORGE_TEST_KEEP=file value\n")
            loaded = factory_policy.load_repo_env(path)
            self.assertEqual(os.environ["SITEFORGE_TEST_FROM_FILE"], "file value")
            self.assertEqual(os.environ["SITEFORGE_TEST_KEEP"], "process")
            self.assertEqual(loaded, ["SITEFORGE_TEST_FROM_FILE"])

    def test_invalid_policy_file_fails_loudly(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "factory-policy.json")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write("{not-json")
            with self.assertRaisesRegex(ValueError, "invalid JSON"):
                factory_policy.load_policy(path)

    def test_credential_state_must_cover_every_site_state(self):
        spec = operator_spec()
        spec["cities"].append({"name": "Chicago", "slug": "chicago", "state": "IL"})
        credential = {
            "type": "license", "holderLegalName": "National Service Co",
            "number": "WI-123", "status": "verified",
            "evidenceUrl": "https://example.gov/license/WI-123",
            "expiresAt": "2099-12-31", "jurisdiction": {"state": "WI"},
        }
        self.assertFalse(factory_policy.credential_matches_site(credential, spec))
        credential["jurisdiction"]["state"] = "nationwide"
        self.assertTrue(factory_policy.credential_matches_site(credential, spec))

    def test_verified_credential_must_cover_entire_site(self):
        spec = operator_spec()
        credential = {
            "type": "license", "holderLegalName": "National Service Co",
            "number": "WI-123", "status": "verified",
            "evidenceUrl": "https://example.gov/license/WI-123",
            "expiresAt": "2099-12-31",
            "jurisdiction": {"state": "WI", "localities": ["Racine"]},
        }
        self.assertFalse(factory_policy.credential_matches_site(credential, spec))
        credential["jurisdiction"]["localities"].append("Mount Pleasant")
        self.assertTrue(factory_policy.credential_matches_site(credential, spec))

    def test_wrong_holder_and_expired_credentials_fail(self):
        spec = operator_spec()
        credential = {
            "type": "license", "holderLegalName": "Someone Else",
            "number": "WI-123", "status": "verified",
            "evidenceUrl": "https://example.gov/license/WI-123",
            "expiresAt": "2099-12-31", "jurisdiction": {"state": "WI"},
        }
        self.assertFalse(factory_policy.credential_matches_site(credential, spec))
        credential["holderLegalName"] = "National Service Co"
        credential["expiresAt"] = "2000-01-01"
        self.assertFalse(factory_policy.credential_matches_site(credential, spec))


class GeneratorTests(unittest.TestCase):
    def _accept(self, spec, claim):
        with tempfile.TemporaryDirectory() as tmp:
            source = os.path.join(tmp, "page.json")
            with open(source, "w", encoding="utf-8") as fh:
                json.dump(page(claim), fh)
            with mock.patch.object(generate, "load_ledger", return_value=([], spec)), \
                 mock.patch.object(ledger, "check_prose", return_value=([], [])), \
                 mock.patch.object(generate, "ROOT", tmp):
                return generate.accept("index", source)

    def test_operator_can_describe_fact_listed_work(self):
        ok, message = self._accept(operator_spec(), "We install and repair plumbing systems.")
        self.assertTrue(ok, message)

    def test_referral_cannot_claim_to_do_work(self):
        spec = operator_spec()
        spec["business"]["operatingModel"] = "referral_service"
        spec["business"]["isReferralService"] = True
        spec["monetization"]["model"] = "lead_sale"
        ok, _ = self._accept(spec, "We install and repair plumbing systems.")
        self.assertFalse(ok)

    def test_declared_license_allows_generic_license_but_not_insurance(self):
        ok, message = self._accept(operator_spec(), "We're licensed for plumbing service.")
        self.assertTrue(ok, message)
        ok, _ = self._accept(operator_spec(), "We're insured for plumbing service.")
        self.assertFalse(ok)

    def test_editable_style_cannot_remove_invariants(self):
        spec = operator_spec()
        with mock.patch.object(generate, "load_ledger", return_value=([], spec)), \
             mock.patch.object(generate, "_prompt", return_value="CUSTOM STYLE"):
            brief, _ = generate.brief("index")
        self.assertIn("CUSTOM STYLE", brief)
        self.assertIn("IMMUTABLE FACT + CLAIM RULES", brief)
        self.assertIn("OPERATING MODEL: LICENSED OPERATOR", brief)


class HuntTests(unittest.TestCase):
    def candidate(self):
        return {
            "niche": "plumbing", "city": "Racine, WI", "volume": 100,
            "monetization": {"model": "owned_operator"},
            "economics": {"valuePerLead": 200},
            "serp": {"features": {}, "results": []}, "factProbe": {},
        }

    def test_owned_candidate_ranks_without_buyer(self):
        assessed = {"pass": True, "grade": "EASY",
                    "counts": {"beatable": 3, "contested": 0, "blocked": 0},
                    "bestPosition": 1, "rows": [], "authorityCoverage": 1.0, "why": "ok"}
        score = {"roi": 2.0, "pRank": 0.8, "monthsToRank": 4, "evMonthly": 300}
        with mock.patch.object(hunt, "gate_truthful", return_value={"pass": True, "truthScore": 8, "why": "ok"}),              mock.patch.object(hunt, "assess", return_value=assessed),              mock.patch.object(hunt, "score", return_value=score):
            ranked, killed, pending = hunt.hunt([self.candidate()])
        self.assertEqual(1, len(ranked))
        self.assertFalse(killed)
        self.assertFalse(pending)
        self.assertEqual("owned_operator", ranked[0]["monetizationModel"])

    def test_owned_candidate_missing_value_is_pending(self):
        candidate = self.candidate()
        candidate["economics"] = {}
        assessed = {"pass": True, "grade": "EASY",
                    "counts": {"beatable": 3, "contested": 0, "blocked": 0},
                    "bestPosition": 1, "rows": [], "authorityCoverage": 1.0, "why": "ok"}
        with mock.patch.object(hunt, "gate_truthful", return_value={"pass": True, "truthScore": 8, "why": "ok"}),              mock.patch.object(hunt, "assess", return_value=assessed):
            ranked, killed, pending = hunt.hunt([candidate])
        self.assertFalse(ranked)
        self.assertFalse(killed)
        self.assertEqual(1, len(pending))


class DeployTests(unittest.TestCase):
    def test_owned_dry_run_never_copies_functions_or_indexes_tracking(self):
        spec = {"business": {
                    "domain": "example.com", "operatingModel": "licensed_operator",
                    "phone": {"tel": "+12625550100", "href": "tel:+12625550100"}},
                "monetization": {"model": "owned_operator"}}
        with mock.patch.object(deploy_tool, "preflight", return_value=([], [])),              mock.patch.object(deploy_tool, "build", return_value=ROOT),              mock.patch.object(deploy_tool, "spec_of", return_value=spec),              mock.patch.object(deploy_tool.shutil, "copytree") as copytree,              mock.patch("builtins.print"):
            deploy_tool.ship("operator-test", dry=True)
        copytree.assert_not_called()


class ScoutTests(unittest.TestCase):
    def base_input(self):
        return {
            "niche": "plumbing", "metro": "Racine, WI",
            "monetization": {"model": "owned_operator"},
            "economics": {"valuePerLead": 1},
            "targets": [{
                "city": "Racine, WI", "volume": 10,
                "serp": {"keyword": "plumber racine", "features": {}},
                "factProbe": {},
            }],
        }

    def run_with_hard_gates(self, inp, truthful=True):
        winner = {"pass": True, "bestPosition": 1, "beatableSlots": 3}
        truth = {"pass": truthful, "truthScore": 8,
                 "why": "enough local truth" if truthful else "no local truth"}
        with mock.patch.object(scout_site, "gate_winnable", return_value=winner), \
             mock.patch.object(scout_site, "gate_truthful", return_value=truth):
            return scout_site.run_site(inp)

    def test_advisory_economics_authorizes_experiment(self):
        value = self.run_with_hard_gates(self.base_input())
        self.assertEqual("GO-EXPERIMENT", value["verdict"])
        self.assertEqual("BELOW_TARGET", value["economicsStatus"])
        self.assertTrue(value["buildAuthorized"])

    def test_missing_owned_value_is_resumable(self):
        inp = self.base_input()
        inp["economics"] = {}
        value = self.run_with_hard_gates(inp)
        self.assertEqual("NEEDS_DATA", value["verdict"])
        self.assertFalse(value["buildAuthorized"])

    def test_required_economics_can_reject(self):
        inp = self.base_input()
        inp["economics"]["mode"] = "required"
        value = self.run_with_hard_gates(inp)
        self.assertEqual("NO-GO", value["verdict"])

    def test_truth_failure_remains_hard_stop(self):
        value = self.run_with_hard_gates(self.base_input(), truthful=False)
        self.assertEqual("NO-GO", value["verdict"])

    def test_unsourced_lead_sale_payout_is_needs_data(self):
        inp = self.base_input()
        inp["monetization"]["model"] = "lead_sale"
        with mock.patch.object(scout_site, "gate_buyer", return_value={
                "pass": True, "priced": False, "payout": 0, "why": "unsourced"}):
            value = self.run_with_hard_gates(inp)
        self.assertEqual("NEEDS_DATA", value["verdict"])

    def test_owned_operator_never_requires_buyer(self):
        gate = gate_buyer("plumbing", "Racine, WI", monetization_model="owned_operator")
        self.assertTrue(gate["pass"])
        self.assertTrue(gate["notApplicable"])


class StyleKitTests(unittest.TestCase):
    """The trade registry is shared with the TypeScript renderer (engine/src/lib/stylekit.ts).

    These pin the Python side to values that were verified byte-for-byte against the TS
    implementation. If one of these fails, the two sides have drifted -- fix the hash/registry,
    do not just re-bless the numbers.
    """

    def test_hash_matches_the_typescript_implementation(self):
        # goldens captured by running hash() in stylekit.ts on the same inputs
        self.assertEqual(stylekit._hash(""), 654286759)
        self.assertEqual(stylekit._hash("a"), 2439684333)
        self.assertEqual(stylekit._hash("vegasplumbingco.com"), 2469278234)
        self.assertEqual(stylekit._hash("siteforge"), 2576269295)

    def test_resolution_matches_the_renderer(self):
        # each CAPTURED FROM styleFor() in stylekit.ts -- never hand-written. If the registry's
        # palette/theme/layout pools change these move, and the correct fix is to re-capture from
        # the renderer, not to guess a number that makes Python go green on its own.
        cases = [
            ({"category": "Plumbing"}, "vegasplumbingco.com", "#17405c", "minimal", "rail", "grain"),
            ({"category": "Plumbing"}, "atlantapipeworks.com", "#1c4a5a", "minimal", "split", "weave"),
            ({"category": "HVAC"}, "vegashvacquotes.com", "#1a3f5c", "bold", "split", "weave"),
            ({"category": "Lawn Care"}, "greenblademke.com", "#2d5a3d", "minimal", "rail", "grain"),
            # moved bold -> signature when `spec` joined the garage theme pool (2 -> 3 options,
            # so hash % len lands elsewhere). RE-CAPTURED from styleFor(), not guessed.
            ({"category": "Garage Door Repair"}, "rentongaragedoorco.com", "#24303d", "signature", "split", "grain"),
        ]
        for niche, seed, primary, theme, layout, texture in cases:
            got = stylekit.style_for(niche, seed)
            self.assertEqual(got["palette"]["primary"], primary, niche)
            self.assertEqual(got["theme"], theme, niche)
            self.assertEqual(got["layout"], layout, niche)
            self.assertEqual(got["texture"], texture, niche)

    def test_the_four_axes_are_seeded_independently(self):
        """Colour, treatment, structure and material must not move together.

        Seeded off one number, palette N would always arrive with theme N, layout N and texture N,
        so a trade could only ever produce as many looks as it has palettes -- the axes would
        multiply to nothing. This asserts the pairings actually vary across domains.
        """
        combos = set()
        for w in ("ace", "apex", "blue", "city", "swift", "pro", "elite", "metro", "summit",
                  "rapid", "titan", "vista", "delta", "onyx", "north", "prime", "royal", "ridge"):
            s = stylekit.style_for({"category": "Plumbing"}, f"{w}plumbing.com")
            combos.add((s["palette"]["primary"], s["theme"], s["layout"], s["texture"]))
        # plumbing carries 5 palettes x 3 themes x 3 layouts x 3 textures; if the axes were
        # correlated we would see at most 5 distinct combinations however many domains we tried.
        self.assertGreater(len(combos), 5,
                           f"only {len(combos)} combos across 18 domains -- the axes look correlated")

    def test_every_site_resolves_a_real_layout_and_texture(self):
        """Guards against naming a variant in the registry that has no CSS behind it.

        A layout or texture with no matching [data-*] block fails SILENTLY -- the attribute renders,
        nothing styles it, and the site just quietly looks like the default.
        """
        reg = stylekit.load_registry()
        layouts = {"stack", "split", "rail"}
        textures = {"none", "grain", "weave", "dots", "hatch"}
        for t in reg["trades"] + [reg["default"]]:
            self.assertTrue(t.get("layouts"), f"{t.get('match')} declares no layouts")
            self.assertTrue(t.get("textures"), f"{t.get('match')} declares no textures")
            for l in t["layouts"]:
                self.assertIn(l, layouts, f"{t.get('match')} names a layout with no CSS behind it")
            for x in t["textures"]:
                self.assertIn(x, textures, f"{t.get('match')} names a texture with no CSS behind it")
        for cat in ("Plumbing", "Pool Construction", "Alpaca Grooming"):
            got = stylekit.style_for({"category": cat}, "x.com")
            self.assertIn(got["layout"], layouts, cat)
            self.assertIn(got["texture"], textures, cat)

    def test_texture_variants_all_exist_in_the_stylesheet(self):
        """Every texture the registry can hand out must have a [data-texture="..."] rule."""
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        css = open(os.path.join(root, "engine", "src", "styles", "global.css"), encoding="utf-8").read()
        reg = stylekit.load_registry()
        named = {x for t in reg["trades"] + [reg["default"]] for x in t.get("textures", [])}
        for x in named:
            self.assertIn(f'[data-texture="{x}"]', css, f'texture "{x}" is offered but has no CSS')

    def test_trade_colours_follow_the_researched_convention(self):
        """A plumber must never come out green, and a lawn crew must never come out blue."""
        plumbing = stylekit.style_for({"category": "Plumbing"}, "anyplumber.com")["palette"]["primary"]
        lawn = stylekit.style_for({"category": "Lawn Care"}, "anylawn.com")["palette"]["primary"]
        # crude channel check: plumbing is blue-dominant, lawn is green-dominant
        p_r, p_g, p_b = (int(plumbing[i:i + 2], 16) for i in (1, 3, 5))
        l_r, l_g, l_b = (int(lawn[i:i + 2], 16) for i in (1, 3, 5))
        self.assertGreater(p_b, p_r, "plumbing primary should be blue-dominant")
        self.assertGreater(l_g, l_b, "lawn primary should be green-dominant")

    def test_same_trade_different_domains_are_not_twins(self):
        """The whole point: on-convention, but the factory must not stamp out identical sites."""
        looks = set()
        for w in ("ace", "apex", "blue", "city", "swift", "pro", "elite", "metro", "summit", "rapid"):
            s = stylekit.style_for({"category": "Plumbing"}, f"{w}plumbing.com")
            looks.add((s["palette"]["primary"], s["theme"]))
        self.assertGreater(len(looks), 1, "every plumber resolved to the same look")

    def test_unknown_trade_falls_back_and_garage_keeps_its_motif(self):
        self.assertIsNone(stylekit.style_for({"category": "Alpaca Grooming"}, "x.com")["motif"])
        self.assertEqual(stylekit.style_for({"category": "Garage Door Repair"}, "x.com")["motif"], "garage-door")

    def test_registry_entries_are_well_formed(self):
        reg = stylekit.load_registry()
        types = {"editorial", "technical", "modern"}
        for t in reg["trades"] + [reg["default"]]:
            self.assertIn(t["type"], types, t.get("match"))
            self.assertTrue(t["palettes"], t.get("match"))
            self.assertTrue(t["themes"], t.get("match"))
            self.assertTrue(t.get("why"), "every trade must say WHY it looks the way it does")
            for p in t["palettes"]:
                for k in ("primary", "primaryDark", "accent", "accentDark"):
                    self.assertRegex(p[k], r"^#[0-9a-f]{6}$")

    def test_every_palette_meets_wcag_aa(self):
        """Shells out to the real audit, which imports the real stylekit.ts.

        This guards the conversion path. The registry once shipped 26/27 palettes failing AA --
        white text on a light amber call button at 1.81:1 -- because contrast was a hex someone
        eyeballed rather than something the build checked. Now it is checked.
        """
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        audit = os.path.join(root, "engine", "tools", "contrast-audit.mjs")
        self.assertTrue(os.path.exists(audit), "the contrast audit tool is missing")
        r = subprocess.run(
            ["node", "--experimental-strip-types", audit, "--quiet"],
            cwd=os.path.join(root, "engine"), capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, f"contrast regression:\n{r.stdout}\n{r.stderr}")

    def test_reviews_gate_fails_closed(self):
        """Shells out to the reviews audit, which imports the real lib/reviews.ts.

        The reviews section is the one place the site is most tempted to lie, and fake
        testimonials are illegal (FTC 16 CFR 465). This guards that the gate refuses everything
        it should -- no data, missing attribution, a MISSING STAR RATING (which once rendered as
        an invented 5 stars), and an unverifiable aggregate.
        """
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        audit = os.path.join(root, "engine", "tools", "reviews-audit.mjs")
        self.assertTrue(os.path.exists(audit), "the reviews audit tool is missing")
        r = subprocess.run(
            ["node", "--experimental-strip-types", audit],
            cwd=os.path.join(root, "engine"), capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, f"reviews gate regression:\n{r.stdout}\n{r.stderr}")

    # ---- service.short generator (fail-closed content, no fake claims) ----

    def test_service_short_rejects_claims_accepts_descriptors(self):
        """A short is a plain descriptor. Anything that reads as a claim/hype/credential/number
        must be refused, exactly like a fake review would be."""
        bad = [
            "24/7 licensed pros, best in Vegas, 500+ 5-star jobs guaranteed",
            "Award-winning drain cleaning",          # rank/award
            "The finest water heater service around",  # superlative
            "Licensed and insured plumbers",          # credential
            "Clearing all clogs, guaranteed",         # guarantee (hype)
            "Trusted by 500 homeowners",              # number
            "",                                        # empty
            "A very long descriptor that keeps going well past any sane card subtitle length limit here",
        ]
        for t in bad:
            ok, _ = shorts.validate_short(t)
            self.assertFalse(ok, f"should have rejected: {t!r}")
        good = [
            "Clearing slow drains, blocked sewer lines and backed-up fixtures.",
            "Repair and replacement for tank and tankless water heaters.",
            "Same-day help for burst pipes, leaks and no-water calls.",
        ]
        for t in good:
            ok, why = shorts.validate_short(t)
            self.assertTrue(ok, f"should have accepted: {t!r} ({why})")

    def test_shorts_patterns_match_scorer(self):
        """The four claim/hype patterns are copied from scorer.py because scorer is a script that
        cannot be imported. This re-execs scorer's OWN definitions in isolation and asserts they
        classify a shared corpus identically to the mirrored copies -- so the two cannot drift."""
        import ast
        import re
        src = open(os.path.join(ROOT, "engine", "tools", "scorer.py"), encoding="utf-8").read()
        # ast.parse does NOT execute scorer.py (which would sys.exit on no build) -- it just reads
        # the tree, so we can pull each pattern's exact source and compile it in isolation.
        tree = ast.parse(src)
        defs = {}
        for node in tree.body:
            if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name):
                defs[node.targets[0].id] = ast.get_source_segment(src, node.value)

        def extract(name):
            return eval(defs[name], {"re": re})
        corpus = ["#1 rated", "number one", "award-winning", "voted best", "top-rated",
                  "5-star service", "⭐ great", "the best in class", "unbeatable value",
                  "cheapest around", "lowest price", "guaranteed results", "100% done",
                  "finest premier leading exclusively", "licensed and insured, bonded, certified",
                  "clearing slow drains and sewer lines", "repair for tank water heaters"]
        for name in ("FORBIDDEN_CLAIM", "SOFT_SUPERLATIVE", "_META_HYPE", "_META_CREDENTIAL"):
            theirs = extract(name)
            mine = getattr(shorts, name)
            for s in corpus:
                self.assertEqual(
                    bool(theirs.search(s)), bool(mine.search(s)),
                    f"{name} drifted from scorer.py on {s!r}")


if __name__ == "__main__":
    unittest.main()
