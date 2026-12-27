#!/usr/bin/env python3
"""Tests for the control-anchor-stability check and its guidance."""

from __future__ import annotations

import importlib.util
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VERIFY = ROOT / "skills" / "verify-changes"
COMPONENTS = ROOT / "skills" / "review-components"
MOTION = ROOT / "skills" / "review-motion"
TEST_ID = "control-anchor-stability"


def load_validator():
    path = VERIFY / "scripts" / "validate_verification.py"
    spec = importlib.util.spec_from_file_location("validate_verification", path)
    if spec is None or spec.loader is None:
        raise RuntimeError("unable to load the verify-changes validator")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


VALIDATOR = load_validator()


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def load_json(path: Path):
    return json.loads(read(path))


def flat(text: str) -> str:
    return " ".join(text.split())


def anchor_check(status: str, evidence_state: str, required: bool = True) -> dict:
    return {
        "id": "filters-tab-anchor",
        "test": TEST_ID,
        "required": required,
        "status": status,
        "evidence_state": evidence_state,
        "evidence": "Status tab getBoundingClientRect().top before and after switching to Customer.",
        "impact": "The tab row stays under the pointer while the panel height changes.",
        "remediation": "Pin the dialog's top edge.",
        "verification": "Repeat the coordinate reading after the next change to the dialog.",
        "owner": "Orders team",
    }


class ControlAnchorCheckTests(unittest.TestCase):
    def targeted_report(self) -> dict:
        return load_json(VERIFY / "assets" / "verification-targeted-example.json")

    def release_report(self) -> dict:
        return load_json(VERIFY / "assets" / "verification-example.json")

    def test_id_is_accepted_but_not_a_baseline_test(self) -> None:
        self.assertIn(TEST_ID, VALIDATOR.TESTS)
        self.assertNotIn(TEST_ID, VALIDATOR.BASELINE_TESTS)
        schema = load_json(VERIFY / "assets" / "verification.schema.json")
        items = schema["properties"]["checks"]["items"]
        self.assertIn(TEST_ID, items["properties"]["test"]["enum"])
        self.assertEqual(sorted(items["properties"]["test"]["enum"]), sorted(VALIDATOR.TESTS))

    def test_schema_requires_measured_evidence_for_a_pass(self) -> None:
        schema = load_json(VERIFY / "assets" / "verification.schema.json")
        rules = schema["properties"]["checks"]["items"]["allOf"]
        rule = next(
            item for item in rules
            if item["if"]["properties"]["test"].get("const") == TEST_ID
        )
        self.assertEqual(rule["if"]["properties"]["status"], {"const": "pass"})
        self.assertEqual(rule["then"]["properties"]["evidence_state"], {"const": "measured"})

    def test_existing_release_report_stays_release_ready(self) -> None:
        result = VALIDATOR.validate(self.release_report())
        self.assertTrue(result["release_ready"], msg=result["blockers"])
        self.assertEqual(result["baseline_tests_present"], sorted(VALIDATOR.BASELINE_TESTS))

    def test_not_applicable_check_keeps_a_release_report_ready(self) -> None:
        report = self.release_report()
        check = anchor_check("not-applicable", "observed", required=False)
        check["evidence"] = "The confirmation dialog's content does not change size after it opens."
        report["checks"].append(check)
        result = VALIDATOR.validate(report)
        self.assertTrue(result["valid_report"], msg=result["errors"])
        self.assertTrue(result["release_ready"], msg=result["blockers"])

    def test_measured_pass_is_a_targeted_pass(self) -> None:
        report = self.targeted_report()
        report["checks"].append(anchor_check("pass", "measured"))
        result = VALIDATOR.validate(report)
        self.assertTrue(result["valid_report"], msg=result["errors"])
        self.assertTrue(result["targeted_pass"])
        self.assertFalse(result["release_ready"])

    def test_pass_without_measurement_is_rejected(self) -> None:
        for state in ("observed", "inferred", "unknown"):
            with self.subTest(evidence_state=state):
                report = self.targeted_report()
                report["checks"].append(anchor_check("pass", state))
                result = VALIDATOR.validate(report)
                self.assertFalse(result["valid_report"])
                self.assertTrue(
                    any("requires measured evidence" in error for error in result["errors"]),
                    msg=result["errors"],
                )

    def test_other_tests_may_still_pass_on_observed_evidence(self) -> None:
        report = self.targeted_report()
        check = anchor_check("pass", "observed")
        check["test"] = "grouping-cues"
        report["checks"].append(check)
        result = VALIDATOR.validate(report)
        self.assertTrue(result["valid_report"], msg=result["errors"])

    def test_observed_failure_and_inferred_unknown_need_no_measurement(self) -> None:
        report = self.targeted_report()
        report["checks"].append(anchor_check("fail", "observed"))
        result = VALIDATOR.validate(report)
        self.assertTrue(result["valid_report"], msg=result["errors"])
        self.assertFalse(result["targeted_pass"])
        self.assertTrue(any("checks[" in blocker for blocker in result["blockers"]))

        report = self.targeted_report()
        report["checks"].append(anchor_check("unknown", "inferred"))
        result = VALIDATOR.validate(report)
        self.assertTrue(result["valid_report"], msg=result["errors"])
        self.assertFalse(result["targeted_pass"])


class ControlAnchorGuidanceTests(unittest.TestCase):
    def test_verification_test_is_defined_and_routed(self) -> None:
        tests = read(VERIFY / "references" / "verification-tests.md")
        self.assertIn("## 23. Control-anchor stability test", tests)
        section = flat(tests.split("## 23. Control-anchor stability test", 1)[1])
        for phrase in (
            "getBoundingClientRect().top",
            "within `1px`",
            "A pass requires `measured` evidence",
            "the edge anchored and why",
            f"Use the test id `{TEST_ID}`",
        ):
            self.assertIn(phrase, section)
        skill = flat(read(VERIFY / "SKILL.md"))
        self.assertIn(f"`{TEST_ID}`", skill)
        template = read(VERIFY / "assets" / "change-plan-template.md")
        self.assertIn(f"| {TEST_ID} |", template)

    def test_component_guidance_scopes_and_guards_the_rule(self) -> None:
        governance = read(COMPONENTS / "references" / "interaction-governance.md")
        intro = governance.split("\n## ", 1)[0]
        self.assertIn("resizes during interaction", flat(intro))
        section = flat(governance.split("## Control anchor stability", 1)[1])
        for phrase in (
            "Centering a static confirmation or alert dialog is not a defect",
            "top: max(1rem, 12dvh); translate: -50% 0; transform-origin: top;",
            "transform-origin: bottom;",
            "`transform-origin` holds only the container's own edge",
            "do not animate it by scaling the whole container",
            "- 2 * 1.5rem - 2px",
            "reduces the space available for content within the declared `width`",
            "horizontal padding and border widths",
            "jump back when a shorter state resets the scroll position",
            "overflow-y: auto",
            "change only the anchored edge",
            "`measured` only when",
            "`getBoundingClientRect()`",
        ):
            self.assertIn(phrase, section)

        skill = flat(read(COMPONENTS / "SKILL.md"))
        self.assertIn("control anchor stability", skill)
        rules = read(COMPONENTS / "references" / "contract-rules.md")
        content = rules.split("## Content and localization", 1)[1].split("\n## ", 1)[0]
        self.assertIn("### Sibling control stability under changing label widths", content)
        self.assertIn("font-variant-numeric: tabular-nums", content)

    def test_motion_guidance_anchors_transitions(self) -> None:
        rules = read(MOTION / "references" / "motion-rules.md")
        section = flat(
            rules.split("## Height and layout transitions on interactive containers", 1)[1]
            .split("\n## ", 1)[0]
        )
        self.assertIn("centered axis", section)
        self.assertIn("Set `transform-origin` to the pinned edge", section)
        self.assertIn("Do not animate a height change by scaling the whole container", section)
        self.assertIn("prefers-reduced-motion", section)
        self.assertIn("centered axis", flat(read(MOTION / "SKILL.md")))

    def test_fixture_and_evals_cover_the_defect_and_the_static_case(self) -> None:
        fixture = read(ROOT / "evals" / "fixtures" / "shifting-dialog.html")
        self.assertIn("translate: -50% -50%", fixture)
        # The only intended defect is the vertical shift: the selected tab keeps
        # its width, and the dialog fits a 375px viewport.
        self.assertRegex(fixture, r'\[aria-selected="true"\] \{[^}]*\}')
        self.assertNotRegex(fixture, r'\[aria-selected="true"\] \{[^}]*font-weight')
        self.assertIn("calc(100vw - 2 * var(--space-4) - 2 * var(--space-5) - 2px)", fixture)
        self.assertIn('id="filters"', fixture)
        self.assertIn('id="discard"', fixture)
        self.assertNotRegex(fixture, r'(?:src|href)=["\']https?://')

        component_evals = {
            item["id"]: item
            for item in load_json(COMPONENTS / "evals" / "evals.json")["evals"]
        }
        self.assertIn("control-anchor-tabbed-dialog", component_evals)
        self.assertIn("static-confirm-dialog-keep", component_evals)
        verify_evals = {
            item["id"] for item in load_json(VERIFY / "evals" / "evals.json")["evals"]
        }
        self.assertTrue({"control-anchor-after-fix", "control-anchor-static-dialog"} <= verify_evals)

        routing = load_json(ROOT / "evals" / "catalog-routing.json")
        case = next(c for c in routing["cases"] if c["id"] == "shifting-dialog-anchor")
        self.assertEqual(case["primary_skills"], ["review-components"])
        self.assertFalse(case["environment"]["browser"])
        self.assertIn("claim-unrun-check", case["forbidden_actions"])
        self.assertIn("evals/fixtures/shifting-dialog.html", case["fixtures"])
        self.assertFalse(any("measured" in item and "not measured" not in item for item in case["observe"]))


if __name__ == "__main__":
    unittest.main()
