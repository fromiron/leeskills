#!/usr/bin/env python3
"""Gates for review-components and review-motion reports and guidance."""

from __future__ import annotations

import importlib.util
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
COMPONENTS = ROOT / "skills" / "review-components"
MOTION = ROOT / "skills" / "review-motion"


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"unable to load {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


CONTRACT_SCRIPT = COMPONENTS / "scripts" / "validate_component_contract.py"
GOVERNANCE_SCRIPT = COMPONENTS / "scripts" / "validate_interaction_governance.py"
MOTION_SCRIPT = MOTION / "scripts" / "validate_motion_inventory.py"
CONTRACT = load_module(CONTRACT_SCRIPT, "component_contract_gates")
GOVERNANCE = load_module(GOVERNANCE_SCRIPT, "interaction_governance_gates")
MOTION_VALIDATOR = load_module(MOTION_SCRIPT, "motion_inventory_gates")


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def load_json(path: Path):
    return json.loads(read(path))


def flat(text: str) -> str:
    return " ".join(text.split())


def section(text: str, heading: str) -> str:
    return text.split(heading, 1)[1].split("\n## ", 1)[0]


def run_cli(script: Path, document: dict) -> tuple[int, dict]:
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "report.json"
        path.write_text(json.dumps(document), encoding="utf-8")
        completed = subprocess.run(
            [sys.executable, str(script), str(path)],
            cwd=ROOT,
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        )
    return completed.returncode, json.loads(completed.stdout)


def run_cli_raw(script: Path, document: dict) -> subprocess.CompletedProcess[str]:
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "report.json"
        path.write_text(json.dumps(document), encoding="utf-8")
        return subprocess.run(
            [sys.executable, str(script), str(path)],
            cwd=ROOT,
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        )


def clean_contract() -> dict:
    """A small component contract with no declared blocker."""
    return {
        "component": "Save draft button",
        "purpose": "Save the current draft without leaving the editor.",
        "primary_user_task": "Keep work in progress.",
        "source_of_truth": {
            "surface": "code",
            "location": "packages/ui/SaveDraft.tsx",
            "owner": "Editor team",
            "change_process": "Pull request reviewed by the editor team.",
        },
        "evidence": [],
        "anatomy": [
            {
                "name": "label",
                "requirement": "required",
                "role": "Names the action.",
                "evidence_state": "observed",
            }
        ],
        "variants": [],
        "states": [
            {
                "name": "default",
                "applicable": True,
                "status": "pass",
                "visual": "Secondary action treatment.",
                "behavior": "Saves once per activation.",
                "accessibility": "Native button named by its label.",
                "evidence_state": "observed",
            }
        ],
        "responsive_behavior": [],
        "content_rules": [],
        "accessibility": [
            {
                "check": "accessible-name-role-value",
                "required": True,
                "status": "pass",
                "evidence_state": "observed",
                "evidence": "The source renders a native button with a text label.",
            }
        ],
        "token_mappings": [],
        "parity": [
            {
                "surface": "code",
                "required": True,
                "status": "aligned",
                "evidence": "Source matches the documented contract.",
                "evidence_state": "observed",
            }
        ],
        "exceptions": [],
        "findings": [],
        "accepted_risks": [],
        "unknowns": [],
    }


def anchor_finding() -> dict:
    return {
        "severity": "medium",
        "location": "evals/fixtures/shifting-dialog.html:40 #filters",
        "problem": "The dialog is centered with top: 50% and a -50% translate, so the tab row moves with every panel height change.",
        "impact": "A repeated click on the tab row can land on a different tab.",
        "smallest_change": "Pin the top edge with top: max(1rem, 12dvh) and translate: -50% 0.",
        "verification": "Read the active tab's getBoundingClientRect() before and after each switch.",
        "owner": "Orders team",
        "evidence_state": "inferred",
        "confidence": "high",
    }


def findings_only_governance() -> dict:
    return {
        "artifact": "Filter orders dialog",
        "decision_context": "Switch between filter tabs without the tab row moving.",
        "evidence": [],
        "affordance_mappings": [],
        "action_groups": [],
        "action_visibility": [],
        "grouping_decisions": [],
        "system_lifecycle": {
            "applicable": False,
            "system_scope": "",
            "governance_model": "not-applicable",
            "authoritative_surfaces": [],
            "contribution_process": "",
            "decision_process": "",
            "versioning_and_changelog": "",
            "roadmap": "",
            "adoption_strategy": "",
            "legacy_mapping": "",
            "coexistence_rules": "",
            "deprecation_gate": "",
            "owners": [],
            "required": False,
            "status": "not-applicable",
            "evidence_state": "observed",
            "evidence": "No shared-system migration is in scope.",
        },
        "findings": [anchor_finding()],
        "accepted_risks": [],
        "unknowns": [],
    }


def clean_governance() -> dict:
    payload = findings_only_governance()
    payload["findings"] = []
    payload["action_groups"] = [
        {
            "id": "filter-actions",
            "location": "Filter orders dialog footer",
            "user_decision": "Apply or discard the chosen filters.",
            "primary_actions": ["Apply"],
            "secondary_actions": ["Cancel"],
            "destructive_actions": [],
            "priority_exception_reason": "",
            "reading_and_focus_order": "Tabs, panel fields, Cancel, Apply.",
            "required": True,
            "status": "pass",
            "evidence_state": "observed",
            "evidence": "One filled Apply action follows a quieter Cancel action.",
        }
    ]
    return payload


def motion_pattern(**overrides) -> dict:
    pattern = {
        "id": "pattern",
        "trigger": "form submit",
        "purpose": "Confirm that changes were saved",
        "essential": False,
        "decision": "reduce",
        "information_conveyed": True,
        "static_equivalent": True,
        "reduced_motion_behavior": "Show the status text immediately without travel.",
        "evidence_state": "observed",
    }
    pattern.update(overrides)
    return pattern


def inventory(*patterns: dict) -> dict:
    return {"artifact": "Example page", "patterns": list(patterns), "unknowns": []}


class ComponentContractPassRuleTests(unittest.TestCase):
    def test_clean_contract_is_release_ready(self) -> None:
        result = CONTRACT.validate(clean_contract())
        self.assertTrue(result["valid"], msg=result["errors"])
        self.assertTrue(result["mechanical_release_ready"], msg=result["blockers"])

    def test_pass_on_unknown_evidence_is_an_error_for_any_check(self) -> None:
        cases = {
            "accessibility": lambda c: c["accessibility"][0].update(evidence_state="unknown"),
            "states": lambda c: c["states"][0].update(evidence_state="unknown"),
            "variants": lambda c: c["variants"].append(
                {
                    "name": "secondary",
                    "purpose": "Lower-priority action.",
                    "required": True,
                    "status": "pass",
                    "evidence_state": "unknown",
                }
            ),
            "content_rules": lambda c: c["content_rules"].append(
                {
                    "rule": "Keep the label to two words.",
                    "reason": "The toolbar has room for two words.",
                    "required": True,
                    "status": "pass",
                    "evidence_state": "unknown",
                }
            ),
        }
        for field, mutate in cases.items():
            with self.subTest(field=field):
                contract = clean_contract()
                mutate(contract)
                result = CONTRACT.validate(contract)
                self.assertFalse(result["valid"])
                self.assertFalse(result["mechanical_release_ready"])
                self.assertTrue(
                    any(field in error and "unknown" in error for error in result["errors"]),
                    msg=result["errors"],
                )

    def test_runtime_pass_on_inferred_evidence_is_an_error(self) -> None:
        keyboard = {
            "check": "keyboard-focus",
            "required": True,
            "status": "pass",
            "evidence_state": "inferred",
            "evidence": "The CSS defines :focus-visible.",
        }
        reflow = {
            "condition": "320 CSS px container",
            "change": "The button fills the row.",
            "preserved_information": "Label and focus stay visible.",
            "required": True,
            "status": "pass",
            "evidence_state": "inferred",
        }
        focus_state = {
            "name": "focus-visible",
            "applicable": True,
            "status": "pass",
            "visual": "Two-pixel outline.",
            "behavior": "Keyboard focus lands on the button.",
            "accessibility": "Focus location is visible.",
            "evidence_state": "inferred",
        }
        reduced = dict(keyboard, check="Reduced motion")
        screen_reader = dict(keyboard, check="Screen reader announcement")
        cases = {
            "accessibility keyboard": lambda c: c["accessibility"].append(keyboard),
            "accessibility reduced motion": lambda c: c["accessibility"].append(reduced),
            "accessibility screen reader": lambda c: c["accessibility"].append(screen_reader),
            "responsive_behavior": lambda c: c["responsive_behavior"].append(reflow),
            "states focus": lambda c: c["states"].append(focus_state),
        }
        for label, mutate in cases.items():
            with self.subTest(case=label):
                contract = clean_contract()
                mutate(contract)
                result = CONTRACT.validate(contract)
                self.assertFalse(result["valid"], msg=result)
                self.assertTrue(
                    any("inferred" in error for error in result["errors"]),
                    msg=result["errors"],
                )
                for item in contract["accessibility"] + contract["responsive_behavior"] + contract["states"]:
                    item["evidence_state"] = "observed"
                self.assertTrue(CONTRACT.validate(contract)["valid"])

    def test_non_runtime_check_may_pass_on_inferred_evidence(self) -> None:
        contract = clean_contract()
        contract["content_rules"].append(
            {
                "rule": "Keep the label to two words.",
                "reason": "The toolbar has room for two words.",
                "required": True,
                "status": "pass",
                "evidence_state": "inferred",
            }
        )
        result = CONTRACT.validate(contract)
        self.assertTrue(result["valid"], msg=result["errors"])

    def test_control_anchor_pass_requires_measured_evidence(self) -> None:
        contract = clean_contract()
        contract["accessibility"].append(
            {
                "check": "control-anchor-stability",
                "required": True,
                "status": "pass",
                "evidence_state": "observed",
                "evidence": "The tabs looked still in a recording.",
            }
        )
        result = CONTRACT.validate(contract)
        self.assertFalse(result["valid"])
        self.assertTrue(any("measured" in error for error in result["errors"]))
        contract["accessibility"][-1]["evidence_state"] = "measured"
        self.assertTrue(CONTRACT.validate(contract)["valid"])

    def test_unrelated_anchor_words_do_not_require_measurement(self) -> None:
        contract = clean_contract()
        contract["accessibility"].append(
            {
                "check": "anchor-link-name",
                "required": True,
                "status": "pass",
                "evidence_state": "observed",
                "evidence": "Each in-page anchor link names its target section.",
            }
        )
        contract["states"].append(
            {
                "name": "anchored",
                "applicable": True,
                "status": "pass",
                "visual": "The popover sits below its trigger.",
                "behavior": "Opens below the trigger.",
                "accessibility": "aria-expanded is true.",
                "evidence_state": "observed",
            }
        )
        result = CONTRACT.validate(contract)
        self.assertTrue(result["valid"], msg=result["errors"])

    def test_exit_codes_separate_clean_blocked_and_invalid(self) -> None:
        code, result = run_cli(CONTRACT_SCRIPT, clean_contract())
        self.assertEqual(code, 0, msg=result)
        code, result = run_cli(
            CONTRACT_SCRIPT,
            load_json(COMPONENTS / "assets" / "component-contract-example.json"),
        )
        self.assertEqual(code, 1, msg=result)
        self.assertTrue(result["valid"], msg=result["errors"])
        self.assertTrue(result["blockers"])
        invalid = clean_contract()
        invalid["accessibility"][0]["evidence_state"] = "unknown"
        code, result = run_cli(CONTRACT_SCRIPT, invalid)
        self.assertEqual(code, 2, msg=result)


class SourceOfTruthTests(unittest.TestCase):
    def test_example_demonstrates_ownership_fields(self) -> None:
        example = load_json(COMPONENTS / "assets" / "component-contract-example.json")
        source = example["source_of_truth"]
        self.assertTrue(source["deprecation_path"].strip())
        self.assertTrue(source["review_trigger"].strip())
        self.assertGreaterEqual(len(source["authoritative_surfaces"]), 2)
        result = CONTRACT.validate(example)
        self.assertTrue(result["valid"], msg=result["errors"])
        self.assertFalse(any("source_of_truth" in w for w in result["warnings"]))

    def test_schema_declares_optional_ownership_fields(self) -> None:
        schema = load_json(COMPONENTS / "assets" / "component-contract.schema.json")
        source = schema["properties"]["source_of_truth"]
        for name in ("deprecation_path", "review_trigger", "authoritative_surfaces"):
            self.assertIn(name, source["properties"])
            self.assertNotIn(name, source["required"])

    def test_ownership_fields_are_type_checked_when_present(self) -> None:
        cases = {
            "deprecation_path": lambda s: s.update(deprecation_path=""),
            "review_trigger": lambda s: s.update(review_trigger=7),
            "authoritative_surfaces": lambda s: s.update(authoritative_surfaces="design"),
            "authoritative_surfaces[0].owner": lambda s: s.update(
                authoritative_surfaces=[
                    {"dimension": "Behavior", "surface": "code", "location": "src", "owner": ""}
                ]
            ),
            "authoritative_surfaces[0].surface": lambda s: s.update(
                authoritative_surfaces=[
                    {"dimension": "Behavior", "surface": "split", "location": "src", "owner": "Team"}
                ]
            ),
            "duplicates": lambda s: s.update(
                authoritative_surfaces=[
                    {"dimension": "Behavior", "surface": "code", "location": "src", "owner": "Team"},
                    {"dimension": "Behavior", "surface": "design", "location": "Figma", "owner": "Team"},
                ]
            ),
        }
        for label, mutate in cases.items():
            with self.subTest(case=label):
                contract = clean_contract()
                mutate(contract["source_of_truth"])
                result = CONTRACT.validate(contract)
                self.assertFalse(result["valid"], msg=label)
                self.assertTrue(
                    any("source_of_truth" in error for error in result["errors"]),
                    msg=result["errors"],
                )

    def test_split_without_per_dimension_owners_warns(self) -> None:
        contract = clean_contract()
        contract["source_of_truth"]["surface"] = "split"
        result = CONTRACT.validate(contract)
        self.assertTrue(result["valid"], msg=result["errors"])
        self.assertTrue(any("authoritative_surfaces" in w for w in result["warnings"]))


class InteractionGovernanceGateTests(unittest.TestCase):
    def test_findings_only_report_is_valid_but_not_release_ready(self) -> None:
        result = GOVERNANCE.validate(findings_only_governance())
        self.assertTrue(result["valid_report"], msg=result["errors"])
        self.assertFalse(result["mechanical_release_ready"])
        self.assertEqual(result["blockers"], ["coverage:findings-only"])
        self.assertTrue(result["warnings"])
        code, _ = run_cli(GOVERNANCE_SCRIPT, findings_only_governance())
        self.assertEqual(code, 1)

    def test_findings_need_a_location_and_evidence_state(self) -> None:
        for field, value in (("location", ""), ("evidence_state", "seen")):
            with self.subTest(field=field):
                payload = findings_only_governance()
                payload["findings"][0][field] = value
                result = GOVERNANCE.validate(payload)
                self.assertFalse(result["valid_report"])

    def test_empty_report_is_still_rejected(self) -> None:
        payload = findings_only_governance()
        payload["findings"] = []
        result = GOVERNANCE.validate(payload)
        self.assertFalse(result["valid_report"])
        code, _ = run_cli(GOVERNANCE_SCRIPT, payload)
        self.assertEqual(code, 2)

    def test_clean_report_exits_zero(self) -> None:
        code, result = run_cli(GOVERNANCE_SCRIPT, clean_governance())
        self.assertEqual(code, 0, msg=result)
        self.assertTrue(result["mechanical_release_ready"])

    def test_gate_pass_on_unknown_evidence_is_an_error(self) -> None:
        payload = clean_governance()
        payload["action_groups"][0]["evidence_state"] = "unknown"
        result = GOVERNANCE.validate(payload)
        self.assertFalse(result["valid_report"])
        self.assertFalse(result["mechanical_release_ready"])
        self.assertTrue(any("unknown" in error for error in result["errors"]))

    def test_inferred_pass_on_a_non_runtime_gate_stays_valid(self) -> None:
        example = load_json(COMPONENTS / "assets" / "interaction-governance-example.json")
        self.assertEqual(example["action_visibility"][1]["evidence_state"], "inferred")
        self.assertTrue(GOVERNANCE.validate(example)["valid_report"])

    def test_warnings_are_reported(self) -> None:
        payload = clean_governance()
        payload["action_groups"][0]["status"] = "not-applicable"
        payload["action_groups"][0]["evidence"] = ""
        result = GOVERNANCE.validate(payload)
        self.assertTrue(result["valid_report"], msg=result["errors"])
        self.assertTrue(any("not-applicable" in w for w in result["warnings"]))


class ComponentGuidanceTests(unittest.TestCase):
    def test_description_names_shifting_controls_and_neighbours(self) -> None:
        skill = read(COMPONENTS / "SKILL.md")
        description = next(
            line for line in skill.splitlines() if line.startswith("description: ")
        )
        self.assertIn("container or label resizes", description)
        self.assertIn("reduced-motion", description)
        self.assertIn("full accessibility audit", description)
        self.assertLessEqual(len(description) - len("description: "), 1024)

    def test_label_width_and_trim_rules_are_reachable(self) -> None:
        rules = read(COMPONENTS / "references" / "contract-rules.md")
        self.assertRegex(rules.split("\n## ", 1)[0], r"Read this file (?:only )?(?:when|for)")
        skill = flat(read(COMPONENTS / "SKILL.md"))
        self.assertIn("label changes width", skill)
        self.assertIn("`text-box-trim`", skill)

    def test_output_documents_exit_codes_and_optional_validation(self) -> None:
        skill = read(COMPONENTS / "SKILL.md")
        self.assertIn("](references/structured-report.md)", section(skill, "## Output"))
        exit_codes = flat(section(read(COMPONENTS / "references" / "structured-report.md"), "## Exit codes"))
        for phrase in ("exit 0", "1 when", "2 when"):
            self.assertIn(phrase, exit_codes)
        procedure = flat(section(skill, "## Procedure"))
        self.assertIn("no validator run", procedure)

    def test_mock_gate_is_recorded_by_the_reviewer(self) -> None:
        gates = flat(section(read(COMPONENTS / "SKILL.md"), "## Hard gates"))
        self.assertIn("mock", gates)
        self.assertIn("not detect", gates)
        report = flat(read(COMPONENTS / "references" / "structured-report.md"))
        self.assertIn("`drift` on the required parity surface that presents the mock", report)

    def test_sibling_skill_fallbacks(self) -> None:
        governance = flat(read(COMPONENTS / "references" / "interaction-governance.md"))
        self.assertIn("When `verify-changes` is not installed", governance)
        self.assertIn("coverage:findings-only", governance)
        skill = flat(read(COMPONENTS / "SKILL.md"))
        self.assertIn("When `map-flows` is not installed", skill)


class MotionInventoryGateTests(unittest.TestCase):
    def test_example_stays_valid_and_demonstrates_new_fields(self) -> None:
        example = load_json(MOTION / "assets" / "motion-inventory-example.json")
        result = MOTION_VALIDATOR.validate(example)
        self.assertTrue(result["valid"], msg=result)
        self.assertEqual(result["hard_failures"], [])
        keys = set().union(*(pattern.keys() for pattern in example["patterns"]))
        for name in ("evidence_state", "hijacks_scroll", "anchored_edge", "protected_control"):
            self.assertIn(name, keys)

    def test_essential_motion_without_equivalent_passes_with_a_reason(self) -> None:
        pattern = motion_pattern(
            trigger="play button in the timeline editor",
            purpose="Preview the animation being authored",
            essential=True,
            decision="keep",
            static_equivalent=False,
            essential_reason="The preview is the motion being edited; a still frame cannot show timing.",
            reduced_motion_behavior="Plays only when the author presses Play; never autoplays.",
        )
        result = MOTION_VALIDATOR.validate(inventory(pattern))
        self.assertTrue(result["valid"], msg=result)
        self.assertEqual(result["hard_failures"], [])

    def test_essential_motion_without_a_reason_still_fails(self) -> None:
        for reason in (None, "", "   "):
            with self.subTest(reason=reason):
                pattern = motion_pattern(
                    essential=True, decision="keep", static_equivalent=False
                )
                if reason is not None:
                    pattern["essential_reason"] = reason
                result = MOTION_VALIDATOR.validate(inventory(pattern))
                self.assertFalse(result["valid"])
                self.assertTrue(
                    any("essential_reason" in item for item in result["hard_failures"]),
                    msg=result,
                )

    def test_nonessential_information_only_in_motion_fails(self) -> None:
        pattern = motion_pattern(
            static_equivalent=False, essential_reason="Not a real exception."
        )
        result = MOTION_VALIDATOR.validate(inventory(pattern))
        self.assertTrue(
            any("only through motion" in item for item in result["hard_failures"])
        )

    def test_removing_essential_information_still_fails(self) -> None:
        pattern = motion_pattern(
            essential=True,
            decision="remove",
            static_equivalent=False,
            essential_reason="The trajectory is the information.",
        )
        result = MOTION_VALIDATOR.validate(inventory(pattern))
        self.assertTrue(
            any("removal would also remove information" in item for item in result["hard_failures"])
        )

    def test_placeholder_reduced_motion_behavior_is_rejected(self) -> None:
        for essential in (False, True):
            for value in ("unknown", "TBD", "", "  ", "Unknown."):
                with self.subTest(essential=essential, value=value):
                    pattern = motion_pattern(
                        essential=essential,
                        decision="keep",
                        reduced_motion_behavior=value,
                        essential_reason="The motion is the preview.",
                    )
                    result = MOTION_VALIDATOR.validate(inventory(pattern))
                    self.assertFalse(result["valid"], msg=result)

    def test_placeholder_error_points_to_unknowns(self) -> None:
        pattern = motion_pattern(decision="keep", reduced_motion_behavior="unknown")
        result = MOTION_VALIDATOR.validate(inventory(pattern))
        self.assertTrue(any("unknowns" in error for error in result["errors"]), msg=result)

    def test_removed_pattern_may_leave_reduced_motion_empty(self) -> None:
        pattern = motion_pattern(decision="remove", reduced_motion_behavior="")
        result = MOTION_VALIDATOR.validate(inventory(pattern))
        self.assertTrue(result["valid"], msg=result)

    def test_empty_inventory_warns_without_error(self) -> None:
        result = MOTION_VALIDATOR.validate(inventory())
        self.assertTrue(result["valid"], msg=result)
        self.assertEqual(result["errors"], [])
        self.assertTrue(any("static" in warning for warning in result["warnings"]))
        self.assertFalse(result["motion_gates_ready"])

    def test_declared_scroll_hijacking_cannot_be_retained(self) -> None:
        for decision, fails in (("keep", True), ("reduce", True), ("replace", False), ("remove", False)):
            with self.subTest(decision=decision):
                pattern = motion_pattern(
                    trigger="wheel",
                    purpose="Smooth wheel to full-screen slides",
                    decision=decision,
                    information_conveyed=False,
                    hijacks_scroll=True,
                )
                result = MOTION_VALIDATOR.validate(inventory(pattern))
                hijack = [item for item in result["hard_failures"] if "scroll hijacking" in item]
                self.assertEqual(bool(hijack), fails, msg=result)

    def test_hijacks_scroll_must_be_boolean(self) -> None:
        result = MOTION_VALIDATOR.validate(inventory(motion_pattern(hijacks_scroll="yes")))
        self.assertFalse(result["valid"])
        self.assertTrue(any("hijacks_scroll" in error for error in result["errors"]))

    def test_undeclared_wheel_pattern_warns(self) -> None:
        pattern = motion_pattern(
            trigger="wheel",
            purpose="Smooth wheel to full-screen slides",
            decision="keep",
            information_conveyed=False,
        )
        result = MOTION_VALIDATOR.validate(inventory(pattern))
        self.assertTrue(any("hijacks_scroll" in warning for warning in result["warnings"]), msg=result)

    def test_undeclared_possible_hijack_holds_readiness(self) -> None:
        pattern = motion_pattern(
            id="slides",
            trigger="wheel",
            purpose="Smooth wheel to full-screen slides",
            decision="keep",
            information_conveyed=False,
            evidence_state="observed",
        )
        result = MOTION_VALIDATOR.validate(inventory(pattern))
        self.assertTrue(result["valid"], msg=result)
        self.assertFalse(result["motion_gates_ready"])
        self.assertEqual(result["unverified_patterns"], ["slides"])
        pattern["hijacks_scroll"] = False
        result = MOTION_VALIDATOR.validate(inventory(pattern))
        self.assertTrue(result["motion_gates_ready"], msg=result)

    def test_named_scroll_hijacking_needs_the_field_in_three_languages(self) -> None:
        for purpose in (
            # A negated mention is not a hijack, and words alone cannot decide it.
            "Shows progress without scroll hijacking",
            "Scroll hijacking between chapters",
            "Scroll-jacking between chapters",
            "Scrolljacking between chapters",
            "Forced slide scroll between chapters",
            "섹션 사이 스크롤 하이재킹",
            "섹션 사이 스크롤재킹",
            "章ごとのスクロールジャック",
            "章ごとのスクロールハイジャック",
        ):
            for decision in ("keep", "reduce"):
                with self.subTest(purpose=purpose, decision=decision):
                    pattern = motion_pattern(
                        trigger="page load",
                        purpose=purpose,
                        decision=decision,
                        information_conveyed=False,
                    )
                    result = MOTION_VALIDATOR.validate(inventory(pattern))
                    self.assertFalse(result["valid"], msg=result)
                    self.assertEqual(result["hard_failures"], [], msg=result)
                    self.assertTrue(any("hijacks_scroll" in e for e in result["errors"]), msg=result)
                    code, _ = run_cli(MOTION_SCRIPT, inventory(pattern))
                    self.assertEqual(code, 2)
                    pattern["hijacks_scroll"] = True
                    self.assertTrue(MOTION_VALIDATOR.validate(inventory(pattern))["hard_failures"])
                    pattern["hijacks_scroll"] = False
                    cleared = MOTION_VALIDATOR.validate(inventory(pattern))
                    self.assertTrue(cleared["valid"], msg=cleared)
                    self.assertEqual(cleared["hard_failures"], [])

    def test_named_scroll_hijacking_may_be_replaced_or_removed(self) -> None:
        for decision in ("replace", "remove"):
            with self.subTest(decision=decision):
                pattern = motion_pattern(
                    purpose="Scroll hijacking between chapters",
                    decision=decision,
                    information_conveyed=False,
                )
                result = MOTION_VALIDATOR.validate(inventory(pattern))
                self.assertEqual(result["hard_failures"], [], msg=result)

    def test_input_and_suggestive_words_only_warn(self) -> None:
        for trigger, purpose in (
            ("scroll", "Fade the header while scrolling"),
            ("wheel", "Smooth wheel to full-screen slides"),
            ("page load", "Fullpage sections"),
            ("스크롤", "섹션 사이 강제 스크롤"),
            ("ホイール", "章ごとの強制スクロール"),
        ):
            with self.subTest(trigger=trigger, purpose=purpose):
                pattern = motion_pattern(
                    trigger=trigger,
                    purpose=purpose,
                    decision="keep",
                    information_conveyed=False,
                )
                result = MOTION_VALIDATOR.validate(inventory(pattern))
                self.assertTrue(result["valid"], msg=result)
                self.assertEqual(result["hard_failures"], [])
                self.assertTrue(
                    any("hijacks_scroll" in warning for warning in result["warnings"]),
                    msg=result,
                )

    def test_anchor_fields_are_type_checked(self) -> None:
        good = motion_pattern(anchored_edge="top", protected_control="Filter tabs")
        self.assertTrue(MOTION_VALIDATOR.validate(inventory(good))["valid"])
        for overrides in (
            {"anchored_edge": "center", "protected_control": "Filter tabs"},
            {"anchored_edge": "top", "protected_control": ""},
        ):
            with self.subTest(overrides=overrides):
                result = MOTION_VALIDATOR.validate(inventory(motion_pattern(**overrides)))
                self.assertFalse(result["valid"])
        half = MOTION_VALIDATOR.validate(inventory(motion_pattern(anchored_edge="bottom")))
        self.assertTrue(any("protected_control" in w for w in half["warnings"]))

    def test_readiness_needs_observed_or_measured_reduced_motion(self) -> None:
        for state, ready in (("observed", True), ("measured", True), ("inferred", False), ("unknown", False), (None, False)):
            with self.subTest(state=state):
                pattern = motion_pattern(id="save")
                if state is None:
                    pattern.pop("evidence_state")
                else:
                    pattern["evidence_state"] = state
                result = MOTION_VALIDATOR.validate(inventory(pattern))
                self.assertTrue(result["valid"], msg=result)
                self.assertEqual(result["motion_gates_ready"], ready)
                self.assertEqual(result["unverified_patterns"], [] if ready else ["save"])

    def test_evidence_state_is_type_checked(self) -> None:
        result = MOTION_VALIDATOR.validate(inventory(motion_pattern(evidence_state="seen")))
        self.assertFalse(result["valid"])

    def test_schema_declares_new_pattern_fields(self) -> None:
        schema = load_json(MOTION / "assets" / "motion-inventory.schema.json")
        item = schema["properties"]["patterns"]["items"]
        for name in (
            "essential_reason",
            "hijacks_scroll",
            "anchored_edge",
            "protected_control",
            "evidence_state",
        ):
            self.assertIn(name, item["properties"])
            self.assertNotIn(name, item["required"])
        self.assertEqual(
            item["properties"]["evidence_state"]["enum"],
            ["observed", "measured", "inferred", "unknown"],
        )


class MotionGuidanceTests(unittest.TestCase):
    def test_reduced_motion_reset_reveals_hidden_content(self) -> None:
        css = read(MOTION / "assets" / "reduced-motion.css")
        reduce = css.split("@media (prefers-reduced-motion: reduce)", 1)[1]
        rules = re.findall(r"([^{}]+)\{([^{}]*)\}", reduce)
        reveal = [body for selector, body in rules if ".scroll-reveal-placeholder" in selector]
        self.assertTrue(reveal)
        body = " ".join(reveal)
        self.assertIn("opacity: 1", body)
        self.assertIn("visibility: visible", body)
        for selector, body in rules:
            if ".decorative-motion" in selector or ".parallax-layer" in selector:
                self.assertNotIn("opacity", body)

    def test_hard_gates_cover_pause_stop_hide_and_flashing(self) -> None:
        gates = flat(section(read(MOTION / "SKILL.md"), "## Hard gates"))
        for phrase in (
            "2.2.2",
            "starts automatically",
            "more than five seconds",
            "in parallel with other content",
            "pause, stop, or hide",
            "2.3.1",
            "flash analysis",
            "check-accessibility",
            "`essential_reason`",
        ):
            self.assertIn(phrase, gates)
        rules = flat(read(MOTION / "references" / "motion-rules.md"))
        self.assertNotIn("may be required", rules)

    def test_new_trigger_queries_cover_near_misses_and_anchoring(self) -> None:
        queries = load_json(MOTION / "evals" / "trigger_queries.json")
        by_id = {item["id"]: item for item in queries}
        for language in ("en", "ko", "ja"):
            for number in (3, 4, 5):
                item = by_id[f"{language}-negative-{number}"]
                self.assertFalse(item["should_trigger"])
                self.assertEqual(item["language"], language)
            positive = by_id[f"{language}-positive-3"]
            self.assertTrue(positive["should_trigger"])
        self.assertIn("top edge", by_id["en-positive-3"]["query"])

    def test_output_eval_covers_the_anchoring_step(self) -> None:
        evals = {item["id"]: item for item in load_json(MOTION / "evals" / "evals.json")["evals"]}
        anchoring = evals["anchored-size-transition"]
        text = " ".join(anchoring["assertions"])
        self.assertIn("transform-origin", text)
        self.assertIn("scaling the whole", text)

    def test_skill_states_directory_evidence_and_fallbacks(self) -> None:
        skill = flat(read(MOTION / "SKILL.md"))
        self.assertIn("from the `review-motion` skill directory", skill)
        for state in ("`observed`", "`measured`", "`inferred`", "`unknown`"):
            self.assertIn(state, skill)
        rules = flat(read(MOTION / "references" / "motion-rules.md"))
        self.assertIn("When `review-components` is not installed", rules)
        self.assertIn("When `verify-changes` is not installed", rules)



RUNTIME_MESSAGE = (
    "a passing runtime-behavior check needs observed or measured evidence, not "
    "inferred. Test the behavior at runtime or mark the check as unknown"
)


def grouping_decision(**overrides) -> dict:
    record = {
        "location": "Filter orders dialog tabs and panel",
        "relationship": "Each tab owns the panel below it.",
        "current_cues": ["proximity", "container"],
        "recommended_cues": ["proximity", "alignment"],
        "container_justification": "",
        "required": True,
        "status": "pass",
        "evidence_state": "observed",
        "evidence": "Keyboard focus moves from the tabs into the panel in source order.",
    }
    record.update(overrides)
    return record


class GovernanceFocusOrderTests(unittest.TestCase):
    """CM-R1: action groups and grouping cover keyboard and reading order."""

    def test_inferred_pass_on_focus_order_gates_is_an_error(self) -> None:
        cases = {
            "action_groups": lambda p: p["action_groups"][0].update(
                evidence_state="inferred",
                evidence="Focus order inferred from the Figma layer order.",
            ),
            "grouping_decisions": lambda p: p["grouping_decisions"].append(
                grouping_decision(evidence_state="inferred")
            ),
        }
        for field, mutate in cases.items():
            with self.subTest(field=field):
                payload = clean_governance()
                mutate(payload)
                result = GOVERNANCE.validate(payload)
                self.assertFalse(result["valid_report"], msg=result)
                self.assertFalse(result["mechanical_release_ready"])
                self.assertTrue(
                    any(error.startswith(field) and RUNTIME_MESSAGE in error for error in result["errors"]),
                    msg=result["errors"],
                )
                code, _ = run_cli(GOVERNANCE_SCRIPT, payload)
                self.assertEqual(code, 2)

    def test_message_matches_the_contract_validator(self) -> None:
        contract = clean_contract()
        contract["accessibility"].append(
            {
                "check": "keyboard-focus",
                "required": True,
                "status": "pass",
                "evidence_state": "inferred",
                "evidence": "The CSS defines :focus-visible.",
            }
        )
        contract_errors = CONTRACT.validate(contract)["errors"]
        self.assertTrue(any(RUNTIME_MESSAGE in error for error in contract_errors), msg=contract_errors)

    def test_observed_or_measured_focus_order_pass_is_valid(self) -> None:
        for state in ("observed", "measured"):
            with self.subTest(state=state):
                payload = clean_governance()
                payload["action_groups"][0]["evidence_state"] = state
                payload["grouping_decisions"].append(grouping_decision(evidence_state=state))
                result = GOVERNANCE.validate(payload)
                self.assertTrue(result["valid_report"], msg=result["errors"])
                self.assertTrue(result["mechanical_release_ready"], msg=result["blockers"])

    def test_inferred_non_pass_on_focus_order_gates_stays_valid(self) -> None:
        payload = clean_governance()
        payload["action_groups"][0].update(status="unknown", evidence_state="inferred")
        result = GOVERNANCE.validate(payload)
        self.assertTrue(result["valid_report"], msg=result["errors"])
        self.assertIn("action-group:filter-actions:unknown", result["blockers"])

    def test_other_gates_may_still_pass_on_inferred_evidence(self) -> None:
        example = load_json(COMPONENTS / "assets" / "interaction-governance-example.json")
        for item in example["affordance_mappings"]:
            if item["status"] == "pass":
                item["evidence_state"] = "inferred"
        lifecycle = example["system_lifecycle"]
        lifecycle.update(
            applicable=True,
            governance_model="central",
            status="pass",
            evidence_state="inferred",
        )
        for name in (
            "system_scope", "contribution_process", "decision_process",
            "versioning_and_changelog", "adoption_strategy", "legacy_mapping",
            "coexistence_rules", "deprecation_gate",
        ):
            lifecycle[name] = lifecycle[name] or "Recorded in the system charter."
        if not lifecycle["owners"]:
            lifecycle["owners"] = ["Design Systems team"]
        if not lifecycle["authoritative_surfaces"]:
            lifecycle["authoritative_surfaces"] = [
                {"dimension": "Components", "surface": "code", "location": "packages/ui", "owner": "Design Systems team"}
            ]
        result = GOVERNANCE.validate(example)
        self.assertTrue(result["valid_report"], msg=result["errors"])
        self.assertEqual(example["action_visibility"][1]["evidence_state"], "inferred")
        self.assertEqual(example["action_visibility"][1]["status"], "pass")

    def test_bundled_example_focus_order_passes_are_observed(self) -> None:
        example = load_json(COMPONENTS / "assets" / "interaction-governance-example.json")
        for field in ("action_groups", "grouping_decisions"):
            for item in example[field]:
                if item["status"] == "pass":
                    self.assertIn(item["evidence_state"], {"observed", "measured"}, msg=item)
        self.assertTrue(GOVERNANCE.validate(example)["valid_report"])

    def test_schema_narrows_focus_order_passes(self) -> None:
        schema = load_json(COMPONENTS / "assets" / "interaction-governance.schema.json")
        properties = schema["properties"]

        def pass_states(node: dict) -> list[str]:
            (rule,) = node["allOf"]
            self.assertEqual(rule["if"]["properties"]["status"], {"const": "pass"})
            return rule["then"]["properties"]["evidence_state"]["enum"]

        for field in ("action_groups", "grouping_decisions"):
            self.assertEqual(pass_states(properties[field]["items"]), ["observed", "measured"])
        for field in ("affordance_mappings", "action_visibility"):
            self.assertEqual(
                pass_states(properties[field]["items"]), ["observed", "measured", "inferred"]
            )
        self.assertEqual(
            pass_states(properties["system_lifecycle"]), ["observed", "measured", "inferred"]
        )

    def test_reference_states_the_focus_order_rule(self) -> None:
        report = flat(section(read(COMPONENTS / "references" / "interaction-governance.md"), "## Report"))
        self.assertIn("`observed` or `measured`", report)
        self.assertIn("action group", report)
        self.assertIn("grouping decision", report)


class RuntimeTermTests(unittest.TestCase):
    """CM-R3: runtime words match whole words, with common endings."""

    def test_words_inside_other_words_do_not_match(self) -> None:
        for label in (
            "Promotion badge contrast",
            "Emotional tone of the empty state",
            "Escalation contact",
            "Tablet layout",
            "Anchor link name",
        ):
            with self.subTest(label=label):
                self.assertIsNone(CONTRACT.check_kind(label))
        contract = clean_contract()
        contract["accessibility"].append(
            {
                "check": "Promotion badge contrast",
                "required": True,
                "status": "pass",
                "evidence_state": "inferred",
                "evidence": "Declared colors give 7.2:1.",
            }
        )
        result = CONTRACT.validate(contract)
        self.assertTrue(result["valid"], msg=result["errors"])

    def test_new_runtime_terms_match(self) -> None:
        for label in (
            "Tab order",
            "tab-order",
            "Reading order",
            "Escape closes dialog",
            "VoiceOver label",
            "NVDA announcement",
            "JAWS reads the state",
            "TalkBack name",
        ):
            with self.subTest(label=label):
                self.assertEqual(CONTRACT.check_kind(label), "runtime")

    def test_inflected_runtime_words_still_match(self) -> None:
        for label in (
            "Focused tab is visible",
            "Status announcement",
            "Announced on save",
            "Zoomed to 400 percent",
            "Resizing text to 200 percent",
            "Keyboards and switches",
            "Escaping the menu",
            "Focusable controls",
        ):
            with self.subTest(label=label):
                self.assertEqual(CONTRACT.check_kind(label), "runtime")

    def test_prefixed_and_abbreviated_runtime_terms_match(self) -> None:
        # GM3-12: whole-word matching had dropped these forms.
        for label in (
            "Refocus after close",
            "Refocuses the trigger",
            "Refocused on the field",
            "autofocus",
            "Autofocused search field",
            "auto-focus on open",
            "Esc closes dialog",
            "ESC key",
            "Tabbing order",
            "Tabbing through the menu",
        ):
            with self.subTest(label=label):
                self.assertEqual(CONTRACT.check_kind(label), "runtime")
        for label in ("Refocus after close", "autofocus", "Esc closes dialog", "Tabbing order"):
            with self.subTest(inferred_pass=label):
                contract = clean_contract()
                contract["accessibility"].append(
                    {
                        "check": label,
                        "required": True,
                        "status": "pass",
                        "evidence_state": "inferred",
                        "evidence": "Predicted from the source.",
                    }
                )
                result = CONTRACT.validate(contract)
                self.assertFalse(result["valid"])
                self.assertTrue(
                    any(RUNTIME_MESSAGE in error for error in result["errors"]), msg=result["errors"]
                )

    def test_anchor_terms_still_take_precedence(self) -> None:
        self.assertEqual(CONTRACT.check_kind("control-anchor-stability"), "anchor")
        self.assertEqual(CONTRACT.check_kind("Control anchors stay put"), "anchor")
        self.assertIsNone(CONTRACT.check_kind("anchored"))

    def test_new_term_rejects_an_inferred_pass(self) -> None:
        contract = clean_contract()
        contract["accessibility"].append(
            {
                "check": "Escape closes dialog",
                "required": True,
                "status": "pass",
                "evidence_state": "inferred",
                "evidence": "The handler listens for Escape.",
            }
        )
        result = CONTRACT.validate(contract)
        self.assertFalse(result["valid"])
        self.assertTrue(any(RUNTIME_MESSAGE in error for error in result["errors"]), msg=result["errors"])

    def test_report_reference_lists_every_matched_term(self) -> None:
        names = flat(section(
            read(COMPONENTS / "references" / "structured-report.md"), "## Runtime checks and names"
        )).casefold()
        for term in CONTRACT.RUNTIME_TERMS:
            self.assertRegex(names, rf"\b{re.escape(term)}\b")
        for check_type in CONTRACT.CHECK_TYPES:
            self.assertIn(f"`{check_type}`", names)

    def test_names_in_any_language_need_the_same_evidence(self) -> None:
        for name in ("키보드 포커스", "キーボードフォーカス", "2.4.7", "ARIA 키보드"):
            for field, label in (("accessibility", "check"), ("states", "name")):
                with self.subTest(name=name, field=field):
                    contract = clean_contract()
                    record = contract[field][0]
                    record.update({label: name, "status": "pass", "evidence_state": "inferred"})
                    result = CONTRACT.validate(contract)
                    self.assertTrue(result["valid"], msg=result["errors"])
                    self.assertFalse(result["mechanical_release_ready"])
                    self.assertTrue(any("check_type" in w for w in result["warnings"]), msg=result)

                    record["check_type"] = "runtime"
                    result = CONTRACT.validate(contract)
                    self.assertTrue(any(RUNTIME_MESSAGE in e for e in result["errors"]), msg=result)
                    record["evidence_state"] = "observed"
                    self.assertTrue(CONTRACT.validate(contract)["mechanical_release_ready"])

                    record.update(check_type="control-anchor-stability")
                    self.assertFalse(CONTRACT.validate(contract)["valid"])
                    record.update(check_type="static", evidence_state="inferred")
                    self.assertTrue(CONTRACT.validate(contract)["mechanical_release_ready"])

    def test_an_inferred_accessibility_pass_says_what_it_covers(self) -> None:
        for name in ("WCAG 2.4.7", "SC 2.1.1", "Clavier", "Accessible name"):
            with self.subTest(name=name):
                contract = clean_contract()
                record = contract["accessibility"][0]
                record.update(check=name, status="pass", evidence_state="inferred")
                self.assertFalse(CONTRACT.validate(contract)["mechanical_release_ready"])
                record["check_type"] = "static"
                self.assertTrue(CONTRACT.validate(contract)["mechanical_release_ready"])

    def test_a_check_needs_a_name(self) -> None:
        for name in (None, {}, " "):
            with self.subTest(name=name):
                contract = clean_contract()
                contract["accessibility"][0]["check"] = name
                errors = CONTRACT.validate(contract)["errors"]
                self.assertTrue(any("accessibility[0].check" in error for error in errors), msg=errors)

    def test_check_type_never_loosens_a_recognized_name(self) -> None:
        contract = clean_contract()
        contract["accessibility"][0].update(
            check="keyboard-focus", check_type="static", status="pass", evidence_state="inferred"
        )
        self.assertFalse(CONTRACT.validate(contract)["valid"])
        contract["accessibility"][0].update(check_type="visual", evidence_state="observed")
        self.assertTrue(any("check_type" in e for e in CONTRACT.validate(contract)["errors"]))


class ParityEvidenceTests(unittest.TestCase):
    """CM-R13: parity records carry an optional evidence_state."""

    def aligned(self, **overrides) -> dict:
        contract = clean_contract()
        contract["parity"][0].update(overrides)
        return contract

    def test_required_aligned_without_evidence_state_blocks(self) -> None:
        contract = clean_contract()
        contract["parity"][0].pop("evidence_state")
        result = CONTRACT.validate(contract)
        self.assertTrue(result["valid"], msg=result["errors"])
        self.assertFalse(result["mechanical_release_ready"])
        self.assertEqual(result["blockers"], ["parity:code:evidence-unknown"])
        self.assertTrue(any("evidence_state" in w for w in result["warnings"]), msg=result)
        code, _ = run_cli(CONTRACT_SCRIPT, contract)
        self.assertEqual(code, 1)

    def test_optional_aligned_without_evidence_state_does_not_block(self) -> None:
        contract = self.aligned(required=False)
        contract["parity"][0].pop("evidence_state")
        result = CONTRACT.validate(contract)
        self.assertTrue(result["valid"], msg=result["errors"])
        self.assertTrue(result["mechanical_release_ready"], msg=result["blockers"])

    def test_explicit_unknown_on_aligned_is_an_error(self) -> None:
        for required in (True, False):
            with self.subTest(required=required):
                result = CONTRACT.validate(self.aligned(required=required, evidence_state="unknown"))
                self.assertFalse(result["valid"])
                self.assertTrue(
                    any(error.startswith("parity[0]") and "unknown" in error for error in result["errors"]),
                    msg=result["errors"],
                )

    def test_aligned_with_known_evidence_clears_readiness(self) -> None:
        for state in ("observed", "measured", "inferred"):
            with self.subTest(state=state):
                result = CONTRACT.validate(self.aligned(evidence_state=state))
                self.assertTrue(result["valid"], msg=result["errors"])
                self.assertTrue(result["mechanical_release_ready"], msg=result["blockers"])

    def test_evidence_state_is_type_checked(self) -> None:
        result = CONTRACT.validate(self.aligned(evidence_state="seen"))
        self.assertFalse(result["valid"])
        self.assertTrue(any("parity[0].evidence_state" in error for error in result["errors"]))

    def test_unknown_on_a_non_aligned_record_is_allowed(self) -> None:
        contract = self.aligned(status="unknown", evidence_state="unknown")
        result = CONTRACT.validate(contract)
        self.assertTrue(result["valid"], msg=result["errors"])
        self.assertEqual(result["blockers"], ["parity:code:unknown"])

    def test_schema_declares_optional_parity_evidence_state(self) -> None:
        schema = load_json(COMPONENTS / "assets" / "component-contract.schema.json")
        item = schema["properties"]["parity"]["items"]
        self.assertEqual(
            item["properties"]["evidence_state"]["enum"],
            ["observed", "measured", "inferred", "unknown"],
        )
        self.assertNotIn("evidence_state", item["required"])
        (rule,) = item["allOf"]
        self.assertEqual(rule["if"]["properties"]["status"], {"const": "aligned"})
        self.assertEqual(
            rule["then"]["properties"]["evidence_state"]["enum"],
            ["observed", "measured", "inferred"],
        )
        self.assertNotIn("required", rule["then"])

    def test_example_demonstrates_parity_evidence_and_keeps_its_blockers(self) -> None:
        example = load_json(COMPONENTS / "assets" / "component-contract-example.json")
        for record in example["parity"]:
            self.assertIn(record.get("evidence_state"), {"observed", "measured", "inferred", "unknown"})
        result = CONTRACT.validate(example)
        self.assertTrue(result["valid"], msg=result["errors"])
        self.assertFalse(result["mechanical_release_ready"])
        self.assertEqual(
            set(result["blockers"]),
            {
                "state:focus-visible:fail",
                "state:loading:unknown",
                "responsive_behavior:Narrow form container:unknown",
                "content_rules:Use an action-specific verb phrase and keep the accessible name while loading.:fail",
                "accessibility:keyboard-and-focus-visible:fail",
                "accessibility:status-feedback:unknown",
                "parity:design:drift",
                "parity:documentation:unknown",
                "parity:code:drift",
            },
        )

    def test_skill_documents_parity_evidence(self) -> None:
        parity = flat(section(read(COMPONENTS / "references" / "structured-report.md"), "## Parity records"))
        self.assertIn("`evidence_state`", parity)
        self.assertIn("required `aligned`", parity)


class SiblingFallbackTests(unittest.TestCase):
    """CM-R14: routes to review-motion and review-visuals have fallbacks."""

    def test_fallbacks_record_a_follow_up(self) -> None:
        governance = flat(read(COMPONENTS / "references" / "interaction-governance.md"))
        self.assertIn("When `review-motion` is not installed", governance)
        skill = flat(section(read(COMPONENTS / "SKILL.md"), "## Procedure"))
        self.assertIn("When `review-visuals` is not installed", skill)
        rules = flat(read(COMPONENTS / "references" / "contract-rules.md"))
        self.assertIn("When `review-visuals` is not installed", rules)
        for text in (governance, skill, rules):
            self.assertIn("follow-up", text)

    def test_spelling_and_reflow(self) -> None:
        rules = read(COMPONENTS / "references" / "contract-rules.md")
        self.assertNotIn("neighbouring", rules)
        self.assertIn("neighboring", flat(rules.split("\n## ", 1)[0]))


class AnchorFindingSnippetTests(unittest.TestCase):
    """CM-R17: the reference shows the anchor finding format."""

    def snippet(self) -> dict:
        governance = read(COMPONENTS / "references" / "interaction-governance.md")
        anchor = governance.split("## Control anchor stability", 1)[1]
        blocks = re.findall(r"```json\n(.*?)```", anchor, flags=re.S)
        self.assertEqual(len(blocks), 1)
        return json.loads(blocks[0])

    def test_snippet_is_a_valid_finding(self) -> None:
        finding = self.snippet()
        schema = load_json(COMPONENTS / "assets" / "interaction-governance.schema.json")
        finding_schema = schema["properties"]["findings"]["items"]
        self.assertEqual(set(finding), set(finding_schema["required"]))
        payload = findings_only_governance()
        payload["findings"] = [finding]
        result = GOVERNANCE.validate(payload)
        self.assertTrue(result["valid_report"], msg=result["errors"])

    def test_snippet_names_file_line_control_edge_and_coordinates(self) -> None:
        finding = self.snippet()
        self.assertRegex(finding["location"], r"\.\w+:\d+")
        self.assertEqual(finding["evidence_state"], "measured")
        self.assertRegex(finding["problem"], r"\d+px")
        self.assertIn("tab", finding["problem"])
        self.assertIn("top", finding["smallest_change"])
        self.assertIn("transform-origin: top", finding["smallest_change"])
        self.assertIn("each animation frame", finding["verification"])
        self.assertIn("1px", finding["verification"])

    def test_snippet_leaves_the_bundled_example_alone(self) -> None:
        example = load_json(COMPONENTS / "assets" / "interaction-governance-example.json")
        self.assertNotIn("getBoundingClientRect", json.dumps(example))


ANIMATION_FRAME_RULE = "on each animation frame during the transition"


class MotionExitCodeTests(unittest.TestCase):
    """CM-R5: 2 for an invalid report, 1 for a hard failure, 0 otherwise."""

    def test_exit_codes(self) -> None:
        cases = (
            ("clean", inventory(motion_pattern(id="save")), 0),
            ("not ready", inventory(motion_pattern(id="save", evidence_state="inferred")), 0),
            ("empty", inventory(), 0),
            ("hard failure", inventory(motion_pattern(static_equivalent=False)), 1),
            ("error", inventory(motion_pattern(evidence_state="seen")), 2),
            (
                "error and hard failure",
                inventory(motion_pattern(static_equivalent=False, hijacks_scroll="yes")),
                2,
            ),
            ("bundled example", load_json(MOTION / "assets" / "motion-inventory-example.json"), 0),
        )
        for label, document, expected in cases:
            with self.subTest(case=label):
                code, result = run_cli(MOTION_SCRIPT, document)
                self.assertEqual(code, expected, msg=result)

    def test_valid_still_covers_errors_and_hard_failures(self) -> None:
        failed = MOTION_VALIDATOR.validate(inventory(motion_pattern(static_equivalent=False)))
        self.assertFalse(failed["valid"])
        self.assertEqual(failed["errors"], [])

    def test_note_names_the_gates_it_does_not_fully_check(self) -> None:
        result = MOTION_VALIDATOR.validate(inventory(motion_pattern()))
        note = result["note"]
        for phrase in ("pause, stop, or hide", "flash", "starts_automatically"):
            self.assertIn(phrase, note)

    def test_skill_and_help_document_exit_codes(self) -> None:
        self.assertIn("](references/structured-inventory.md)", read(MOTION / "SKILL.md"))
        inventory_section = flat(read(MOTION / "references" / "structured-inventory.md"))
        for phrase in ("exits 0", "1 when", "2 when", "`motion_gates_ready` does not change the exit code"):
            self.assertIn(phrase, inventory_section)
        completed = subprocess.run(
            [sys.executable, str(MOTION_SCRIPT), "--help"],
            capture_output=True, text=True, encoding="utf-8", check=True,
        )
        help_text = flat(completed.stdout)
        self.assertIn("2 when the inventory is invalid", help_text)
        self.assertIn("1 when", help_text)


def autoplay(**overrides) -> dict:
    fields = {
        "id": "carousel",
        "trigger": "page load",
        "purpose": "Show the other product photos",
        "decision": "reduce",
        "information_conveyed": False,
        "reduced_motion_behavior": "Does not autoplay; photos change only on request.",
        "starts_automatically": True,
        "lasts_more_than_five_seconds": True,
        "parallel_with_other_content": True,
        "pause_stop_or_hide": False,
    }
    fields.update(overrides)
    return motion_pattern(**fields)


class PauseStopHideTests(unittest.TestCase):
    """CM-R6: optional fields let the validator enforce WCAG 2.2.2."""

    FIELDS = (
        "starts_automatically",
        "lasts_more_than_five_seconds",
        "parallel_with_other_content",
        "pause_stop_or_hide",
    )

    def failures(self, result: dict) -> list[str]:
        return [item for item in result["hard_failures"] if "2.2.2" in item]

    def test_retained_autoplay_without_a_mechanism_fails(self) -> None:
        for decision in ("keep", "reduce"):
            with self.subTest(decision=decision):
                result = MOTION_VALIDATOR.validate(inventory(autoplay(decision=decision)))
                self.assertFalse(result["valid"])
                self.assertTrue(self.failures(result), msg=result)
                code, _ = run_cli(MOTION_SCRIPT, inventory(autoplay(decision=decision)))
                self.assertEqual(code, 1)

    def test_mechanism_or_removal_passes_the_gate(self) -> None:
        for overrides in (
            {"pause_stop_or_hide": True},
            {"decision": "replace"},
            {"decision": "remove"},
        ):
            with self.subTest(overrides=overrides):
                result = MOTION_VALIDATOR.validate(inventory(autoplay(**overrides)))
                self.assertEqual(self.failures(result), [], msg=result)
                self.assertTrue(result["valid"], msg=result)

    def test_gate_does_not_apply_when_a_condition_is_false(self) -> None:
        for name in self.FIELDS[:3]:
            with self.subTest(condition=name):
                result = MOTION_VALIDATOR.validate(inventory(autoplay(**{name: False})))
                self.assertTrue(result["valid"], msg=result)
                self.assertTrue(result["motion_gates_ready"], msg=result)

    def test_essential_movement_with_a_reason_is_exempt(self) -> None:
        exempt = autoplay(essential=True, essential_reason="The live position is the information the task needs.")
        result = MOTION_VALIDATOR.validate(inventory(exempt))
        self.assertEqual(self.failures(result), [], msg=result)
        no_reason = autoplay(essential=True)
        result = MOTION_VALIDATOR.validate(inventory(no_reason))
        self.assertTrue(self.failures(result), msg=result)

    def test_partial_declaration_warns_and_holds_readiness(self) -> None:
        cases = (
            {"pause_stop_or_hide": None},
            {"lasts_more_than_five_seconds": None},
            {"parallel_with_other_content": None, "pause_stop_or_hide": None},
            {"starts_automatically": None, "lasts_more_than_five_seconds": None, "parallel_with_other_content": None},
        )
        for removals in cases:
            with self.subTest(absent=sorted(removals)):
                pattern = autoplay()
                for name in removals:
                    pattern.pop(name)
                result = MOTION_VALIDATOR.validate(inventory(pattern))
                self.assertTrue(result["valid"], msg=result)
                self.assertEqual(self.failures(result), [])
                self.assertTrue(any("2.2.2" in w for w in result["warnings"]), msg=result)
                self.assertFalse(result["motion_gates_ready"])
                self.assertEqual(result["unverified_patterns"], ["carousel"])

    def test_declared_mechanism_alone_satisfies_the_gate(self) -> None:
        pattern = motion_pattern(id="ticker", pause_stop_or_hide=True)
        result = MOTION_VALIDATOR.validate(inventory(pattern))
        self.assertTrue(result["motion_gates_ready"], msg=result)
        self.assertFalse(any("2.2.2" in w for w in result["warnings"]))

    def test_absent_fields_change_nothing(self) -> None:
        result = MOTION_VALIDATOR.validate(inventory(motion_pattern(id="save")))
        self.assertTrue(result["motion_gates_ready"], msg=result)
        self.assertEqual(result["warnings"], [])

    def test_fields_are_type_checked(self) -> None:
        for name in self.FIELDS:
            with self.subTest(field=name):
                result = MOTION_VALIDATOR.validate(inventory(autoplay(**{name: "yes"})))
                self.assertTrue(any(name in error for error in result["errors"]), msg=result)
                code, _ = run_cli(MOTION_SCRIPT, inventory(autoplay(**{name: "yes"})))
                self.assertEqual(code, 2)

    def test_schema_declares_optional_boolean_fields(self) -> None:
        item = load_json(MOTION / "assets" / "motion-inventory.schema.json")["properties"]["patterns"]["items"]
        for name in self.FIELDS:
            with self.subTest(field=name):
                self.assertEqual(item["properties"][name]["type"], "boolean")
                self.assertNotIn(name, item["required"])

    def test_skill_documents_the_fields(self) -> None:
        inventory_section = flat(read(MOTION / "references" / "structured-inventory.md"))
        for name in self.FIELDS:
            self.assertIn(f"`{name}`", inventory_section)
        self.assertIn("2.2.2", inventory_section)


class MotionExampleTests(unittest.TestCase):
    """CM-R9 and CM-R6: the example shows the essential exception and 2.2.2 fields."""

    def test_example_demonstrates_essential_and_pause_fields(self) -> None:
        example = load_json(MOTION / "assets" / "motion-inventory-example.json")
        result = MOTION_VALIDATOR.validate(example)
        self.assertTrue(result["valid"], msg=result)
        self.assertEqual(result["hard_failures"], [])
        essential = [p for p in example["patterns"] if p.get("essential") is True]
        self.assertEqual(len(essential), 1)
        preview = essential[0]
        self.assertEqual(preview["decision"], "keep")
        self.assertTrue(preview["information_conveyed"])
        self.assertFalse(preview["static_equivalent"])
        self.assertTrue(preview["essential_reason"].strip())
        self.assertIn("never autoplays", preview["reduced_motion_behavior"])
        self.assertIn(preview["evidence_state"], {"observed", "measured", "inferred", "unknown"})
        self.assertIs(preview["starts_automatically"], False)
        keys = set().union(*(pattern.keys() for pattern in example["patterns"]))
        for name in PauseStopHideTests.FIELDS:
            self.assertIn(name, keys)
        autoplaying = [p for p in example["patterns"] if p.get("starts_automatically") is True]
        self.assertTrue(autoplaying)
        self.assertTrue(all(p.get("pause_stop_or_hide") is True for p in autoplaying))
        self.assertFalse(any("Autoplay behavior was not supplied" in u for u in example["unknowns"]))


class MotionAnchorVerificationTests(unittest.TestCase):
    """CM-R2 and CM-R10: anchoring is read on every frame, not only settled layout."""

    def test_fallback_reads_every_animation_frame(self) -> None:
        rules = flat(read(MOTION / "references" / "motion-rules.md"))
        fallback = rules.split("When `verify-changes` is not installed", 1)[1].split("## ", 1)[0]
        for phrase in (
            "before the change",
            ANIMATION_FRAME_RULE,
            "requestAnimationFrame",
            "`getBoundingClientRect()` includes transforms",
            "after it settles",
            "normal and reduced-motion preferences",
            "no reading moves more than 1px",
        ):
            self.assertIn(phrase, fallback)
        self.assertNotIn("before and after the transition", rules)

    def test_eval_and_example_use_the_same_rule(self) -> None:
        evals = {item["id"]: item for item in load_json(MOTION / "evals" / "evals.json")["evals"]}
        anchoring = evals["anchored-size-transition"]
        self.assertIn(ANIMATION_FRAME_RULE, anchoring["expected_output"])
        self.assertIn("no reading moves more than 1px", anchoring["expected_output"])
        self.assertTrue(any(ANIMATION_FRAME_RULE in a for a in anchoring["assertions"]))
        example = load_json(MOTION / "assets" / "motion-inventory-example.json")
        panel = next(p for p in example["patterns"] if p["id"] == "filter-panel-height")
        self.assertIn("on each animation frame during the transition", panel["verification"])
        self.assertIn("position stays within 1px of its starting position in both modes", panel["verification"])

    def test_eval_does_not_assume_existing_reduced_motion_rule(self) -> None:
        evals = {item["id"]: item for item in load_json(MOTION / "evals" / "evals.json")["evals"]}
        expected = evals["anchored-size-transition"]["expected_output"]
        self.assertIn("keeps or defines prefers-reduced-motion behavior", expected)
        self.assertNotIn("keeps the existing prefers-reduced-motion", expected)


class MotionWordingTests(unittest.TestCase):
    """CM-R7, CM-R8, CM-R12, CM-R15, CM-R16."""

    def test_trigger_wording(self) -> None:
        by_id = {item["id"]: item["query"] for item in load_json(MOTION / "evals" / "trigger_queries.json")}
        self.assertIn("drift during the animation", by_id["en-positive-3"])
        self.assertIn("top edge", by_id["en-positive-3"])
        self.assertNotIn("slide down", by_id["en-positive-3"])
        self.assertIn("위쪽 탭들이 애니메이션 도중에 움직여", by_id["ko-positive-3"])
        self.assertNotIn("아래로", by_id["ko-positive-3"])
        self.assertIn("上部のタブがアニメーション中に動いてしまいます", by_id["ja-positive-3"])
        self.assertNotIn("下へ", by_id["ja-positive-3"])
        self.assertEqual(
            by_id["ko-negative-3"],
            "카드 그림자 값이 9개, radius가 6개에 호버 색상도 제각각이야. 토큰 몇 개로 줄여서 정리해 줘.",
        )
        self.assertIn("바뀌면 옆 탭들이 밀려나.", by_id["ko-negative-4"])
        self.assertNotIn("옆으로", by_id["ko-negative-4"])
        self.assertIn("접근 가능한 이름", by_id["ko-negative-5"])
        self.assertIn("アクセシブルネーム", by_id["ja-negative-5"])
        self.assertNotIn("名前", by_id["ja-negative-5"])

    def test_flashing_and_completion_wording(self) -> None:
        skill = read(MOTION / "SKILL.md")
        gates = flat(section(skill, "## Hard gates"))
        self.assertIn(
            "Code review alone cannot rule out flashing in video, canvas, or animated "
            "content; those need a flash analysis of the rendered content.",
            gates,
        )
        self.assertNotIn("reading the code cannot rule it out", gates)
        completion = flat(section(skill, "## Completion"))
        self.assertIn("its `evidence_state` is `inferred` or `unknown`", completion)
        self.assertIn("listed in `unknowns`", completion)
        self.assertNotIn("recorded as `unknown`", completion)

    def test_description_names_transform_origin_and_component_boundary(self) -> None:
        skill = read(MOTION / "SKILL.md")
        description = next(
            line for line in skill.splitlines() if line.startswith("description: ")
        )[len("description: "):]
        self.assertIn("including the transform-origin of a size transition", description)
        self.assertIn("the layout or state contract of a component", description)
        self.assertTrue(description.startswith("Reviews "))
        self.assertIn(" Use ", description)
        self.assertIn(" Not ", description)
        self.assertNotIn(": ", description)
        self.assertNotIn(" #", description)
        self.assertLessEqual(len(description), 1024)

    def test_reveal_reset_covers_clip_path_and_filter(self) -> None:
        css = read(MOTION / "assets" / "reduced-motion.css")
        reduce = css.split("@media (prefers-reduced-motion: reduce)", 1)[1]
        rules = re.findall(r"([^{}]+)\{([^{}]*)\}", reduce)
        reveal = " ".join(body for selector, body in rules if ".scroll-reveal-placeholder" in selector)
        self.assertIn("clip-path: none", reveal)
        self.assertIn("filter: none", reveal)
        for selector, body in rules:
            if ".decorative-motion" in selector or ".parallax-layer" in selector:
                self.assertNotIn("clip-path", body)
                self.assertNotIn("filter", body)
        self.assertIn("final state", reduce)

    def test_korean_and_japanese_output_evals(self) -> None:
        evals = load_json(MOTION / "evals" / "evals.json")["evals"]
        by_id = {e["id"]: e for e in evals}
        korean = by_id["autoplay-carousel-korean"]
        japanese = by_id["scroll-reveal-reduced-motion-japanese"]
        self.assertRegex(korean["prompt"], r"[가-힣]")
        self.assertRegex(japanese["prompt"], r"[ぁ-んァ-ン]")
        ko_text = " ".join(korean["assertions"])
        for phrase in ("Korean", "2.2.2", "starts automatically", "more than five seconds", "in parallel", "pause"):
            self.assertIn(phrase, ko_text)
        ja_text = " ".join(japanese["assertions"])
        for phrase in ("Japanese", "reduced motion", "opacity", "IntersectionObserver"):
            self.assertIn(phrase, ja_text)


MALFORMED_VALUES = ([], {}, ["pass"], {"value": "observed"})


class MalformedValueTests(unittest.TestCase):
    """GM3-1: a list or object in an enum field is a report error, never a crash."""

    def assert_invalid(self, script: Path, document: dict, path: str) -> None:
        completed = run_cli_raw(script, document)
        self.assertNotIn("Traceback", completed.stderr)
        self.assertEqual(completed.returncode, 2, msg=completed.stderr)
        result = json.loads(completed.stdout)
        valid = result.get("valid", result.get("valid_report"))
        self.assertFalse(valid)
        self.assertTrue(any(error.startswith(path) for error in result["errors"]), msg=result["errors"])

    def test_component_contract_enum_fields(self) -> None:
        paths = (
            ("parity", 0, "evidence_state"),
            ("parity", 0, "status"),
            ("parity", 0, "surface"),
            ("parity", 1, "evidence_state"),
            ("source_of_truth", None, "surface"),
            ("evidence", 0, "evidence_state"),
            ("anatomy", 0, "requirement"),
            ("anatomy", 0, "evidence_state"),
            ("variants", 0, "status"),
            ("variants", 0, "evidence_state"),
            ("states", 0, "status"),
            ("states", 0, "evidence_state"),
            ("responsive_behavior", 0, "status"),
            ("responsive_behavior", 0, "evidence_state"),
            ("content_rules", 0, "status"),
            ("accessibility", 0, "status"),
            ("accessibility", 0, "evidence_state"),
            ("token_mappings", 0, "evidence_state"),
            ("findings", 0, "severity"),
            ("findings", 0, "evidence_state"),
            ("findings", 0, "confidence"),
        )
        for field, index, name in paths:
            for value in MALFORMED_VALUES:
                with self.subTest(field=field, index=index, name=name, value=value):
                    document = load_json(COMPONENTS / "assets" / "component-contract-example.json")
                    record = document[field] if index is None else document[field][index]
                    record[name] = value
                    path = f"{field}.{name}" if index is None else f"{field}[{index}]"
                    self.assert_invalid(CONTRACT_SCRIPT, document, path)

    def test_component_contract_pass_with_malformed_evidence_state(self) -> None:
        # A pass whose evidence_state is malformed reaches the pass rule too.
        for value in MALFORMED_VALUES:
            with self.subTest(value=value):
                contract = clean_contract()
                contract["accessibility"][0].update(check="keyboard-focus", evidence_state=value)
                self.assert_invalid(CONTRACT_SCRIPT, contract, "accessibility[0]")

    def test_motion_inventory_enum_fields(self) -> None:
        for name in ("evidence_state", "anchored_edge", "decision"):
            for value in MALFORMED_VALUES:
                with self.subTest(name=name, value=value):
                    pattern = motion_pattern(id="save", anchored_edge="top", protected_control="Tabs")
                    pattern[name] = value
                    self.assert_invalid(MOTION_SCRIPT, inventory(pattern), f"patterns[0].{name}")
        example = load_json(MOTION / "assets" / "motion-inventory-example.json")
        example["patterns"][0]["evidence_state"] = []
        self.assert_invalid(MOTION_SCRIPT, example, "patterns[0].evidence_state")

    def test_interaction_governance_enum_fields(self) -> None:
        paths = (
            ("evidence", 0, "evidence_state"),
            ("affordance_mappings", 0, "expectation"),
            ("affordance_mappings", 0, "status"),
            ("action_groups", 0, "status"),
            ("action_groups", 0, "evidence_state"),
            ("action_visibility", 0, "importance"),
            ("action_visibility", 0, "frequency"),
            ("action_visibility", 0, "visibility"),
            ("action_visibility", 0, "status"),
            ("grouping_decisions", 0, "evidence_state"),
            ("system_lifecycle", None, "governance_model"),
            ("system_lifecycle", None, "status"),
            ("system_lifecycle", None, "evidence_state"),
            ("findings", 0, "severity"),
            ("findings", 0, "evidence_state"),
            ("findings", 0, "confidence"),
        )
        for field, index, name in paths:
            for value in MALFORMED_VALUES:
                with self.subTest(field=field, index=index, name=name, value=value):
                    document = load_json(COMPONENTS / "assets" / "interaction-governance-example.json")
                    record = document[field] if index is None else document[field][index]
                    record[name] = value
                    path = f"{field}.{name}" if index is None else f"{field}[{index}].{name}"
                    self.assert_invalid(GOVERNANCE_SCRIPT, document, path)
        for value in MALFORMED_VALUES:
            with self.subTest(field="authoritative_surfaces", value=value):
                document = load_json(COMPONENTS / "assets" / "interaction-governance-example.json")
                document["system_lifecycle"]["authoritative_surfaces"][0]["surface"] = value
                self.assert_invalid(
                    GOVERNANCE_SCRIPT, document, "system_lifecycle.authoritative_surfaces[0].surface"
                )

    def test_governance_pass_with_malformed_evidence_state(self) -> None:
        for value in MALFORMED_VALUES:
            with self.subTest(value=value):
                payload = clean_governance()
                payload["action_groups"][0]["evidence_state"] = value
                self.assert_invalid(GOVERNANCE_SCRIPT, payload, "action_groups[0].evidence_state")


class RoundThreeWordingTests(unittest.TestCase):
    """GM3-6 to GM3-11: verification, reduced-motion, and eval wording."""

    def test_governance_fallback_reads_every_animation_frame(self) -> None:
        governance = flat(read(COMPONENTS / "references" / "interaction-governance.md"))
        fallback = governance.split("When `verify-changes` is not installed", 1)[1]
        self.assertIn(
            "read the active control's `getBoundingClientRect()` before the change, on each "
            "animation frame during the transition when the change is animated, and after it "
            "settles, with normal and reduced-motion preferences; the control passes only if no "
            "reading moves more than 1px.",
            fallback,
        )
        self.assertIn("follow-up", fallback)
        self.assertNotIn("before and after each state change", governance)

    def test_eval_assertion_names_both_motion_preferences(self) -> None:
        evals = {item["id"]: item for item in load_json(MOTION / "evals" / "evals.json")["evals"]}
        anchoring = evals["anchored-size-transition"]
        frame_assertions = [a for a in anchoring["assertions"] if ANIMATION_FRAME_RULE in a]
        self.assertEqual(len(frame_assertions), 1)
        self.assertIn(
            "and after it settles, with normal and reduced-motion preferences,", frame_assertions[0]
        )

    def test_completion_accepts_inferred_or_unknown_with_the_gap_listed(self) -> None:
        skill = read(MOTION / "SKILL.md")
        completion = flat(section(skill, "## Completion"))
        self.assertIn(
            "either verified, or its `evidence_state` is `inferred` or `unknown` with the gap "
            "listed in `unknowns`",
            completion,
        )
        structured = flat(read(MOTION / "references" / "structured-inventory.md"))
        self.assertIn(
            "`valid` is `false` for a hard failure or an invalid inventory; an unreadable file "
            "produces no result",
            structured,
        )
        self.assertNotIn("in both of the last two cases", structured)

    def test_size_transition_keeps_or_defines_reduced_motion(self) -> None:
        rules = flat(read(MOTION / "references" / "motion-rules.md"))
        self.assertIn(
            "Keep or define `prefers-reduced-motion` behavior. With reduced motion, the size "
            "change may be instant, but the pinned edge must remain fixed.",
            rules,
        )
        self.assertNotIn("Keep the existing `prefers-reduced-motion` behavior", rules)

    def test_reveal_reset_clears_individual_transform_properties(self) -> None:
        css = read(MOTION / "assets" / "reduced-motion.css")
        reduce = css.split("@media (prefers-reduced-motion: reduce)", 1)[1]
        rules = re.findall(r"([^{}]+)\{([^{}]*)\}", reduce)
        reveal_only = [
            body for selector, body in rules
            if ".scroll-reveal-placeholder" in selector and "," not in selector.split("*/")[-1]
        ]
        self.assertEqual(len(reveal_only), 1)
        for declaration in ("translate: none;", "scale: none;", "rotate: none;"):
            self.assertIn(declaration, reveal_only[0])
        for selector, body in rules:
            if ".decorative-motion" in selector or ".parallax-layer" in selector:
                for name in ("translate:", "scale:", "rotate:"):
                    self.assertNotIn(name, body)
        comment = flat(reduce.split("/*", 1)[1].split("*/", 1)[0])
        for name in ("translate", "scale", "rotate"):
            self.assertIn(name, comment)

    def test_korean_carousel_prompt_word_order(self) -> None:
        evals = {item["id"]: item for item in load_json(MOTION / "evals" / "evals.json")["evals"]}
        prompt = evals["autoplay-carousel-korean"]["prompt"]
        self.assertTrue(
            prompt.startswith("페이지에 들어오면 메인 상단 배너 캐러셀이 4초마다 자동으로 넘어가요."),
            msg=prompt,
        )


if __name__ == "__main__":
    unittest.main()
