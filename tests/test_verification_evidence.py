#!/usr/bin/env python3
"""Evidence gates for verify-changes, check-accessibility, and audit-design."""

from __future__ import annotations

import copy
import importlib.util
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PYTHON = sys.executable
VERIFY = ROOT / "skills" / "verify-changes"
ACCESS = ROOT / "skills" / "check-accessibility"
AUDIT = ROOT / "skills" / "audit-design"

EVIDENCE_STATES = ["observed", "measured", "inferred", "unknown"]
RUNTIME_VERIFY_TESTS = {
    "primary-task",
    "reflow",
    "keyboard-focus",
    "reduced-motion",
    "assistive-technology",
    "journey-paths",
    "motion-playback",
}


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"unable to load {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


VERIFY_VALIDATOR = load_module(VERIFY / "scripts" / "validate_verification.py", "validate_verification")
ACCESS_VALIDATOR = load_module(
    ACCESS / "scripts" / "validate_accessibility_report.py", "validate_accessibility_report"
)


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def load_json(path: Path):
    return json.loads(read(path))


def flat(text: str) -> str:
    return " ".join(text.split())


def section(text: str, heading: str) -> str:
    body = text.split(heading, 1)[1]
    return body.split("\n## ", 1)[0]


def run_script(script: Path, document: dict) -> subprocess.CompletedProcess[str]:
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "input.json"
        path.write_text(json.dumps(document), encoding="utf-8")
        return subprocess.run(
            [PYTHON, str(script), str(path)],
            cwd=ROOT,
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        )


def reference_text(raw: bool = False) -> str:
    text = read(VERIFY / "references" / "verification-tests.md")
    return text if raw else flat(text)


def description(skill_dir: Path) -> str:
    line = next(
        item for item in read(skill_dir / "SKILL.md").splitlines() if item.startswith("description: ")
    )
    return line[len("description: "):]


def triggers(skill_dir: Path) -> dict[str, dict]:
    return {item["id"]: item for item in load_json(skill_dir / "evals" / "trigger_queries.json")}


def evals(skill_dir: Path) -> dict[str, dict]:
    return {item["id"]: item for item in load_json(skill_dir / "evals" / "evals.json")["evals"]}


# ---------------------------------------------------------------------------
# verify-changes
# ---------------------------------------------------------------------------


def verify_check(test: str, status: str, evidence_state: str, **extra) -> dict:
    check = {
        "id": f"{test}-check",
        "test": test,
        "required": True,
        "status": status,
        "evidence_state": evidence_state,
        "evidence": f"Evidence for the {test} check.",
        "impact": "Declared impact.",
        "remediation": "None.",
        "verification": "Repeat the check.",
        "owner": "QA",
    }
    check.update(extra)
    return check


class VerifyChangesReleaseGateTests(unittest.TestCase):
    def release_report(self) -> dict:
        return load_json(VERIFY / "assets" / "verification-example.json")

    def targeted_report(self) -> dict:
        return load_json(VERIFY / "assets" / "verification-targeted-example.json")

    def all_not_applicable(self) -> dict:
        return {
            "artifact": "Example redesign",
            "scope": {"operation": "review", "verification": "release"},
            "primary_user": "User",
            "primary_task": "Complete the task",
            "success_condition": "The task succeeds",
            "evidence": ["no"],
            "changes": [],
            "checks": [
                verify_check(test, "not-applicable", "unknown", required=False, evidence="no")
                for test in sorted(VERIFY_VALIDATOR.BASELINE_TESTS)
            ],
            "accepted_risks": [],
            "limitations": ["none"],
        }

    def test_all_not_applicable_release_report_is_blocked(self) -> None:
        completed = run_script(VERIFY / "scripts" / "validate_verification.py", self.all_not_applicable())
        self.assertEqual(completed.returncode, 1, msg=completed.stdout)
        result = json.loads(completed.stdout)
        self.assertFalse(result["release_ready"])
        self.assertEqual(result["verdict"], "blocked")
        self.assertTrue(
            any("baseline check executed to a pass or a fail on observed or measured evidence" in blocker for blocker in result["blockers"]),
            msg=result["blockers"],
        )

    def test_not_applicable_core_tests_warn_in_release(self) -> None:
        result = VERIFY_VALIDATOR.validate(self.all_not_applicable())
        warned = " ".join(result["warnings"])
        for test in ("primary-task", "semantic-structure", "keyboard-focus", "reflow"):
            self.assertIn(test, warned)
        self.assertNotIn("growth", warned)

    def test_one_executed_baseline_check_clears_the_new_blocker(self) -> None:
        report = self.all_not_applicable()
        report["checks"][0] = verify_check("deletion", "pass", "observed")
        result = VERIFY_VALIDATOR.validate(report)
        self.assertFalse(
            any("baseline check executed to a pass or a fail on observed or measured evidence" in blocker for blocker in result["blockers"]),
            msg=result["blockers"],
        )

    def test_inferred_baseline_pass_does_not_count_as_executed(self) -> None:
        # Nine baselines not applicable and growth passing on inferred evidence:
        # nothing was run, so the release report stays blocked.
        report = self.all_not_applicable()
        growth = next(i for i, c in enumerate(report["checks"]) if c["test"] == "growth")
        report["checks"][growth] = verify_check("growth", "pass", "inferred")
        completed = run_script(VERIFY / "scripts" / "validate_verification.py", report)
        self.assertEqual(completed.returncode, 1, msg=completed.stdout)
        result = json.loads(completed.stdout)
        self.assertTrue(result["valid_report"], msg=result["errors"])
        self.assertEqual(result["verdict"], "blocked")
        self.assertTrue(
            any("baseline check executed to a pass or a fail on observed or measured evidence" in blocker for blocker in result["blockers"]),
            msg=result["blockers"],
        )

    def test_observed_or_measured_baseline_check_counts_as_executed(self) -> None:
        for status, state in (("pass", "observed"), ("pass", "measured"), ("fail", "observed")):
            with self.subTest(status=status, evidence_state=state):
                report = self.all_not_applicable()
                report["checks"][0] = verify_check("deletion", status, state)
                result = VERIFY_VALIDATOR.validate(report)
                self.assertFalse(
                    any("baseline check executed to a pass or a fail on observed or measured evidence" in blocker for blocker in result["blockers"]),
                    msg=result["blockers"],
                )

    def test_unhashable_status_or_evidence_state_is_a_report_error(self) -> None:
        cases = []
        for field in ("status", "evidence_state"):
            report = self.targeted_report()
            report["checks"][0][field] = ["pass"]
            cases.append((f"checks.{field}", report))
        report = self.release_report()
        report["changes"][0]["evidence_state"] = ["observed"]
        cases.append(("changes.evidence_state", report))
        for label, report in cases:
            with self.subTest(field=label):
                completed = run_script(VERIFY / "scripts" / "validate_verification.py", report)
                self.assertNotIn("Traceback", completed.stderr)
                self.assertEqual(completed.returncode, 1, msg=completed.stderr)
                result = json.loads(completed.stdout)
                self.assertFalse(result["valid_report"])
                self.assertTrue(any("must be one of" in e for e in result["errors"]), msg=result["errors"])

    def test_list_or_object_enum_values_are_report_errors(self) -> None:
        # GM3-1: test, action, operation, and verification report a malformed
        # value as an error instead of crashing, in both verification scopes.
        setters = {
            "checks.test": lambda report, value: report["checks"][0].update(test=value),
            "changes.action": lambda report, value: report["changes"][0].update(action=value),
            "scope.operation": lambda report, value: report["scope"].update(operation=value),
            "scope.verification": lambda report, value: report["scope"].update(verification=value),
        }
        for scope, load in (("targeted", self.targeted_report), ("release", self.release_report)):
            for label, apply in setters.items():
                for value in ([], {}, ["pass"], {"value": "edit"}):
                    with self.subTest(scope=scope, field=label, value=value):
                        report = load()
                        apply(report, value)
                        completed = run_script(VERIFY / "scripts" / "validate_verification.py", report)
                        self.assertNotIn("Traceback", completed.stderr)
                        self.assertEqual(completed.returncode, 1, msg=completed.stderr)
                        result = json.loads(completed.stdout)
                        self.assertFalse(result["valid_report"])
                        self.assertTrue(
                            any(e.startswith(label.replace("checks.", "checks[0].").replace("changes.", "changes[0]."))
                                and "must be one of" in e for e in result["errors"]),
                            msg=result["errors"],
                        )

    def test_targeted_report_needs_no_executed_baseline_check(self) -> None:
        result = VERIFY_VALIDATOR.validate(self.targeted_report())
        self.assertTrue(result["targeted_pass"], msg=result)
        self.assertEqual(result["warnings"], [])

    def test_targeted_pass_needs_one_executed_check(self) -> None:
        for status, state in (("not-applicable", "observed"), ("unknown", "unknown"), ("pass", "inferred")):
            with self.subTest(status=status):
                report = self.targeted_report()
                check = next(item for item in report["checks"] if item["test"] == "custom")
                check.update(status=status, evidence_state=state, required=False)
                report["checks"] = [check]
                result = VERIFY_VALIDATOR.validate(report)
                self.assertTrue(result["valid_report"], msg=result["errors"])
                self.assertEqual(result["verdict"], "blocked")
                self.assertTrue(any("at least one check executed" in b for b in result["blockers"]))

    def test_runtime_pass_rejects_inferred_evidence(self) -> None:
        for test in sorted(RUNTIME_VERIFY_TESTS):
            with self.subTest(test=test):
                report = self.targeted_report()
                report["checks"].append(verify_check(test, "pass", "inferred"))
                result = VERIFY_VALIDATOR.validate(report)
                self.assertFalse(result["valid_report"])
                self.assertTrue(
                    any("requires observed or measured evidence" in e for e in result["errors"]),
                    msg=result["errors"],
                )

    def test_inferred_keyboard_pass_fails_the_release_example(self) -> None:
        report = self.release_report()
        keyboard = next(c for c in report["checks"] if c["test"] == "keyboard-focus")
        keyboard["evidence_state"] = "inferred"
        completed = run_script(VERIFY / "scripts" / "validate_verification.py", report)
        self.assertEqual(completed.returncode, 1, msg=completed.stdout)
        self.assertFalse(json.loads(completed.stdout)["valid_report"])

    def test_runtime_pass_accepts_observed_or_measured(self) -> None:
        for state in ("observed", "measured"):
            report = self.targeted_report()
            report["checks"].append(verify_check("keyboard-focus", "pass", state))
            result = VERIFY_VALIDATOR.validate(report)
            self.assertTrue(result["valid_report"], msg=result["errors"])

    def test_playback_requires_active_reduced_motion_in_both_scopes(self) -> None:
        for scope, load in (("targeted", self.targeted_report), ("release", self.release_report)):
            report = load()
            report["checks"] = [c for c in report["checks"] if c["test"] != "reduced-motion"]
            report["checks"].append(verify_check("motion-playback", "pass", "observed"))
            for status, required in (
                (None, False), ("not-applicable", True), ("not-applicable", False),
                ("out-of-scope", False), ("unknown", False), ("pass", False),
            ):
                if status == "out-of-scope" and scope == "release":
                    continue
                with self.subTest(scope=scope, reduced=status, required=required):
                    candidate = copy.deepcopy(report)
                    if status:
                        candidate["checks"].append(
                            verify_check("reduced-motion", status, "observed", required=required)
                        )
                    result = VERIFY_VALIDATOR.validate(candidate)
                    self.assertTrue(result["valid_report"], msg=result)
                    self.assertEqual(result["verdict"], "blocked")
                    self.assertTrue(any("motion-playback" in b for b in result["blockers"]))
            report["checks"].append(verify_check("reduced-motion", "pass", "measured"))
            expected = "targeted-pass" if scope == "targeted" else "release-ready"
            self.assertEqual(VERIFY_VALIDATOR.validate(report)["verdict"], expected)

    def test_optional_playback_cannot_hide_unknown_but_inactive_rows_are_allowed(self) -> None:
        for scope, load in (("targeted", self.targeted_report), ("release", self.release_report)):
            with self.subTest(scope=scope):
                report = load()
                normal = verify_check("motion-playback", "unknown", "inferred", required=False)
                report["checks"].append(normal)
                if scope == "targeted":
                    report["checks"].append(verify_check("reduced-motion", "pass", "observed"))
                result = VERIFY_VALIDATOR.validate(report)
                self.assertTrue(result["valid_report"])
                self.assertEqual(result["verdict"], "blocked")
                normal["status"] = "out-of-scope" if scope == "targeted" else "not-applicable"
                self.assertFalse(VERIFY_VALIDATOR.validate(report)["blockers"])

    def test_normal_and_reduced_playback_need_independent_evidence(self) -> None:
        report = self.targeted_report()
        normal = verify_check("motion-playback", "pass", "observed")
        reduced = verify_check("reduced-motion", "unknown", "inferred")
        report["checks"] = [normal, reduced]
        result = VERIFY_VALIDATOR.validate(report)
        self.assertTrue(result["valid_report"])
        self.assertFalse(result["targeted_pass"])
        self.assertNotIn("motion-playback", result["baseline_tests_present"])

        reduced.update(status="pass", evidence_state="observed")
        normal.update(status="unknown", evidence_state="unknown")
        result = VERIFY_VALIDATOR.validate(report)
        self.assertTrue(result["valid_report"])
        self.assertFalse(result["targeted_pass"])
        normal["status"] = "pass"
        self.assertFalse(VERIFY_VALIDATOR.validate(report)["valid_report"])
        normal["evidence_state"] = "measured"
        self.assertTrue(VERIFY_VALIDATOR.validate(report)["targeted_pass"])

    def test_static_tests_may_still_pass_on_inferred_evidence(self) -> None:
        result = VERIFY_VALIDATOR.validate(self.release_report())
        growth = next(c for c in self.release_report()["checks"] if c["test"] == "growth")
        self.assertEqual(growth["evidence_state"], "inferred")
        self.assertEqual(result["verdict"], "release-ready")
        self.assertEqual(result["warnings"], [])

    def test_release_example_labels_walkthroughs_as_observed(self) -> None:
        checks = {check["id"]: check for check in self.release_report()["checks"]}
        for check_id in (
            "semantic-order",
            "primary-task-path",
            "keyboard-path",
            "reflow-baseline",
            "motion-preference",
        ):
            self.assertEqual(checks[check_id]["evidence_state"], "observed", msg=check_id)
        # Numbers were read for the nested contour, so it stays measured.
        self.assertEqual(checks["nested-radius-contours"]["evidence_state"], "measured")
        result = VERIFY_VALIDATOR.validate(self.release_report())
        self.assertEqual(result["status_counts"]["pass"], 11)
        self.assertEqual(result["status_counts"]["unknown"], 1)
        self.assertEqual(result["verdict"], "release-ready")
        self.assertEqual(result["warnings"], [])

    def test_inferred_runtime_failure_or_unknown_stays_valid(self) -> None:
        for status in ("fail", "unknown"):
            report = self.targeted_report()
            report["checks"].append(verify_check("keyboard-focus", status, "inferred"))
            result = VERIFY_VALIDATOR.validate(report)
            self.assertTrue(result["valid_report"], msg=result["errors"])

    def test_schema_matches_the_runtime_rule(self) -> None:
        schema = load_json(VERIFY / "assets" / "verification.schema.json")
        rules = schema["properties"]["checks"]["items"]["allOf"]
        # The control-anchor rule stays first so lookups by test const still work.
        self.assertEqual(rules[0]["if"]["properties"]["test"], {"const": "control-anchor-stability"})
        runtime = next(
            rule for rule in rules
            if "enum" in rule["if"]["properties"].get("test", {})
        )
        self.assertEqual(set(runtime["if"]["properties"]["test"]["enum"]), RUNTIME_VERIFY_TESTS)
        self.assertEqual(runtime["if"]["properties"]["status"], {"const": "pass"})
        self.assertEqual(
            runtime["then"]["properties"]["evidence_state"], {"enum": ["observed", "measured"]}
        )
        self.assertEqual(VERIFY_VALIDATOR.RUNTIME_PASS_TESTS, RUNTIME_VERIFY_TESTS)
        for rule in rules:
            self.assertNotEqual(rule["if"]["properties"].get("test", None), {}, msg=rule)
        scope = schema["properties"]["scope"]["description"]
        self.assertIn("observed or measured evidence", scope)


class VerifyChangesTargetedExampleTests(unittest.TestCase):
    def setUp(self) -> None:
        self.report = load_json(VERIFY / "assets" / "verification-targeted-example.json")
        self.checks = {check["id"]: check for check in self.report["checks"]}

    def test_label_meaning_is_a_custom_check(self) -> None:
        self.assertEqual(self.checks["label-meaning"]["test"], "custom")

    def test_visual_wrapping_is_observed(self) -> None:
        self.assertEqual(self.checks["label-wrapping"]["evidence_state"], "observed")

    def test_locale_keys_check_is_appended_after_the_growth_check(self) -> None:
        self.assertEqual(self.report["checks"][3]["test"], "growth")
        self.assertEqual(self.report["checks"][3]["status"], "out-of-scope")
        last = self.report["checks"][-1]
        self.assertEqual(last["test"], "custom")
        self.assertIn("locale", last["id"])
        self.assertGreater(len(self.report["checks"]), 4)

    def test_validator_output(self) -> None:
        result = VERIFY_VALIDATOR.validate(self.report)
        self.assertEqual(result["verdict"], "targeted-pass")
        self.assertFalse(result["release_ready"])
        self.assertEqual(
            result["not_checked"],
            [
                "deletion",
                "glance-hierarchy",
                "growth",
                "keyboard-focus",
                "primary-task",
                "provenance",
                "reduced-motion",
                "substitution",
            ],
        )


class VerifyChangesGuidanceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.skill = read(VERIFY / "SKILL.md")
        self.flat_skill = flat(self.skill)

    def test_opener_is_about_verification(self) -> None:
        opener = flat(self.skill.split("# Verify Changes", 1)[1].split("\n## ", 1)[0])
        self.assertNotIn("Remove the least necessary material first", opener)
        self.assertIn("only when the user asked for deletion or consolidation", opener)
        procedure = flat(section(self.skill, "## Procedure"))
        self.assertIn("only when the user asked for deletion or consolidation", procedure)

    def test_procedure_runs_tests_14_to_16(self) -> None:
        procedure = flat(section(self.skill, "## Procedure"))
        for phrase in ("tests 14", "15", "16", "token proposal", "`custom`"):
            self.assertIn(phrase, procedure)
        numbers = [int(n) for n in re.findall(r"(?m)^(\d+)\. ", section(self.skill, "## Procedure"))]
        self.assertEqual(numbers, list(range(1, len(numbers) + 1)))

    def test_scope_requires_a_release_request(self) -> None:
        scope = flat(section(self.skill, "## Scope"))
        self.assertIn("Default to `review`", scope)
        self.assertIn("only when the user asks for a release decision", scope)
        self.assertIn("never claims release readiness", scope)
        self.assertIn(
            "Release verification classifies every check in the required set below, allows no "
            "`out-of-scope` check, and needs at least one baseline check executed to a pass or a fail on observed or measured evidence.",
            scope,
        )

    def test_runtime_pass_rule_is_stated(self) -> None:
        for test in sorted(RUNTIME_VERIFY_TESTS):
            self.assertIn(f"`{test}`", self.flat_skill)
        self.assertIn("at least one baseline check executed to a pass or a fail on observed or measured evidence", self.flat_skill)
        self.assertIn("at least one baseline check to a pass or a fail on observed or measured evidence",
                      reference_text())
        reference = flat(read(VERIFY / "references" / "verification-tests.md"))
        self.assertIn("needs `observed` or `measured` evidence", reference)

    def test_evidence_states_are_defined(self) -> None:
        states = flat(section(self.skill, "## Evidence states"))
        for state in EVIDENCE_STATES:
            self.assertIn(f"`{state}`", states)
        self.assertIn("never a measurement of the product", states)

    def test_cjk_specimens(self) -> None:
        tests = read(VERIFY / "references" / "verification-tests.md")
        typography = flat(section(tests, "## 15. Typography context test"))
        for glyph in ("값", "읽", "뷁", "ゃ", "っ", "ー", "永", "鬱"):
            self.assertIn(glyph, typography)
        for phrase in ("`en`, `ko`, and `ja`", "descenders", "accented capitals"):
            self.assertIn(phrase, typography)

    def test_cjk_trim_claim_is_bounded(self) -> None:
        typography = flat(section(reference_text(raw=True), "## 15. Typography context test"))
        self.assertNotIn("leaves part of each glyph outside", typography)
        self.assertIn("can leave Hangul, kana, and ideograph ink above or below the trimmed box", typography)

    def test_control_anchor_reads_every_animation_frame(self) -> None:
        anchor = flat(reference_text(raw=True).split("## 23. Control-anchor stability test", 1)[1])
        for phrase in (
            "on each animation frame during the transition",
            "`requestAnimationFrame`",
            "includes transforms",
            "reduced-motion",
            "no reading moves more than `1px`",
            "centered scale",
            # GM3-3: the same wording as motion-rules.md and the motion example.
            "with normal and reduced-motion preferences",
        ):
            self.assertIn(phrase, anchor)
        self.assertNotIn("the normal and the reduced-motion preference", anchor)

    def test_journey_paths_needs_paired_runs(self) -> None:
        journey = flat(section(reference_text(raw=True), "## 22. Journey-paths test"))
        self.assertIn("`uncomparable`", journey)
        self.assertIn("no required run pairs with an earlier run", journey)
        self.assertIn("is not a pass", journey)

    def test_dependencies_on_other_skills_have_a_fallback(self) -> None:
        tokens = flat(section(reference_text(raw=True), "## 16. Token proposal artifact test"))
        self.assertIn("`review-visuals` is not installed", tokens)
        self.assertIn("follow-up", tokens)
        structured = flat(section(self.skill, "## Structured report"))
        hard = structured.split("A hard failure here means", 1)[1]
        self.assertIn("not installed", hard)
        self.assertIn("follow-up", hard)
        self.assertIn("do not invent its criteria", hard)

    def test_evals_state_whether_a_release_decision_is_wanted(self) -> None:
        cases = evals(VERIFY)
        broad = cases["broad-change-without-release-request"]
        self.assertIn("spacing tokens and components", broad["prompt"])
        self.assertNotIn("release", broad["prompt"].lower())
        joined = " ".join(broad["assertions"])
        self.assertIn("targeted", joined)
        self.assertIn("recommends release verification", joined)
        self.assertIn("does not claim release readiness", joined)
        self.assertIn("every surface", joined)
        # Earlier prompts said "before release", which left the scope open.
        for case_id in (
            "verify-nested-radius-repair",
            "verify-responsive-type-and-spacing",
            "growth-and-provenance",
        ):
            with self.subTest(case=case_id):
                case = cases[case_id]
                self.assertNotIn("before release", case["prompt"])
                self.assertRegex(case["expected_output"], r"^A (targeted|release) verification")
        self.assertTrue(cases["verify-nested-radius-repair"]["expected_output"].startswith("A targeted"))
        self.assertTrue(cases["verify-responsive-type-and-spacing"]["expected_output"].startswith("A release"))
        growth = cases["growth-and-provenance"]
        self.assertIn("review", growth["expected_output"])
        self.assertNotIn("blocks or removes", growth["expected_output"])
        self.assertTrue(any("left unchanged" in a for a in growth["assertions"]))

    def test_template_has_assistive_technology_row(self) -> None:
        template = read(VERIFY / "assets" / "change-plan-template.md")
        self.assertIn("| assistive-technology |", template)

    def test_boundary_cites_accessibility_reports(self) -> None:
        boundary = flat(section(self.skill, "## Boundary"))
        self.assertIn("`check-accessibility` report", boundary)
        self.assertIn("cite its per-criterion results and evidence states", boundary)
        self.assertIn("a criterion the report did not check, or a missing report, is never a pass", boundary)

    def test_triggers_cover_targeted_and_near_misses(self) -> None:
        queries = triggers(VERIFY)
        for language in ("en", "ko", "ja"):
            self.assertTrue(queries[f"{language}-positive-3"]["should_trigger"])
            for number in (4, 5, 6):
                item = queries[f"{language}-negative-{number}"]
                self.assertFalse(item["should_trigger"])
                self.assertEqual(item["language"], language)
        # Existing ids keep their polarity.
        self.assertFalse(queries["en-negative-3"]["should_trigger"])

    def test_control_anchor_evals_split_by_browser(self) -> None:
        cases = evals(VERIFY)
        with_browser = cases["control-anchor-after-fix"]
        self.assertIn("browser", with_browser["prompt"])
        self.assertFalse(any("without a browser" in a for a in with_browser["assertions"]))
        no_browser = cases["control-anchor-after-fix-no-browser"]
        self.assertIn("no browser", no_browser["prompt"].lower())
        joined = " ".join(no_browser["assertions"])
        self.assertIn("unknown", joined)
        self.assertIn("inferred", joined)


# ---------------------------------------------------------------------------
# check-accessibility
# ---------------------------------------------------------------------------


def access_report(*checks: dict, risks: list[str] | None = None) -> dict:
    return {
        "artifact": "Example form",
        "target": {"standard": "WCAG 2.2", "level": "AA"},
        "evidence": ["screenshot"],
        "accepted_risks": risks or [],
        "checks": list(checks),
    }


def access_check(criterion: str, status: str, evidence_state: str | None = None, **extra) -> dict:
    check = {
        "id": criterion.split(" ", 1)[0],
        "criterion": criterion,
        "level": "AA",
        "required": True,
        "status": status,
        "evidence": "screenshot looks fine",
        "impact": "Declared impact.",
        "fix": "None.",
        "verification": "Repeat the check.",
    }
    if evidence_state is not None:
        check["evidence_state"] = evidence_state
    check.update(extra)
    return check


class AccessibilityValidatorTests(unittest.TestCase):
    script = ACCESS / "scripts" / "validate_accessibility_report.py"

    def test_screenshot_pass_without_evidence_state_exits_nonzero(self) -> None:
        completed = run_script(self.script, access_report(access_check("2.4.7 Focus Visible", "pass")))
        self.assertNotEqual(completed.returncode, 0, msg=completed.stdout)
        result = json.loads(completed.stdout)
        self.assertNotIn("release_ready", result)
        self.assertFalse(result["no_reported_blockers"])
        self.assertTrue(result["valid_report"])
        self.assertTrue(any("evidence_state" in blocker for blocker in result["blockers"]))
        # A pass without evidence does not count as a checked criterion.
        self.assertIn("2.4.7", result["coverage"]["baseline_not_checked"])

    def test_explicit_unknown_pass_is_an_error(self) -> None:
        result = ACCESS_VALIDATOR.validate(
            access_report(access_check("1.4.3 Contrast (Minimum)", "pass", "unknown"))
        )
        self.assertFalse(result["valid_report"])
        self.assertFalse(result["no_reported_blockers"])

    def test_inferred_pass_on_a_runtime_criterion_is_an_error(self) -> None:
        for criterion in ("2.1.1 Keyboard", "2.4.7 Focus Visible", "1.4.10 Reflow", "1.4.4 Resize Text",
                          "4.1.3 Status Messages", "2.3.3 Animation from Interactions"):
            with self.subTest(criterion=criterion):
                result = ACCESS_VALIDATOR.validate(access_report(access_check(criterion, "pass", "inferred")))
                self.assertFalse(result["valid_report"])
                self.assertTrue(
                    any("observed or measured" in error for error in result["errors"]),
                    msg=result["errors"],
                )

    def test_list_or_object_status_or_level_is_a_report_error(self) -> None:
        # GM3-1: status and level report a malformed value as an error instead
        # of crashing. The unnumbered criterion reaches the level-based warning.
        cases = []
        for value in ([], {}, ["pass"], {"level": "AA"}):
            for criterion in ("1.4.3 Contrast (Minimum)", "Focus Visible"):
                for field in ("status", "level"):
                    check = access_check(criterion, "pass", "observed")
                    check[field] = value
                    cases.append((f"checks[0].{field}", criterion, value, access_report(check)))
            report = access_report(access_check("1.4.3 Contrast (Minimum)", "pass", "measured"))
            report["target"]["level"] = value
            cases.append(("target.level", "target", value, report))
        for label, criterion, value, report in cases:
            with self.subTest(field=label, criterion=criterion, value=value):
                completed = run_script(self.script, report)
                self.assertNotIn("Traceback", completed.stderr)
                self.assertEqual(completed.returncode, 1, msg=completed.stderr)
                result = json.loads(completed.stdout)
                self.assertFalse(result["valid_report"])
                self.assertTrue(
                    any(e.startswith(label) and "must be one of" in e for e in result["errors"]),
                    msg=result["errors"],
                )

    def test_any_runtime_number_in_the_criterion_rejects_an_inferred_pass(self) -> None:
        # GM3-5: the validator is as strict as the schema, which matches a
        # runtime number anywhere in the criterion text.
        for criterion in ("1.4.3 Contrast (see 1.4.10)", "1.4.1 Use of Color and 2.4.7 Focus Visible"):
            with self.subTest(criterion=criterion):
                completed = run_script(self.script, access_report(access_check(criterion, "pass", "inferred")))
                self.assertEqual(completed.returncode, 1, msg=completed.stdout)
                result = json.loads(completed.stdout)
                self.assertFalse(result["valid_report"])
                self.assertTrue(
                    any("observed or measured" in error for error in result["errors"]),
                    msg=result["errors"],
                )
        # Coverage still reads the leading number.
        result = ACCESS_VALIDATOR.validate(
            access_report(access_check("1.4.3 Contrast (see 1.4.10)", "pass", "measured"))
        )
        self.assertTrue(result["valid_report"], msg=result["errors"])
        self.assertEqual(result["coverage"]["criteria_checked"], ["1.4.3"])
        # A runtime number in the text does not reject an observed pass or an
        # inferred failure.
        for status, state in (("pass", "observed"), ("fail", "inferred")):
            result = ACCESS_VALIDATOR.validate(
                access_report(access_check("1.4.3 Contrast (see 1.4.10)", status, state))
            )
            self.assertTrue(result["valid_report"], msg=result["errors"])

    def test_criterion_number_is_found_after_a_prefix(self) -> None:
        for criterion in ("SC 2.4.7 Focus Visible", "WCAG 2.2 2.1.1 Keyboard"):
            with self.subTest(criterion=criterion):
                result = ACCESS_VALIDATOR.validate(access_report(access_check(criterion, "pass", "inferred")))
                self.assertFalse(result["valid_report"], msg=result)

    def test_unnumbered_wcag_criterion_warns(self) -> None:
        result = ACCESS_VALIDATOR.validate(access_report(access_check("Focus Visible", "pass", "observed")))
        self.assertTrue(any("names no WCAG number" in w for w in result["warnings"]), msg=result["warnings"])
        project = access_check("Reduced motion guardrail", "pass", "observed", level="project")
        result = ACCESS_VALIDATOR.validate(access_report(project))
        self.assertFalse(any("names no WCAG number" in w for w in result["warnings"]))

    def test_unnumbered_inferred_pass_warns_at_any_level(self) -> None:
        for level in ("project", "AA"):
            with self.subTest(level=level):
                check = access_check("Reduced-motion behavior", "pass", "inferred", level=level)
                result = ACCESS_VALIDATOR.validate(access_report(check))
                self.assertTrue(
                    any("passes on inferred evidence" in w for w in result["warnings"]),
                    msg=result["warnings"],
                )
        # Observed evidence on an unnumbered project guardrail stays silent.
        check = access_check("Reduced-motion behavior", "pass", "observed", level="project")
        result = ACCESS_VALIDATOR.validate(access_report(check))
        self.assertFalse(any("inferred" in w for w in result["warnings"]), msg=result["warnings"])

    def test_numbered_project_guardrail_gets_the_runtime_rule(self) -> None:
        check = access_check("2.3.3 Animation from Interactions", "pass", "inferred", level="project")
        result = ACCESS_VALIDATOR.validate(access_report(check))
        self.assertFalse(result["valid_report"])
        self.assertTrue(any("observed or measured" in e for e in result["errors"]), msg=result["errors"])

    def test_required_not_applicable_check_warns(self) -> None:
        check = access_check(
            "2.5.7 Dragging Movements", "not-applicable", "observed",
            evidence="The form has no drag interaction.",
        )
        result = ACCESS_VALIDATOR.validate(access_report(check))
        self.assertTrue(any("required check is marked not-applicable" in w for w in result["warnings"]),
                        msg=result["warnings"])
        check["required"] = False
        result = ACCESS_VALIDATOR.validate(access_report(check))
        self.assertFalse(any("required check is marked not-applicable" in w for w in result["warnings"]),
                         msg=result["warnings"])
        self.assertIn("2.5.7", result["coverage"]["criteria_checked"])

    def test_language_of_page_is_a_baseline_criterion(self) -> None:
        self.assertEqual(ACCESS_VALIDATOR.BASELINE_CRITERIA["3.1.1"], "Language of Page")
        result = ACCESS_VALIDATOR.validate(access_report(access_check("1.4.3 Contrast (Minimum)", "pass", "measured")))
        self.assertIn("3.1.1", result["coverage"]["baseline_not_checked"])
        baseline = flat(section(read(ACCESS / "SKILL.md"), "## Baseline checks"))
        self.assertIn("page language", baseline)

    def test_page_language_voice_applies_to_every_language(self) -> None:
        # GM3-4: voice choice is not specific to ko and ja; Han glyph forms are.
        baseline = flat(section(read(ACCESS / "SKILL.md"), "## Baseline checks"))
        self.assertIn(
            "page language, which screen readers use to choose a voice and which `ko` and "
            "`ja` content also needs for Han glyph forms;",
            baseline,
        )
        self.assertNotIn("for screen-reader voices", baseline)
        checklist = read(ACCESS / "references" / "wcag-checklist.md")
        language = flat(checklist.split("### 3.1.1 Language of Page — A", 1)[1].split("\n### ", 1)[0])
        self.assertIn("Screen readers use the page language to choose a voice", language)
        self.assertIn("For `ko` and `ja` content", language)
        cjk = language.split("For `ko` and `ja` content", 1)[1]
        self.assertIn("glyph forms", cjk)
        self.assertNotIn("voice", cjk)

    def test_inferred_pass_on_a_static_criterion_is_allowed(self) -> None:
        result = ACCESS_VALIDATOR.validate(
            access_report(access_check("1.4.1 Use of Color", "pass", "inferred"))
        )
        self.assertTrue(result["valid_report"], msg=result["errors"])
        self.assertTrue(result["no_reported_blockers"], msg=result["blockers"])

    def test_measured_pass_clears_and_reports_coverage(self) -> None:
        completed = run_script(
            self.script, access_report(access_check("1.4.3 Contrast (Minimum)", "pass", "measured"))
        )
        self.assertEqual(completed.returncode, 0, msg=completed.stdout)
        result = json.loads(completed.stdout)
        self.assertTrue(result["no_reported_blockers"])
        coverage = result["coverage"]
        self.assertEqual(coverage["criteria_checked"], ["1.4.3"])
        self.assertIn("2.1.1", coverage["baseline_not_checked"])
        self.assertNotIn("1.4.3", coverage["baseline_not_checked"])
        self.assertTrue(any("baseline criteria not checked" in w for w in result["warnings"]))

    def test_unknown_check_is_not_counted_as_checked(self) -> None:
        result = ACCESS_VALIDATOR.validate(
            access_report(access_check("4.1.3 Status Messages", "unknown", "unknown", required=False))
        )
        self.assertNotIn("4.1.3", result["coverage"]["criteria_checked"])
        self.assertIn("4.1.3", result["coverage"]["baseline_not_checked"])

    def test_unmatched_accepted_risk_warns(self) -> None:
        result = ACCESS_VALIDATOR.validate(
            access_report(
                access_check("1.4.3 Contrast (Minimum)", "pass", "measured"),
                risks=["focus-visible:unknown"],
            )
        )
        self.assertTrue(any("focus-visible:unknown" in w for w in result["warnings"]), msg=result["warnings"])

    def test_example_keeps_two_blockers_and_uses_evidence_states(self) -> None:
        example = load_json(ACCESS / "assets" / "accessibility-report-example.json")
        for check in example["checks"]:
            self.assertIn(check["evidence_state"], EVIDENCE_STATES)
        result = ACCESS_VALIDATOR.validate(example)
        self.assertTrue(result["valid_report"], msg=result["errors"])
        self.assertFalse(result["no_reported_blockers"])
        self.assertEqual(len(result["blockers"]), 2)

    def test_baseline_criteria_appear_in_the_checklist(self) -> None:
        checklist = read(ACCESS / "references" / "wcag-checklist.md")
        for number in ACCESS_VALIDATOR.BASELINE_CRITERIA:
            self.assertIn(f"### {number} ", checklist)
        # 1.4.13 is a runtime criterion outside the baseline list.
        self.assertEqual(set(ACCESS_VALIDATOR.RUNTIME_CRITERIA) - set(ACCESS_VALIDATOR.BASELINE_CRITERIA), {"1.4.13"})


class AccessibilityGuidanceTests(unittest.TestCase):
    def test_schema_and_skill_define_evidence_state(self) -> None:
        schema = load_json(ACCESS / "assets" / "accessibility-report.schema.json")
        item = schema["properties"]["checks"]["items"]
        self.assertEqual(item["properties"]["evidence_state"]["enum"], EVIDENCE_STATES)
        self.assertNotIn("evidence_state", item["required"])
        skill = flat(read(ACCESS / "SKILL.md"))
        self.assertIn("`no_reported_blockers`", skill)
        self.assertNotIn("release-ready", skill)
        self.assertIn("never a measurement of the product", skill)

    def test_schema_encodes_the_runtime_rule(self) -> None:
        schema = load_json(ACCESS / "assets" / "accessibility-report.schema.json")
        rules = schema["properties"]["checks"]["items"]["allOf"]
        rule = next(r for r in rules if "criterion" in r["if"]["properties"])
        self.assertEqual(rule["if"]["properties"]["status"], {"const": "pass"})
        self.assertEqual(rule["then"]["properties"]["evidence_state"], {"enum": ["observed", "measured"]})
        self.assertNotIn("required", rule["then"])
        pattern = re.compile(rule["if"]["properties"]["criterion"]["pattern"])
        checklist = read(ACCESS / "references" / "wcag-checklist.md")
        criteria = [line[4:].rsplit(" — ", 1)[0] for line in checklist.splitlines() if re.match(r"### \d", line)]
        criteria += ["SC 2.4.7 Focus Visible", "WCAG 2.2 2.1.1 Keyboard", "1.4.1 Use of Color", "Focus Visible"]
        self.assertTrue(set(ACCESS_VALIDATOR.RUNTIME_CRITERIA) <= {c.split(" ", 1)[0] for c in criteria})
        for criterion in criteria:
            with self.subTest(criterion=criterion):
                expected = ACCESS_VALIDATOR.criterion_number(criterion) in ACCESS_VALIDATOR.RUNTIME_CRITERIA
                self.assertEqual(bool(pattern.search(criterion)), expected)
        # GM3-5: the validator's runtime rule agrees with the schema pattern on
        # every probe, including runtime numbers that do not lead the text.
        probes = criteria + [
            "1.4.3 Contrast (see 1.4.10)",
            "1.4.1 Use of Color and 2.4.7 Focus Visible",
            "2.4.7.1 Focus indicator",
            "12.1.1 Not a criterion",
            "2.1.10 Not a criterion",
            "1.4.100 Not a criterion",
            "Reflow (1.4.10)",
            "4.1.3",
        ]
        for criterion in probes:
            with self.subTest(probe=criterion):
                self.assertEqual(
                    bool(pattern.search(criterion)),
                    bool(ACCESS_VALIDATOR.runtime_numbers(criterion)),
                )
        self.assertEqual(ACCESS_VALIDATOR.runtime_numbers("1.4.3 Contrast (see 1.4.10)"), ["1.4.10"])
        self.assertIn("anywhere in the criterion text", rule["description"])

    def test_scoped_requests_leave_unchecked_criteria_out(self) -> None:
        skill = flat(read(ACCESS / "SKILL.md"))
        self.assertIn(
            "check those criteria alone, name the others as not checked, and never mark a criterion "
            "not applicable because it was outside the request.",
            skill,
        )
        report = flat(read(ACCESS / "references" / "structured-report.md"))
        self.assertIn("leave the other criteria out so `coverage` lists them as not checked", report)

    def test_reduced_motion_guardrail_is_numbered(self) -> None:
        motion = flat(section(read(ACCESS / "SKILL.md"), "## Contrast and motion"))
        self.assertIn("`2.3.3 Animation from Interactions`", motion)
        self.assertIn("level `project`", motion)
        schema = load_json(ACCESS / "assets" / "accessibility-report.schema.json")
        criterion = schema["properties"]["checks"]["items"]["properties"]["criterion"]["description"]
        self.assertIn("2.3.3", criterion)

    def test_opener_is_requirement_by_requirement(self) -> None:
        skill = read(ACCESS / "SKILL.md")
        opener = flat(skill.split("# Check Accessibility", 1)[1].split("\n## ", 1)[0])
        self.assertNotIn("reducing visual and structural excess", opener)
        self.assertIn("requirement by requirement", opener)

    def test_report_template_exists_and_is_linked(self) -> None:
        template = flat(read(ACCESS / "assets" / "report-template.md"))
        for column in ("Criterion and level", "Required", "Status", "Evidence state", "Evidence",
                       "Impact", "Fix", "Verification"):
            self.assertIn(f"| {column} ", template)
        self.assertIn("## Coverage", template)
        self.assertIn("Baseline criteria not checked", template)
        self.assertIn("neither release readiness nor WCAG conformance", template)
        workflow = flat(section(read(ACCESS / "SKILL.md"), "## Workflow"))
        self.assertIn("[assets/report-template.md](assets/report-template.md) for a written report", workflow)

    def test_consistent_identification_is_not_identical(self) -> None:
        checklist = flat(read(ACCESS / "references" / "wcag-checklist.md"))
        self.assertIn(
            "Components with the same function are identified consistently across pages, in their "
            "labels, icons, and accessible names.",
            checklist,
        )
        self.assertNotIn("with the same label, icon, and accessible name", checklist)

    def test_checklist_adds_the_missing_criteria(self) -> None:
        checklist = read(ACCESS / "references" / "wcag-checklist.md")
        for heading in (
            "### 1.4.4 Resize Text — AA",
            "### 1.4.13 Content on Hover or Focus — AA",
            "### 2.4.2 Page Titled — A",
            "### 2.5.1 Pointer Gestures — A",
            "### 2.5.2 Pointer Cancellation — A",
            "### 3.1.1 Language of Page — A",
            "### 3.1.2 Language of Parts — AA",
            "### 3.2.3 Consistent Navigation — AA",
            "### 3.2.4 Consistent Identification — AA",
            "### 3.2.6 Consistent Help — A",
            "### 3.3.7 Redundant Entry — A",
            "### 3.3.8 Accessible Authentication Minimum — AA",
        ):
            self.assertIn(heading, checklist)
        self.assertNotIn("### 3.2 Consistency", checklist)
        self.assertIn("not the complete standard", checklist)
        # Every criterion heading keeps the "number name — level" format.
        for line in checklist.splitlines():
            if re.match(r"### \d", line):
                self.assertRegex(line, r"^### \d\.\d+\.\d+ .+ — (A|AA|AAA)$")

    def test_description_is_requirement_by_requirement(self) -> None:
        text = description(ACCESS)
        self.assertNotIn("especially after simplification or redesign", text)
        self.assertIn("requirement by requirement", text)
        self.assertLessEqual(len(text), 1024)

    def test_triggers_cover_contrast_keyboard_and_change_verification(self) -> None:
        queries = triggers(ACCESS)
        for language in ("en", "ko", "ja"):
            self.assertTrue(queries[f"{language}-positive-3"]["should_trigger"])
            self.assertTrue(queries[f"{language}-positive-4"]["should_trigger"])
            self.assertFalse(queries[f"{language}-negative-3"]["should_trigger"])
        self.assertEqual(
            queries["ko-negative-3"]["query"],
            "리디자인 후에도 예전 버전의 작업 흐름이랑 확장성, 출처 표기가 그대로 유지됐는지 검증해 줘.",
        )


# ---------------------------------------------------------------------------
# audit-design
# ---------------------------------------------------------------------------


class AuditScoringTests(unittest.TestCase):
    script = AUDIT / "scripts" / "score_audit.py"

    def example(self) -> dict:
        return load_json(AUDIT / "assets" / "audit-example.json")

    def test_unknown_items_cap_a_measured_category(self) -> None:
        document = self.example()
        accessibility = document["categories"]["accessibility"]
        accessibility.update(
            {
                "score": 10,
                "evidence_state": "measured",
                "evidence": "Contrast was measured; keyboard behavior is unknown.",
                "unknown_items": ["keyboard operation"],
            }
        )
        completed = run_script(self.script, document)
        self.assertEqual(completed.returncode, 2, msg=completed.stdout)
        self.assertIn("unknown_items", completed.stderr)

    def test_unknown_items_within_the_cap_are_accepted(self) -> None:
        document = self.example()
        accessibility = document["categories"]["accessibility"]
        accessibility.update({"score": 5, "evidence_state": "measured", "unknown_items": ["keyboard operation"]})
        completed = run_script(self.script, document)
        self.assertEqual(completed.returncode, 0, msg=completed.stderr)
        result = json.loads(completed.stdout)
        self.assertEqual(result["categories"]["accessibility"]["unknown_items"], ["keyboard operation"])

    def test_unknown_items_must_be_strings(self) -> None:
        document = self.example()
        document["categories"]["accessibility"]["unknown_items"] = "keyboard"
        completed = run_script(self.script, document)
        self.assertEqual(completed.returncode, 2)

    def test_malformed_evidence_state_is_reported_not_raised(self) -> None:
        for value in (["measured"], {"state": "measured"}):
            with self.subTest(value=value):
                document = self.example()
                document["categories"]["accessibility"]["evidence_state"] = value
                completed = run_script(self.script, document)
                self.assertEqual(completed.returncode, 2)
                self.assertNotIn("Traceback", completed.stderr)

    def test_example_follows_the_weakest_item_rule_and_scores_50_5(self) -> None:
        document = self.example()
        self.assertIn("mobile layout", document["artifact"]["not_inspected"])
        # Responsive order and responsive spacing need the mobile layout, which
        # was not inspected; the visual system includes motion, which was not
        # supplied, and an identity anchor, which no brief or brand guide could
        # trace. Each category lists the gap and sits at the cap.
        for name, item, gap in (
            ("task_structure", "responsive order", "mobile layout"),
            ("typography_spacing_alignment", "responsive spacing", "mobile layout"),
            ("visual_entropy", "motion", "motion behavior was not supplied"),
            ("visual_entropy", "identity anchor", "no brand guide or brief"),
        ):
            category = document["categories"][name]
            self.assertEqual(category["score"], category["max"] / 2, msg=name)
            self.assertTrue(
                any(entry.startswith(item) and gap in entry for entry in category["unknown_items"]),
                msg=category,
            )
        self.assertEqual(
            document["categories"]["visual_entropy"]["unknown_items"],
            [
                "motion, because motion behavior was not supplied",
                "identity anchor, because no brand guide or brief was supplied",
            ],
        )
        self.assertEqual(document["categories"]["motion_interaction"]["evidence_state"], "unknown")
        # The surface and CTA counts were read by eye from a screenshot, not
        # produced by a check, so they are observed rather than measured.
        self.assertEqual(document["categories"]["visual_entropy"]["evidence_state"], "observed")
        completed = run_script(self.script, document)
        self.assertEqual(completed.returncode, 0, msg=completed.stderr)
        result = json.loads(completed.stdout)
        self.assertEqual(result["quality_score"], 50.5)
        self.assertEqual(result["slop_risk_score"], 49.5)
        self.assertEqual(result["verdict"], "redesign")

    def test_scorer_accepts_a_minimal_document(self) -> None:
        document = self.example()
        minimal = {"categories": copy.deepcopy(document["categories"]), "hard_failures": []}
        completed = run_script(self.script, minimal)
        self.assertEqual(completed.returncode, 0, msg=completed.stderr)


class AuditSchemaAndExampleTests(unittest.TestCase):
    def setUp(self) -> None:
        self.schema = load_json(AUDIT / "assets" / "audit.schema.json")
        self.example = load_json(AUDIT / "assets" / "audit-example.json")

    def test_hard_failures_need_direct_evidence(self) -> None:
        enum = self.schema["properties"]["hard_failures"]["items"]["properties"]["evidence_state"]["enum"]
        self.assertEqual(enum, ["observed", "measured"])

    def test_categories_and_findings_have_item_schemas(self) -> None:
        categories = self.schema["properties"]["categories"]
        self.assertFalse(categories["additionalProperties"])
        self.assertEqual(set(categories["properties"]), set(categories["required"]))
        category = self.schema["$defs"]["category"]
        self.assertEqual(category["properties"]["evidence_state"]["enum"], EVIDENCE_STATES)
        self.assertIn("unknown_items", category["properties"])
        finding = self.schema["properties"]["findings"]["items"]
        for field in ("evidence_state", "location", "signal", "impact"):
            self.assertIn(field, finding["required"])
        # New fields stay optional so earlier audits remain valid.
        for field in ("smallest_change", "verification", "confidence"):
            self.assertIn(field, finding["properties"])
            self.assertNotIn(field, finding["required"])

    def test_example_finding_matches_the_template(self) -> None:
        finding = self.example["findings"][0]
        for field in self.schema["properties"]["findings"]["items"]["properties"]:
            self.assertIn(field, finding)
        self.assertNotIn("change", finding)
        template = read(AUDIT / "assets" / "report-template.md")
        self.assertIn("Smallest change", template)
        self.assertIn("Confidence", template)


class AuditGuidanceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.skill = read(AUDIT / "SKILL.md")

    def test_default_is_unscored(self) -> None:
        text = flat(self.skill)
        self.assertIn("The default is an unscored diagnosis", text)
        completion = flat(section(self.skill, "## Completion"))
        self.assertIn("only when the user asked for scores", completion)

    def test_rubric_uses_the_weakest_required_item(self) -> None:
        rubric = flat(read(AUDIT / "references" / "rubric.md"))
        self.assertIn("weakest required item", rubric)
        self.assertIn("`unknown_items`", rubric)

    def test_routing_is_guarded(self) -> None:
        recommendations = flat(section(self.skill, "## Recommendation format"))
        self.assertIn("when that skill is installed", recommendations)
        self.assertIn("follow-up", recommendations)

    def test_evals_ask_for_scores_when_they_expect_them(self) -> None:
        cases = evals(AUDIT)
        self.assertIn("score", cases["screenshot-only"]["prompt"].lower())
        self.assertIn("score", cases["before-after"]["prompt"].lower())
        self.assertNotIn("whether the simplification actually improved", cases["before-after"]["prompt"])
        self.assertNotIn("score", cases["generic-default-catalog"]["prompt"].lower())
        quick = cases["quick-pass-no-score"]
        self.assertTrue(any("verdict" in a for a in quick["assertions"]))

    def test_triggers_cover_quick_read_and_redesign(self) -> None:
        queries = triggers(AUDIT)
        for language in ("en", "ko", "ja"):
            self.assertTrue(queries[f"{language}-positive-3"]["should_trigger"])
            self.assertFalse(queries[f"{language}-negative-6"]["should_trigger"])
            # The verify-a-change near miss stays negative here.
            self.assertFalse(queries[f"{language}-negative-5"]["should_trigger"])


# ---------------------------------------------------------------------------
# Shared description shape
# ---------------------------------------------------------------------------


class DescriptionShapeTests(unittest.TestCase):
    def test_descriptions_keep_the_tested_shape(self) -> None:
        for skill_dir in (VERIFY, ACCESS, AUDIT):
            text = description(skill_dir)
            with self.subTest(skill=skill_dir.name):
                self.assertTrue(text.split(" ", 1)[0].endswith("s"))
                self.assertIn(" Use ", text)
                self.assertIn(" Not ", text)
                self.assertNotIn(": ", text)
                self.assertNotIn(" #", text)
                self.assertLessEqual(len(text), 1024)


if __name__ == "__main__":
    unittest.main()
