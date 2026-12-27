#!/usr/bin/env python3
"""Tests for compare_flows.py and analyze_flow.py: run results hold only under their conditions.

A run result says something only about the journey, scenario, input method,
viewport, and locale it was recorded under. These tests copy the flow-app
fixture stores into temporary directories, change one condition, and check
that the change is reported as uncomparable instead of as an improvement or a
regression, and that the analysis does not let a run under one set of
conditions hide a result recorded under another.
"""

from __future__ import annotations

import importlib.util
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import ModuleType
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
PYTHON = sys.executable
SCRIPTS = ROOT / "skills" / "map-flows" / "scripts"
COMPARE = SCRIPTS / "compare_flows.py"


def load_compare_module() -> ModuleType:
    spec = importlib.util.spec_from_file_location("compare_flows_under_test", COMPARE)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module
FIXTURE = ROOT / "evals" / "fixtures" / "flow-app"
BEFORE = FIXTURE / "before" / "ux-flows" / "log-workout.flow.json"
AFTER = FIXTURE / "after" / "ux-flows" / "log-workout.flow.json"

# The eight improvements the bundled before and after fixtures support (eval 4),
# as (kind, journey, scenario, subject, input, layer).
FIXTURE_IMPROVEMENTS = {
    ("expected-end-gained", "log-workout", "offline-at-save", None, None, "as-built"),
    ("recovery-gained", "log-workout", "offline-at-save", "save-failed", None, "as-built"),
    ("run-result-gained", "log-workout", "default", "workout.add-set", "keyboard", None),
    ("run-result-gained", "log-workout", "default", "workout.finish", "pointer", None),
    ("run-result-gained", "discard-workout", "default", "more.discard-confirm", "pointer", None),
    ("run-result-gained", "log-workout", "offline-at-save", "save-failed.retry", "pointer", None),
    ("run-outcome-gained", "log-workout", "default", None, "keyboard", None),
    ("run-outcome-gained", "log-workout", "offline-at-save", None, "pointer", None),
}


def summary(item: dict[str, Any], kind_key: str) -> tuple[Any, ...]:
    return (
        item[kind_key],
        item.get("journey"),
        item.get("scenario"),
        item.get("subject"),
        item.get("input"),
        item.get("layer"),
    )


def retry_succeeds(run: dict[str, Any]) -> None:
    """Make an offline run of the before store end on the summary after Try again."""
    run["steps"][-1].update(
        {"result": "reached", "landed": "summary", "evidence": "The summary lists the set under “Workout saved”."}
    )
    run["outcome"] = "success"
    run["success_evidence"] = "The summary lists the set under “Workout saved”."


class FlowStoreTestCase(unittest.TestCase):
    """Helpers that run the scripts on temporary copies of the fixture stores."""

    maxDiff = None

    def run_script(self, script: str, *args: str, expected: int = 0) -> subprocess.CompletedProcess[str]:
        completed = subprocess.run(
            [PYTHON, str(SCRIPTS / script), *args],
            cwd=ROOT,
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        )
        self.assertEqual(
            completed.returncode,
            expected,
            msg=f"{script} returned {completed.returncode}\nstdout:\n{completed.stdout}\nstderr:\n{completed.stderr}",
        )
        return completed

    def compare(self, before: Path, after: Path, *args: str, expected: int = 0) -> dict[str, Any]:
        return json.loads(self.run_script("compare_flows.py", str(before), str(after), *args, expected=expected).stdout)

    def analyze(self, map_path: Path, *args: str) -> dict[str, Any]:
        return json.loads(self.run_script("analyze_flow.py", str(map_path), *args).stdout)

    def copy_store(self, source: Path, keep: set[str] | None = None) -> Path:
        """Copy a fixture store into a temporary directory; keep only the named runs when given."""
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        target = Path(directory.name) / source.parent.parent.name
        shutil.copytree(source.parent, target)
        map_path = target / source.name
        if keep is not None:
            for path in (target / "runs").glob("*.run.json"):
                if path.name[: -len(".run.json")] not in keep:
                    path.unlink()
            # A baseline must name a run in the store, so drop baselines whose run was removed.
            flow = json.loads(map_path.read_text(encoding="utf-8"))
            for journey in flow["journeys"]:
                if journey.get("baseline_run") not in keep:
                    journey["baseline_run"] = None
            map_path.write_text(json.dumps(flow, ensure_ascii=False, indent=2), encoding="utf-8")
        return map_path

    @staticmethod
    def edit_environment(map_path: Path, run_id: str, **changes: Any) -> None:
        """Change a copied run's recorded conditions; a value of None removes the field."""
        path = map_path.parent / "runs" / f"{run_id}.run.json"
        run = json.loads(path.read_text(encoding="utf-8"))
        for name, value in changes.items():
            if value is None:
                run["environment"].pop(name, None)
            else:
                run["environment"][name] = value
        path.write_text(json.dumps(run, ensure_ascii=False, indent=2), encoding="utf-8")

    @staticmethod
    def edit_run(map_path: Path, run_id: str, edit: Any) -> None:
        """Apply `edit` to a copied run file in place."""
        path = map_path.parent / "runs" / f"{run_id}.run.json"
        run = json.loads(path.read_text(encoding="utf-8"))
        edit(run)
        path.write_text(json.dumps(run, ensure_ascii=False, indent=2), encoding="utf-8")

    @staticmethod
    def runs_in(items: list[dict[str, Any]], input_method: str) -> list[dict[str, Any]]:
        return [item for item in items if item.get("input") == input_method]

    def offline_save_succeeds_in_japanese(self) -> tuple[Path, Path]:
        """Two copies of the before store that differ only in one run with no counterpart.

        On the first, the offline run was recorded in Japanese and its retry
        reached the summary. On the second, there is no offline run at all.
        """

        def retry_succeeds_in_japanese(run: dict[str, Any]) -> None:
            run["environment"]["locale"] = "ja"
            retry_succeeds(run)

        with_run = self.copy_store(BEFORE)
        self.edit_run(with_run, "before-pointer-offline", retry_succeeds_in_japanese)
        without_run = self.copy_store(
            BEFORE, keep={"before-pointer-default", "before-keyboard-default", "before-pointer-discard"}
        )
        return with_run, without_run

    @staticmethod
    def add_run(map_path: Path, source: Path, run_id: str, edit: Any) -> None:
        """Add a copy of a recorded run to a copied store under a new id, changed by `edit`."""
        run = json.loads(source.read_text(encoding="utf-8"))
        run["run"] = run_id
        edit(run)
        (map_path.parent / "runs" / f"{run_id}.run.json").write_text(
            json.dumps(run, ensure_ascii=False, indent=2), encoding="utf-8"
        )

    @staticmethod
    def edit_map(map_path: Path, edit: Any) -> None:
        """Apply `edit` to a copied map in place."""
        flow = json.loads(map_path.read_text(encoding="utf-8"))
        edit(flow)
        map_path.write_text(json.dumps(flow, ensure_ascii=False, indent=2), encoding="utf-8")



class FlowComparisonConditionTests(FlowStoreTestCase):
    # --- The bundled fixtures ------------------------------------------

    def test_fixture_comparison_keeps_its_eight_improvements(self) -> None:
        forward = self.compare(BEFORE, AFTER)
        self.assertEqual(forward["verdict"], "no-regression")
        self.assertEqual(forward["regressions"], [])
        self.assertEqual({summary(item, "improvement") for item in forward["improvements"]}, FIXTURE_IMPROVEMENTS)
        self.assertEqual(len(forward["improvements"]), 8)
        for item in forward["improvements"]:
            if item["improvement"].startswith("run-"):
                self.assertEqual((item["viewport"], item["locale"]), ("390x844", "en"), msg=item)

        # The scenario recorded only after the change has no earlier run: uncomparable, not a gain.
        self.assertEqual(
            forward["uncomparable"],
            [
                {
                    "side": "after",
                    "run": "after-pointer-reps-left-empty",
                    "runs": ["after-pointer-reps-left-empty"],
                    "journey": "log-workout",
                    "scenario": "reps-left-empty",
                    "input": "pointer",
                    "viewport": "390x844",
                    "locale": "en",
                    "reason": "no earlier run of this journey and scenario",
                    "withheld": [],
                }
            ],
        )
        self.assertEqual(forward["not_compared"], [])
        self.assertEqual(forward["withheld_unattributed"], [])
        self.assertEqual(forward["runs"], {"before": 4, "after": 5, "paired": 4, "uncomparable": 1})

        backward = self.compare(AFTER, BEFORE, expected=1)
        self.assertEqual(backward["verdict"], "regression")
        lost = {item["regression"] for item in backward["regressions"]}
        self.assertEqual(lost, {"expected-end-lost", "recovery-lost", "run-result-lost", "run-outcome-lost"})
        self.assertEqual([item["side"] for item in backward["uncomparable"]], ["before"])
        # No run without a counterpart contradicts these regressions, so none is annotated.
        self.assertFalse(any("contradicted_by_uncomparable" in item for item in backward["regressions"]))

    # --- Conditions that must match --------------------------------------

    def test_a_run_in_another_locale_is_uncomparable_not_an_improvement(self) -> None:
        after = self.copy_store(AFTER)
        self.edit_environment(after, "after-keyboard-default", locale="ja")
        result = self.compare(BEFORE, after)
        self.assertEqual(result["verdict"], "no-regression")
        self.assertEqual(self.runs_in(result["improvements"], "keyboard"), [])
        self.assertEqual(len(result["improvements"]), 6)
        keyboard = {item["run"]: item for item in self.runs_in(result["uncomparable"], "keyboard")}
        self.assertEqual(set(keyboard), {"before-keyboard-default", "after-keyboard-default"})
        self.assertEqual(keyboard["after-keyboard-default"]["locale"], "ja")
        self.assertEqual(keyboard["after-keyboard-default"]["side"], "after")
        self.assertEqual(keyboard["after-keyboard-default"]["differs_in"], ["locale"])
        self.assertEqual(keyboard["before-keyboard-default"]["side"], "before")
        self.assertEqual(keyboard["before-keyboard-default"]["differs_in"], ["locale"])

    def test_a_run_in_another_locale_cannot_create_a_regression(self) -> None:
        after = self.copy_store(AFTER)
        self.edit_environment(after, "after-keyboard-default", locale="ja")
        backward = self.compare(after, BEFORE, expected=1)
        self.assertEqual(self.runs_in(backward["regressions"], "keyboard"), [])
        self.assertEqual(
            {item["run"] for item in self.runs_in(backward["uncomparable"], "keyboard")},
            {"before-keyboard-default", "after-keyboard-default"},
        )

    def test_a_run_at_another_viewport_is_uncomparable(self) -> None:
        after = self.copy_store(AFTER)
        self.edit_environment(after, "after-keyboard-default", viewport="1280x800")
        result = self.compare(BEFORE, after)
        self.assertEqual(self.runs_in(result["improvements"], "keyboard"), [])
        later = next(item for item in result["uncomparable"] if item["run"] == "after-keyboard-default")
        self.assertEqual(later["differs_in"], ["viewport"])
        self.assertEqual(later["reason"], "no earlier run under the same input method, viewport, and locale")

    def test_steps_are_compared_only_within_the_same_scenario(self) -> None:
        # Before: the default scenario, where Finish workout was blocked on the workout screen.
        # After: only the reps-left-empty scenario, which reaches Finish workout.
        before = self.copy_store(BEFORE, keep={"before-pointer-default"})
        after = self.copy_store(AFTER, keep={"after-pointer-reps-left-empty"})
        result = self.compare(before, after)
        self.assertEqual([item for item in result["improvements"] if item["improvement"].startswith("run-")], [])
        self.assertEqual([item for item in result["regressions"] if item["regression"].startswith("run-")], [])
        self.assertEqual(
            {(item["side"], item["scenario"]) for item in result["uncomparable"]},
            {("before", "default"), ("after", "reps-left-empty")},
        )

    def test_an_unrecorded_locale_matches_only_another_unrecorded_locale(self) -> None:
        before = self.copy_store(BEFORE)
        after = self.copy_store(AFTER)
        self.edit_environment(before, "before-keyboard-default", locale=None)
        self.edit_environment(after, "after-keyboard-default", locale=None)
        both = self.compare(before, after)
        keyboard = self.runs_in(both["improvements"], "keyboard")
        self.assertEqual({item["improvement"] for item in keyboard}, {"run-result-gained", "run-outcome-gained"})
        self.assertTrue(all(item["locale"] is None for item in keyboard))

        one = self.copy_store(AFTER)
        self.edit_environment(one, "after-keyboard-default", locale=None)
        result = self.compare(BEFORE, one)
        self.assertEqual(self.runs_in(result["improvements"], "keyboard"), [])
        later = next(item for item in result["uncomparable"] if item["run"] == "after-keyboard-default")
        self.assertIsNone(later["locale"])
        self.assertEqual(later["differs_in"], ["locale"])


    # --- Layer results rest only on paired runs ---------------------------

    def test_a_layer_result_that_rests_on_an_uncomparable_run_is_withheld(self) -> None:
        with_run, without_run = self.offline_save_succeeds_in_japanese()

        lost = self.compare(with_run, without_run)
        self.assertEqual(lost["verdict"], "no-regression")
        self.assertEqual((lost["regressions"], lost["improvements"]), ([], []))
        self.assertEqual(lost["runs"], {"before": 4, "after": 3, "paired": 3, "uncomparable": 1})
        [entry] = lost["uncomparable"]
        self.assertEqual((entry["side"], entry["run"], entry["locale"]), ("before", "before-pointer-offline", "ja"))
        withheld = {
            (item.get("regression"), item["layer"], item["scenario"], item.get("subject")) for item in entry["withheld"]
        }
        self.assertLessEqual(
            {
                ("expected-end-lost", "as-built", "offline-at-save", None),
                ("recovery-lost", "as-built", "offline-at-save", "save-failed"),
            },
            withheld,
        )
        self.assertTrue(all(item["layer"] == "as-built" for item in entry["withheld"]))

        gained = self.compare(without_run, with_run)
        self.assertEqual((gained["regressions"], gained["improvements"]), ([], []))
        [entry] = gained["uncomparable"]
        self.assertEqual((entry["side"], entry["run"]), ("after", "before-pointer-offline"))
        self.assertLessEqual(
            {"expected-end-gained", "recovery-gained"}, {item.get("improvement") for item in entry["withheld"]}
        )

    def test_a_layer_result_that_an_uncomparable_run_contradicts_is_withheld(self) -> None:
        # The only later offline run was recorded in Japanese and was blocked at the
        # reconnect step every route back to the goal needs. Without that run, the
        # later map's static evidence alone would show recovery as a gain.
        def reconnect_blocked(run: dict[str, Any]) -> None:
            run["environment"]["locale"] = "ja"
            run["steps"] = [step for step in run["steps"] if step["transition"] != "save-failed.retry"]
            run["steps"][-1].update(
                {"result": "blocked", "landed": "save-failed", "evidence": "The connection control did not respond."}
            )
            run["outcome"] = "blocked"
            run.pop("success_evidence", None)

        after = self.copy_store(AFTER)
        self.edit_run(after, "after-pointer-offline", reconnect_blocked)
        result = self.compare(BEFORE, after)
        self.assertEqual(result["verdict"], "no-regression")
        self.assertEqual([item for item in result["improvements"] if item.get("layer") == "as-built"], [])
        later = next(item for item in result["uncomparable"] if item["run"] == "after-pointer-offline")
        withheld = {(item.get("improvement"), item["scenario"], item["if_counted"]) for item in later["withheld"]}
        self.assertLessEqual(
            {("expected-end-gained", "offline-at-save", "disappears"), ("recovery-gained", "offline-at-save", "disappears")},
            withheld,
        )

    def test_a_paired_run_still_decides_the_layer_result(self) -> None:
        # The same Japanese run, with a Japanese counterpart that is still blocked: a regression.
        with_run, _ = self.offline_save_succeeds_in_japanese()
        blocked = self.copy_store(BEFORE)
        self.edit_environment(blocked, "before-pointer-offline", locale="ja")
        result = self.compare(with_run, blocked, expected=1)
        self.assertEqual(
            {(item["regression"], item.get("layer")) for item in result["regressions"]},
            {
                ("expected-end-lost", "as-built"),
                ("recovery-lost", "as-built"),
                ("run-result-lost", None),
                ("run-outcome-lost", None),
            },
        )
        self.assertEqual(result["uncomparable"], [])
        self.assertEqual(result["runs"]["paired"], 4)

    # --- A run without a counterpart never hides a regression -------------

    @staticmethod
    def as_built_regressions(result: dict[str, Any]) -> dict[str, dict[str, Any]]:
        return {
            item["regression"]: item
            for item in result["regressions"]
            if item.get("layer") == "as-built" and item["journey"] == "log-workout" and item["scenario"] == "offline-at-save"
        }

    def test_an_unpaired_run_does_not_hide_a_regression_between_paired_runs(self) -> None:
        # Paired English runs: Try again reached the summary before and is blocked after.
        # The later side adds a Japanese run that reached it, with no earlier Japanese run.
        before = self.copy_store(BEFORE)
        self.edit_run(before, "before-pointer-offline", retry_succeeds)
        after = self.copy_store(BEFORE)

        def japanese_retry_succeeds(run: dict[str, Any]) -> None:
            run["environment"]["locale"] = "ja"
            run["recorded_at"] = "2026-11-15"
            retry_succeeds(run)

        self.add_run(after, after.parent / "runs" / "before-pointer-offline.run.json", "offline-ja", japanese_retry_succeeds)
        result = self.compare(before, after, expected=1)
        self.assertEqual(result["verdict"], "regression")
        self.assertEqual(result["runs"]["paired"], 4)
        lost = self.as_built_regressions(result)
        self.assertLessEqual({"expected-end-lost", "recovery-lost"}, set(lost))
        for kind in ("expected-end-lost", "recovery-lost"):
            self.assertTrue(lost[kind]["critical"], msg=lost[kind])
            self.assertEqual(lost[kind]["contradicted_by_uncomparable"], ["offline-ja"], msg=lost[kind])
        # The regression is reported, so it is not also withheld.
        [entry] = result["uncomparable"]
        self.assertEqual((entry["side"], entry["run"], entry["locale"]), ("after", "offline-ja", "ja"))
        self.assertFalse(any(item.get("regression") for item in entry["withheld"]), msg=entry["withheld"])

    def test_only_the_runs_that_change_the_layer_are_named(self) -> None:
        # Repro A plus a second unpaired run in Korean that is still blocked at Try again.
        # It agrees with the paired regression, so it neither contradicts it nor withholds anything.
        before = self.copy_store(BEFORE)
        self.edit_run(before, "before-pointer-offline", retry_succeeds)
        after = self.copy_store(BEFORE)
        source = after.parent / "runs" / "before-pointer-offline.run.json"

        def japanese_retry_succeeds(run: dict[str, Any]) -> None:
            run["environment"]["locale"] = "ja"
            run["recorded_at"] = "2026-11-15"
            retry_succeeds(run)

        self.add_run(after, source, "offline-ja", japanese_retry_succeeds)
        self.add_run(after, source, "offline-ko", lambda run: run["environment"].update(locale="ko"))

        lost = self.compare(before, after, expected=1)
        regressions = self.as_built_regressions(lost)
        for kind in ("expected-end-lost", "recovery-lost"):
            self.assertEqual(regressions[kind]["contradicted_by_uncomparable"], ["offline-ja"], msg=regressions[kind])

        # The other way round, the gains on the paired runs are withheld under the Japanese run only.
        gained = self.compare(after, before)
        entries = {entry["run"]: entry for entry in gained["uncomparable"]}
        self.assertEqual(set(entries), {"offline-ja", "offline-ko"})
        self.assertLessEqual(
            {("expected-end-gained", "disappears"), ("recovery-gained", "disappears")},
            {(item.get("improvement"), item["if_counted"]) for item in entries["offline-ja"]["withheld"]},
        )
        self.assertEqual(entries["offline-ko"]["withheld"], [])
        self.assertEqual(gained["withheld_unattributed"], [])

    def test_an_unpaired_run_does_not_turn_a_regression_on_map_evidence_into_no_regression(self) -> None:
        # The later map loses the evidence for Try again and Discard after a failed save.
        # Its only offline run was recorded in Japanese, and no earlier offline run exists.
        def evidence_lost(flow: dict[str, Any]) -> None:
            for transition in flow["transitions"]:
                if transition["id"] in ("save-failed.retry", "save-failed.discard"):
                    transition["evidence"] = {"state": "unknown", "note": "Not inspected in this revision."}

        paired_runs = {"after-pointer-default", "after-keyboard-default", "after-pointer-discard", "after-pointer-reps-left-empty"}
        before = self.copy_store(AFTER, keep=paired_runs)
        without_run = self.copy_store(AFTER, keep=paired_runs)
        self.edit_map(without_run, evidence_lost)
        with_run = self.copy_store(AFTER)
        self.edit_map(with_run, evidence_lost)
        self.edit_environment(with_run, "after-pointer-offline", locale="ja")

        control = self.compare(before, without_run, expected=1)
        expected = {"expected-end-lost", "dead-end-added", "recovery-lost"}
        self.assertLessEqual(expected, set(self.as_built_regressions(control)))

        result = self.compare(before, with_run, expected=1)
        self.assertEqual(result["verdict"], "regression")
        self.assertEqual(result["runs"]["paired"], 4)
        lost = self.as_built_regressions(result)
        self.assertLessEqual(expected, set(lost))
        for kind in expected:
            self.assertTrue(lost[kind]["critical"], msg=lost[kind])
            self.assertEqual(lost[kind]["contradicted_by_uncomparable"], ["after-pointer-offline"], msg=lost[kind])

    def test_a_regression_that_rests_on_an_unpaired_run_stays_withheld(self) -> None:
        # The reverse of the rule above: an unpaired run cannot create a regression either.
        with_run, without_run = self.offline_save_succeeds_in_japanese()
        result = self.compare(with_run, without_run)
        self.assertEqual(result["regressions"], [])
        [entry] = result["uncomparable"]
        self.assertTrue(all(item["if_counted"] == "appears" for item in entry["withheld"] if item.get("regression")))

    def test_a_moved_result_is_listed_only_under_runs_on_the_side_that_moves_it(self) -> None:
        # From the command line every moved result has a run on its side whose latest
        # step results change that side's as-built layer, so the attribution step is
        # exercised directly with a run on each side and results moved by either side.
        module = load_compare_module()

        def entry(side: str, runs: list[str], locale: str) -> dict[str, Any]:
            conditions = {"journey": "log-workout", "scenario": "default", "input": "pointer", "viewport": "390x844"}
            return {"side": side, "run": runs[-1], "runs": runs, **conditions, "locale": locale, "withheld": []}

        later = entry("after", ["after-ja-1", "after-ja-2"], "ja")
        earlier = entry("before", ["before-ko"], "ko")
        where = {"journey": "log-workout", "scenario": "default", "layer": "as-built", "critical": True}
        by_later = {"improvement": "dead-end-removed", **where, "subject": "more-menu"}
        by_earlier = {"change": "route-changed", **where, "before": ["a"], "after": ["b"]}
        by_both = {"improvement": "recovery-gained", **where, "subject": "save-failed"}
        lost_by_later = {"regression": "expected-end-lost", **where, "expect": "success"}
        lost_by_earlier = {"regression": "dead-end-added", **where, "subject": "set-error"}
        key = module.finding_key
        one_side = {
            # The keys each side's runs alone would report.
            "before": {key(by_earlier), key(by_both), key(lost_by_later)},
            "after": {key(by_later), key(by_both), key(lost_by_earlier)},
        }
        moved = [
            (by_later, "appears"),
            (by_earlier, "appears"),
            (by_both, "disappears"),
            (lost_by_later, "disappears"),
            (lost_by_earlier, "disappears"),
        ]
        # Only the later run changes which transitions its side's as-built layer uses.
        sources = {"before": {}, "after": {module.entry_conditions(later): ["after-ja-2"]}}

        left_out, contradicted, unattributed = module.attribute(moved, one_side, sources, [earlier, later])

        self.assertEqual(
            [(item.get("improvement"), item["if_counted"]) for item in later["withheld"]],
            [("dead-end-removed", "appears"), ("recovery-gained", "disappears")],
        )
        # Nothing on the earlier side changes its layer, so no result is listed under its run,
        # and the result its side moves is listed once at the top level.
        self.assertEqual(earlier["withheld"], [])
        self.assertEqual([(item["change"], item["if_counted"]) for item in unattributed], [("route-changed", "appears")])
        # Only a result that holds without the runs is left out of the report; regressions never are.
        self.assertEqual(left_out, {key(by_both)})
        self.assertEqual(contradicted[key(lost_by_later)], ["after-ja-2"])
        # With no run singled out on its side, a kept regression names every run on that side.
        self.assertEqual(contradicted[key(lost_by_earlier)], ["before-ko"])

    # --- Every run under one set of conditions is named --------------------

    def test_an_uncomparable_entry_names_every_run_under_its_conditions(self) -> None:
        after = self.copy_store(AFTER)
        self.edit_environment(after, "after-keyboard-default", locale="ja")

        def again(run: dict[str, Any]) -> None:
            run["environment"]["locale"] = "ja"
            run["recorded_at"] = "2026-11-15"

        self.add_run(after, after.parent / "runs" / "after-keyboard-default.run.json", "after-keyboard-default-again", again)
        result = self.compare(BEFORE, after)
        later = [item for item in result["uncomparable"] if item["side"] == "after" and item["input"] == "keyboard"]
        self.assertEqual(len(later), 1, msg=later)
        self.assertEqual(later[0]["run"], "after-keyboard-default-again")
        self.assertEqual(later[0]["runs"], ["after-keyboard-default", "after-keyboard-default-again"])
        # The count is of sets of conditions, not of run files.
        self.assertEqual(result["runs"]["after"], 6)
        earlier = next(item for item in result["uncomparable"] if item["run"] == "before-keyboard-default")
        self.assertEqual(earlier["runs"], ["before-keyboard-default"])

    # --- Coverage counts --------------------------------------------------

    def test_counts_show_when_no_run_was_paired(self) -> None:
        before = self.copy_store(BEFORE, keep={"before-pointer-default"})
        after = self.copy_store(AFTER, keep={"after-pointer-reps-left-empty"})
        result = self.compare(before, after)
        self.assertEqual(result["runs"], {"before": 1, "after": 1, "paired": 0, "uncomparable": 2})
        self.assertTrue(
            any(
                "runs.paired is zero" in line and "only to the maps and their static evidence" in line
                for line in result["limits"]
            ),
            msg=result["limits"],
        )

        maps_only = self.compare(BEFORE, AFTER, "--no-runs")
        self.assertEqual(maps_only["runs"], {"before": 0, "after": 0, "paired": 0, "uncomparable": 0})
        self.assertEqual(maps_only["uncomparable"], [])

    # --- Comparing with an earlier commit in one store ---------------------

    def shared_store(self) -> tuple[Path, Path]:
        """The recipe in references/analysis.md: runs of both revisions in one store, the earlier map outside it."""
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        root = Path(directory.name)
        store = root / "project" / "ux-flows"
        (store / "runs").mkdir(parents=True)
        shutil.copy(AFTER, store / AFTER.name)
        for map_path in (BEFORE, AFTER):
            for path in (map_path.parent / "runs").glob("*.run.json"):
                shutil.copy(path, store / "runs" / path.name)
        earlier = root / "outside" / BEFORE.name
        earlier.parent.mkdir()
        shutil.copy(BEFORE, earlier)
        return earlier, store / AFTER.name

    def test_the_earlier_commit_recipe_works_on_one_shared_store(self) -> None:
        earlier, later = self.shared_store()
        runs = str(later.parent / "runs")
        revisions = ("--before-revision", "flow-app-before", "--after-revision", "flow-app-after")
        result = self.compare(earlier, later, "--before-runs", runs, *revisions)
        self.assertEqual(result["verdict"], "no-regression")
        self.assertEqual({summary(item, "improvement") for item in result["improvements"]}, FIXTURE_IMPROVEMENTS)
        self.assertEqual(result["runs"], {"before": 4, "after": 5, "paired": 4, "uncomparable": 1})

        # Without the revision filter, the earlier runs are checked against the later map and refused.
        refused = self.run_script("compare_flows.py", str(earlier), str(later), "--before-runs", runs, expected=2)
        self.assertIn("do not match the map", refused.stderr)

    def test_the_revision_filter_keeps_a_baseline_recorded_at_another_revision(self) -> None:
        earlier, later = self.shared_store()
        runs = later.parent / "runs"
        older = json.loads((runs / "before-pointer-default.run.json").read_text(encoding="utf-8"))
        older.update({"run": "older-pointer-default", "revision": "flow-app-older", "recorded_at": "2026-11-01"})
        (runs / "older-pointer-default.run.json").write_text(json.dumps(older, ensure_ascii=False), encoding="utf-8")
        flow = json.loads(earlier.read_text(encoding="utf-8"))
        flow["journeys"][0]["baseline_run"] = "older-pointer-default"
        earlier.write_text(json.dumps(flow, ensure_ascii=False), encoding="utf-8")
        revisions = ("--before-revision", "flow-app-before", "--after-revision", "flow-app-after")

        result = self.compare(earlier, later, "--before-runs", str(runs), *revisions)
        self.assertEqual(result["runs"]["before"], 4)
        self.assertEqual(result["verdict"], "no-regression")

        # A baseline that names no run in the store is still refused.
        flow["journeys"][0]["baseline_run"] = "missing-run"
        earlier.write_text(json.dumps(flow, ensure_ascii=False), encoding="utf-8")
        refused = self.run_script(
            "compare_flows.py", str(earlier), str(later), "--before-runs", str(runs), *revisions, expected=2
        )
        self.assertIn("has no recorded run", refused.stderr)


class FlowAnalysisConditionTests(FlowStoreTestCase):
    """analyze_flow.py keeps the latest step result per journey, scenario, input, viewport, and locale."""

    def keyboard_blocked_in_japanese(self) -> Path:
        """The after store plus an earlier Japanese keyboard run that was blocked at Add set."""
        store = self.copy_store(AFTER)
        run = json.loads((BEFORE.parent / "runs" / "before-keyboard-default.run.json").read_text(encoding="utf-8"))
        run.update({"run": "after-keyboard-default-ja", "revision": "flow-app-after", "recorded_at": "2026-11-13"})
        run["environment"]["locale"] = "ja"
        (store.parent / "runs" / "after-keyboard-default-ja.run.json").write_text(
            json.dumps(run, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        return store

    def test_a_later_run_in_another_locale_does_not_hide_a_blocked_step(self) -> None:
        analysis = self.analyze(self.keyboard_blocked_in_japanese())
        add_set = next(item for item in analysis["transitions"] if item["id"] == "workout.add-set")
        self.assertEqual(add_set["parity"], "drift")
        self.assertEqual(add_set["latest_by_input"], {"keyboard": "blocked", "pointer": "reached"})
        self.assertEqual(
            {(item["input"], item["scenario"], item["locale"], item["result"]) for item in add_set["latest_by_conditions"]},
            {
                ("keyboard", "default", "en", "reached"),
                ("keyboard", "default", "ja", "blocked"),
                ("pointer", "default", "en", "reached"),
                ("pointer", "offline-at-save", "en", "reached"),
                ("pointer", "reps-left-empty", "en", "reached"),
            },
        )
        self.assertEqual(analysis["parity"]["drift"], 1)

        [drift] = [signal for signal in analysis["signals"] if signal["signal"] == "run-drift"]
        self.assertEqual((drift["subjects"], drift["working"], drift["broken"]), (["workout.add-set"], [], ["keyboard"]))
        self.assertEqual(
            drift["conditions"], [{"journey": "log-workout", "scenario": "default", "viewport": "390x844", "locale": "ja"}]
        )
        self.assertEqual(drift["route_to"], "check-accessibility")
        self.assertIn("ja", drift["summary"])

        # The step still exists in the product: a run reached it in English.
        default = next(item for item in analysis["journeys"][0]["scenarios"] if item["id"] == "default")
        self.assertIn("workout.add-set", default["as_built"]["route"])

    def test_a_later_run_at_another_viewport_does_not_hide_a_blocked_step(self) -> None:
        store = self.keyboard_blocked_in_japanese()
        self.edit_run(store, "after-keyboard-default-ja", lambda run: run["environment"].update(locale="en", viewport="1280x800"))
        analysis = self.analyze(store)
        add_set = next(item for item in analysis["transitions"] if item["id"] == "workout.add-set")
        self.assertEqual(add_set["parity"], "drift")
        [drift] = [signal for signal in analysis["signals"] if signal["signal"] == "run-drift"]
        self.assertEqual(drift["conditions"][0]["viewport"], "1280x800")
        self.assertIn("viewport 1280x800", drift["summary"])

    def test_a_later_run_in_another_scenario_does_not_hide_a_blocked_step(self) -> None:
        # The only offline run was blocked at Add set; later default and reps-left-empty runs reached it.
        store = self.copy_store(
            AFTER,
            keep={"after-pointer-default", "after-keyboard-default", "after-pointer-discard", "after-pointer-reps-left-empty"},
        )
        run = json.loads((AFTER.parent / "runs" / "after-pointer-offline.run.json").read_text(encoding="utf-8"))
        run["steps"] = run["steps"][:2]
        run["steps"][1].update({"result": "blocked", "landed": "workout", "evidence": "The Add set button did not respond."})
        run.update({"run": "after-pointer-offline-blocked", "recorded_at": "2026-11-13", "outcome": "blocked"})
        run.pop("success_evidence", None)
        (store.parent / "runs" / "after-pointer-offline-blocked.run.json").write_text(
            json.dumps(run, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        analysis = self.analyze(store)
        add_set = next(item for item in analysis["transitions"] if item["id"] == "workout.add-set")
        self.assertEqual(add_set["parity"], "drift")
        self.assertEqual(add_set["latest_by_input"]["pointer"], "blocked")
        [drift] = [signal for signal in analysis["signals"] if signal["signal"] == "run-drift"]
        self.assertEqual((drift["subjects"], drift["broken"]), (["workout.add-set"], ["pointer"]))
        self.assertEqual(drift["conditions"][0]["scenario"], "offline-at-save")

    def test_the_page_names_the_conditions_where_results_differ(self) -> None:
        page = self.run_script("render_flow.py", str(self.keyboard_blocked_in_japanese())).stdout
        self.assertIn("BLOCKED · KEYBOARD", page)
        self.assertIn("keyboard · ja: blocked", page)
        self.assertIn("keyboard · en: reached", page)
        # An input whose results agree under every condition keeps one line.
        self.assertIn("pointer: reached", page)
        self.assertNotIn("pointer · en", page)

    def test_drift_compares_inputs_only_under_the_same_conditions(self) -> None:
        # Pointer reached Add set only in English; the Japanese keyboard block is not "reached with pointer".
        analysis = self.analyze(self.keyboard_blocked_in_japanese())
        [drift] = [signal for signal in analysis["signals"] if signal["signal"] == "run-drift"]
        self.assertEqual(drift["working"], [])
        # In the bundled before store, both inputs ran under the same conditions.
        before = self.analyze(BEFORE)
        keyboard = next(
            signal for signal in before["signals"] if signal["signal"] == "run-drift" and signal["broken"] == ["keyboard"]
        )
        self.assertEqual(keyboard["working"], ["pointer"])
        self.assertEqual(keyboard["summary"], "The expected state was reached with pointer input but not with keyboard input.")


if __name__ == "__main__":
    unittest.main()
