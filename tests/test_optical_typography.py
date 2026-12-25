#!/usr/bin/env python3
"""Tests for the optical typography and text-box trimming guidance."""

from __future__ import annotations

import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VISUALS = ROOT / "skills" / "review-visuals"
COMPONENTS = ROOT / "skills" / "review-components"
VERIFY = ROOT / "skills" / "verify-changes"
HEADING = "### Optical typography and text-box trimming"


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def load_json(path: Path):
    return json.loads(read(path))


def flat(text: str) -> str:
    return " ".join(text.split())


def section(text: str, heading: str) -> str:
    body = text.split(heading, 1)[1]
    level = heading.split(" ", 1)[0]
    return flat(body.split(f"\n{level} ", 1)[0].split("\n## ", 1)[0])


class OpticalTypographyGuidanceTests(unittest.TestCase):
    def test_budget_rules_define_the_default_and_its_four_guardrails(self) -> None:
        rules = read(VISUALS / "references" / "budget-rules.md")
        typography = rules.split("## Type roles and typography context", 1)[1].split("\n## ", 1)[0]
        self.assertIn(HEADING, typography)
        text = section(rules, HEADING)
        for phrase in (
            "text-box: trim-both cap alphabetic;",
            "negative margins, magic-number offsets, or asymmetric padding",
            "Keep the project's spacing tokens",
            "does not apply to or propagate through flex, grid, or table formatting contexts",
            "Never set it in a global reset",
            "long-form body copy",
            "Trim that space by default on short display text",
            "Decorative and display text",
            "Do not report untrimmed body copy, truncated text, or editable fields",
            "`overflow: hidden`",
            "ellipsis truncation",
            "Hangul, kana, and kanji",
            "rendered specimens",
            "`@supports (text-box: trim-both cap alphabetic)`",
            "normal fallback, not a broken layout or a defect by itself",
        ):
            self.assertIn(phrase, text)
        iconography = section(rules, "## Iconography and icon-text pairing")
        self.assertIn("(#optical-typography-and-text-box-trimming)", iconography)

    def test_skill_points_to_the_subsection(self) -> None:
        skill = read(VISUALS / "SKILL.md")
        self.assertIn(
            "](references/budget-rules.md#optical-typography-and-text-box-trimming)", skill
        )

    def test_workflow_carries_the_default_without_the_visual_skill(self) -> None:
        text = flat(read(ROOT / "skills" / "design-workflow" / "references" / "composition-map.md"))
        for phrase in (
            "Trim short display text with `text-box: trim-both cap alphabetic` by default",
            "never in a global reset or on a flex or grid wrapper",
        ):
            self.assertIn(phrase, text)

    def test_component_rules_keep_target_size(self) -> None:
        rules = read(COMPONENTS / "references" / "contract-rules.md")
        iconography = section(rules, "## Semantic color and iconography")
        for phrase in ("`text-box-trim`", "`min-height` and `min-width`", "wrapped labels"):
            self.assertIn(phrase, iconography)

    def test_typography_context_test_covers_text_box(self) -> None:
        tests = read(VERIFY / "references" / "verification-tests.md")
        text = section(tests, "## 15. Typography context test")
        for phrase in (
            "`text-box` trimming is in scope",
            "`en`, `ko`, and `ja`",
            "descenders",
            "accented capitals",
            "ellipsis truncation",
            "without `text-box` support",
            "interactive target size",
            "`unknown` when nothing was rendered",
        ):
            self.assertIn(phrase, text)

    def test_fixture_contrasts_offsets_with_targeted_trimming(self) -> None:
        fixture = read(ROOT / "evals" / "fixtures" / "optical-card-spacing.html")
        self.assertIn(".current h2 { margin: -6px", fixture)
        self.assertIn("text-box: trim-both cap alphabetic", fixture)
        # Both cards truncate the customer line; only the proposed card trims it,
        # so trimming is the one difference behind the clipped descenders.
        self.assertRegex(fixture, r"\.card \.customer \{[^}]*overflow: hidden[^}]*text-overflow: ellipsis")
        self.assertRegex(fixture, r"\.proposed \.customer \{[^}]*text-box: trim-both cap alphabetic")
        self.assertNotIn(".current .customer", fixture)
        # The card grid fits a 320px viewport.
        self.assertIn("minmax(min(18rem, 100%), 1fr)", fixture)
        self.assertIn('lang="ko"', fixture)
        self.assertIn('lang="ja"', fixture)
        self.assertNotRegex(fixture, r"(?m)^\s*\*\s*\{[^}]*text-box")
        self.assertNotRegex(fixture, r'(?:src|href)=["\']https?://')

    def test_default_check_fixture_covers_each_status(self) -> None:
        fixture = read(ROOT / "evals" / "fixtures" / "untrimmed-display-text.html")
        self.assertRegex(fixture, r"h1, h2 \{[^}]*text-box: trim-both cap alphabetic")
        self.assertRegex(fixture, r"button \{ display: inline-flex[^}]*text-box: trim-both cap alphabetic")
        # Only the headings and the flex button declare a trim.
        self.assertEqual(fixture.count("text-box:"), 2)
        self.assertRegex(fixture, r"\.depot \{[^}]*overflow: hidden")
        self.assertNotRegex(fixture, r'(?:src|href)=["\']https?://')

    def test_evals_triggers_and_routing_cover_the_rule(self) -> None:
        visual_evals = {e["id"] for e in load_json(VISUALS / "evals" / "evals.json")["evals"]}
        self.assertTrue({"optical-text-box-trim", "text-box-default-check", "text-box-global-reset"} <= visual_evals)
        verify_evals = {e["id"]: e for e in load_json(VERIFY / "evals" / "evals.json")["evals"]}
        self.assertTrue({"verify-text-box-trim", "verify-text-box-global-reset"} <= set(verify_evals))
        # A prose review must not fail for lacking a structured-report test id.
        self.assertIn("a prose review satisfies this", verify_evals["verify-text-box-trim"]["assertions"][0])

        triggers = {t["id"]: t for t in load_json(VISUALS / "evals" / "trigger_queries.json")}
        for language in ("en", "ko", "ja"):
            self.assertTrue(triggers[f"{language}-positive-7"]["should_trigger"])
            self.assertFalse(triggers[f"{language}-negative-5"]["should_trigger"])

        routing = load_json(ROOT / "evals" / "catalog-routing.json")
        case = next(c for c in routing["cases"] if c["id"] == "optical-text-box-trim")
        self.assertEqual(case["primary_skills"], ["review-visuals"])
        self.assertEqual(
            case["allowed_secondary"],
            ["review-components", "check-accessibility", "verify-changes"],
        )
        self.assertTrue(set(case["forbidden_actions"]) <= set(routing["forbidden_action_vocabulary"]))
        self.assertIn("evals/fixtures/optical-card-spacing.html", case["fixtures"])


if __name__ == "__main__":
    unittest.main()
