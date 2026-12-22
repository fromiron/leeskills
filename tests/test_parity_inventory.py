#!/usr/bin/env python3
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SKILL = Path(__file__).resolve().parents[1] / "skills" / "compare-action-outcomes"
EXAMPLE = Path("assets/inventory-example.json")


class ParityInventoryTests(unittest.TestCase):
    def run_cli(self, path: Path) -> subprocess.CompletedProcess:
        return subprocess.run(
            [sys.executable, "scripts/group_inventory.py", str(path)],
            cwd=SKILL,
            capture_output=True,
            encoding="utf-8",
        )

    def run_input(self, raw: str) -> subprocess.CompletedProcess:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "inventory.json"
            path.write_text(raw, encoding="utf-8")
            return self.run_cli(path)

    def test_example_keeps_screen_evidence_and_same_name_declarations_separate(self):
        result = self.run_cli(EXAMPLE)
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(report["revision"], "demo-r7")
        self.assertEqual(report["counts"], {
            "definitions": 2, "call_sites": 4, "screens": 3, "exercised_scenarios": 2,
        })
        self.assertEqual([(g["definition_id"], g["action"]) for g in report["groups"]], [
            ("projects/dialogs#RenameDialog", "cancel"),
            ("projects/dialogs#RenameDialog", "save"),
            ("teams/dialogs#RenameDialog", "save"),
        ])
        cancel, save, _ = report["groups"]
        self.assertEqual(cancel["calls"][0]["exercised_scenario_ids"], [])
        self.assertEqual([
            (c["call_site_id"], c["screen_id"], c["exercised_scenario_ids"])
            for c in save["calls"]
        ], [
            ("header#rename", "board", ["keyboard-conflict", "pointer-conflict"]),
            ("header#rename", "editor", None),
            ("sidebar#rename", "board", ["pointer-conflict"]),
        ])
        self.assertEqual(len(report["unresolved"]), 1)
        self.assertEqual(report["unresolved"][0]["call_site_id"], "toolbar#slot")

    def test_reordered_observations_merge_only_on_resolved_pairs(self):
        call = {"definition_id": "A", "action": "save", "call_site_id": "X", "screen_id": "Y"}
        calls = [
            call,
            {**call, "exercised_scenario_ids": ["b", "a", "b"]},
            {**call, "exercised_scenario_ids": ["c"]},
            {"unresolved_reason": "Unknown route", "definition_id": "B"},
            {"unresolved_reason": "Dynamic target", "screen_id": "Z",
             "exercised_scenario_ids": ["d"]},
        ]
        raw = json.dumps({"revision": "r1", "calls": calls})
        first = self.run_input(raw)
        self.assertEqual(first.returncode, 0, first.stderr)
        report = json.loads(first.stdout)
        self.assertEqual(report["counts"], {
            "definitions": 2, "call_sites": 1, "screens": 2, "exercised_scenarios": 4,
        })
        self.assertEqual(len(report["groups"]), 1)
        self.assertEqual(report["groups"][0]["calls"], [
            {"call_site_id": "X", "screen_id": "Y", "exercised_scenario_ids": ["a", "b", "c"]}
        ])
        self.assertEqual(
            {row["unresolved_reason"] for row in report["unresolved"]},
            {"Unknown route", "Dynamic target"},
        )
        calls[1]["exercised_scenario_ids"] = ["a", "b"]
        second = self.run_input(json.dumps({"calls": calls[::-1], "revision": "r1"}))
        self.assertEqual(second.returncode, 0, second.stderr)
        self.assertEqual(second.stdout, first.stdout)

    def test_bad_input_explains_the_error_without_a_partial_report(self):
        for raw, message in [
            ('{"revision":', "line 1"),
            ('{"calls":[]}', "revision"),
            ('{"revision":"r","calls":{}}', "calls"),
            ('{"revision":"r","calls":[{}]}', "unresolved_reason"),
            ('{"revision":"r","calls":[{"unresolved_reason":" " }]}', "calls[0].unresolved_reason"),
            ('{"revision":"r","calls":[{"definition_id":4}]}', "calls[0].definition_id"),
            ('{"revision":"r","calls":[{"unresolved_reason":"slot","exercised_scenario_ids":[1]}]}',
             "calls[0].exercised_scenario_ids[0]"),
        ]:
            with self.subTest(raw=raw):
                result = self.run_input(raw)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(message, result.stderr)
                self.assertEqual(result.stdout, "")
                self.assertNotIn("Traceback", result.stderr)


if __name__ == "__main__":
    unittest.main()
