#!/usr/bin/env python3
"""Tests for the relationship guidance added to the visual, audit, motion,
component, and structure references: color ramps, identity anchors, proximity,
type roles, CJK text, timing, data display, and forced colors."""

from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VISUALS = ROOT / "skills" / "review-visuals"
AUDIT = ROOT / "skills" / "audit-design"
MOTION = ROOT / "skills" / "review-motion"
COMPONENTS = ROOT / "skills" / "review-components"
STRUCTURE = ROOT / "skills" / "plan-structure"

BUDGET = VISUALS / "references" / "budget-rules.md"
DATA = VISUALS / "references" / "data-display.md"
RUBRIC = AUDIT / "references" / "rubric.md"
CATALOG = AUDIT / "references" / "generic-default-catalog.md"
MOTION_RULES = MOTION / "references" / "motion-rules.md"
CONTRACT = COMPONENTS / "references" / "contract-rules.md"
PATTERNS = STRUCTURE / "references" / "patterns.md"
VISUALS_SKILL = VISUALS / "SKILL.md"
CHECKLIST = ROOT / "skills" / "check-accessibility" / "references" / "wcag-checklist.md"


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def flat(text: str) -> str:
    return " ".join(text.split())


def raw_section(text: str, heading: str) -> str:
    """The body of a heading up to the next heading of the same or higher level."""
    if f"\n{heading}\n" not in f"\n{text}":
        raise AssertionError(f"missing heading: {heading}")
    body = text.split(f"{heading}\n", 1)[1]
    level = heading.split(" ", 1)[0]
    stops = [f"\n{'#' * size} " for size in range(1, len(level) + 1)]
    end = min((body.find(stop) for stop in stops if stop in body), default=len(body))
    return body[:end]


def section(text: str, heading: str) -> str:
    return flat(raw_section(text, heading))


def slug(heading: str) -> str:
    """GitHub's heading anchor: lowercase, punctuation other than '-' and '_' dropped."""
    return re.sub(r"[^\w\- ]", "", heading.strip().lower()).replace(" ", "-")


def heading_slugs(text: str) -> set[str]:
    return {slug(heading) for heading in re.findall(r"(?m)^#{1,6} (.+)$", text)}


def bullet(text: str, name: str) -> str:
    """One bolded catalog or rule entry, up to the next list item or heading."""
    start = text.index(f"**{name}**")
    rest = text[start:]
    ends = [rest.find(stop) for stop in ("\n- ", "\n#", "\n\n") if rest.find(stop) > 0]
    return flat(rest[: min(ends)] if ends else rest)


class LocalAnchorTests(unittest.TestCase):
    """Every link with an anchor in the changed references resolves."""

    def test_anchors_resolve(self) -> None:
        paths = (BUDGET, DATA, MOTION_RULES, CONTRACT, RUBRIC, CATALOG, PATTERNS, VISUALS_SKILL)
        for path in paths:
            text = read(path)
            for target, anchor in re.findall(r"\]\(([^)#\s]*)#([^)\s]+)\)", text):
                linked = path.parent / target if target else path
                self.assertTrue(linked.is_file(), msg=(path.name, target))
                self.assertIn(anchor, heading_slugs(read(linked)), msg=(path.name, anchor))

    def test_budget_contents_lists_the_new_subsections(self) -> None:
        rules = read(BUDGET)
        contents = raw_section(rules, "## Contents")
        for title in (
            "CJK and mixed-script text",
            "Ramp and context relationships",
            "Proximity ordering and alignment axes",
            "Boundaries and focus under forced colors",
        ):
            self.assertIn(f"\n### {title}\n", rules, msg=title)
            self.assertIn(f"[{title}](#{slug(title)})", contents, msg=title)

    def test_skill_routes_to_the_new_subsections_and_data_display(self) -> None:
        skill = read(VISUALS_SKILL)
        # The reading list runs from "read only the sections in scope" to the next heading.
        reading = re.split(r"read only the sections\s+in scope:", skill, maxsplit=1)[1]
        reading = reading.split("\n## ", 1)[0]
        for title in (
            "CJK and mixed-script text",
            "Ramp and context relationships",
            "Proximity ordering and alignment axes",
            "Boundaries and focus under forced colors",
        ):
            self.assertIn(f"](references/budget-rules.md#{slug(title)})", reading, msg=title)
        # data-display.md is reachable only through these links.
        self.assertIn("](references/data-display.md)", reading)
        self.assertIn("charts, data tables, metric tiles, or a dashboard", flat(reading))
        rules = read(BUDGET)
        self.assertIn("](data-display.md)", section(rules, "## Color").split("### ", 1)[0])
        exceptions = section(rules, "## Legitimate exceptions")
        self.assertIn("](data-display.md#series-color-and-contrast)", exceptions)


class ColorRampTests(unittest.TestCase):
    """Color gets relationship checks that never rewrite project values."""

    def test_ramp_section_sits_under_color(self) -> None:
        rules = read(BUDGET)
        color = rules.split("\n## Color\n", 1)[1].split("\n## ", 1)[0]
        self.assertIn("### Ramp and context relationships", color)

    def test_ramp_checks_are_relationships(self) -> None:
        text = section(read(BUDGET), "### Ramp and context relationships")
        for check in ("`order`", "`spacing`", "`temperature`", "`state derivation`", "`context`"):
            self.assertIn(check, text)
        for phrase in (
            "OKLCH",
            "not target values",
            "naming finding",
            "Unequal lightness steps",
            "read backwards",
            "steps lighter",
            "remapped pair",
            "values unchanged",
            "not a correction",
            "another system's step count",
            "stay the gate",
            "advisory",
        ):
            self.assertIn(phrase, text)
        for state in ("`measured`", "`observed`", "`unknown`"):
            self.assertIn(state, text)

    def test_no_universal_values(self) -> None:
        text = section(read(BUDGET), "### Ramp and context relationships")
        self.assertIsNone(re.search(r"\d+(?:\.\d+)?%|\bL\s*=", text))


class IdentityAnchorTests(unittest.TestCase):
    """Identity needs a traced source; the swap test stays inferred."""

    def test_full_credit_requires_a_traced_anchor_or_recorded_neutrality(self) -> None:
        category = raw_section(read(RUBRIC), "## 3. Visual entropy control — 15")
        full_credit = flat(category.split("Full credit requires:", 1)[1].split("\n\n", 2)[1])
        self.assertIn("identity anchor traces", full_credit)
        self.assertIn("deliberate decision", full_credit)
        # The swap test is not a required item, so it cannot set the category state.
        self.assertNotIn("swap", full_credit)

    def test_swap_test_is_inferred_and_never_a_hard_failure(self) -> None:
        text = section(read(RUBRIC), "## 3. Visual entropy control — 15")
        for phrase in (
            "without a traced source",
            "name and logo",
            "`inferred`",
            "never sets the category's evidence state",
            "`unknown_items`",
            "never creates a hard failure",
            "who or what made the artifact",
        ):
            self.assertIn(phrase, text)

    def test_rubric_maxima_match_the_scorer(self) -> None:
        rubric = read(RUBRIC)
        maxima = [int(value) for value in re.findall(r"(?m)^## \d+\. .+ — (\d+)$", rubric)]
        self.assertEqual(maxima, [20, 15, 15, 15, 10, 10, 10, 5])
        scorer = read(AUDIT / "scripts" / "score_audit.py")
        block = scorer.split("EXPECTED_MAX = {", 1)[1].split("}", 1)[0]
        self.assertEqual([int(value) for value in re.findall(r":\s*(\d+)", block)], maxima)

    def test_audit_example_score_is_unchanged(self) -> None:
        completed = subprocess.run(
            [
                sys.executable,
                str(AUDIT / "scripts" / "score_audit.py"),
                str(AUDIT / "assets" / "audit-example.json"),
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        )
        self.assertEqual(completed.returncode, 0, msg=completed.stderr)
        result = json.loads(completed.stdout)
        self.assertEqual(result["quality_score"], 50.5)
        self.assertEqual(result["slop_risk_score"], 49.5)
        self.assertEqual(result["verdict"], "redesign")

    def test_audit_example_records_the_untraced_identity_anchor(self) -> None:
        # The example has no brand guide or brief and no anchor traced to the
        # page, so the rubric puts the identity anchor in unknown_items.
        example = json.loads(read(AUDIT / "assets" / "audit-example.json"))
        self.assertNotIn("brief", " ".join(example["artifact"]["inspected"]))
        visual = example["categories"]["visual_entropy"]
        self.assertTrue(
            any(item.startswith("identity anchor") for item in visual["unknown_items"]),
            msg=visual["unknown_items"],
        )
        self.assertEqual(visual["score"], visual["max"] / 2)


class CatalogTests(unittest.TestCase):
    """GD-4, GD-8, GD-9: new catalog entries are review prompts."""

    def test_visual_system_entries(self) -> None:
        visual = raw_section(read(CATALOG), "## Visual system")
        for name in (
            "Library defaults presented as identity.",
            "Texture and effect fill.",
            "Decorative monospace.",
        ):
            self.assertIn(f"**{name}**", visual)
        library = bullet(visual, "Library defaults presented as identity.")
        self.assertIn("installed package version", library)
        self.assertIn("`inferred`", library)
        self.assertIn("on purpose", library)
        # A screenshot-only audit never names a library from appearance.
        self.assertIn("seen only in a rendering is at most `inferred`", library)
        self.assertIn("do not name a library from appearance alone", library)

    def test_header_limits_corpus_derivation_to_entries_with_a_corpus_note(self) -> None:
        header = flat(read(CATALOG).split("\n## ", 1)[0])
        self.assertIn('Entries with a "Corpus contrast" note were derived', header)
        self.assertIn("Entries without that note", header)
        self.assertNotIn("Each entry was derived", header)
        # Every entry added for this guidance has no corpus note, so the header
        # must not claim one for it.
        catalog = read(CATALOG)
        for name in (
            "Library defaults presented as identity.",
            "Texture and effect fill.",
            "Decorative monospace.",
            "One timing for everything.",
            "Unanchored metric tiles.",
            "Decorative chart form.",
        ):
            self.assertNotIn("Corpus contrast", bullet(catalog, name), msg=name)

    def test_decorative_monospace_spares_functional_counters(self) -> None:
        entry = bullet(read(CATALOG), "Decorative monospace.")
        self.assertIn("has to line up", entry)
        self.assertIn("`01 / 02`", entry)
        self.assertIn("are not this pattern", entry)
        self.assertNotIn("bracketed", entry)

    def test_typography_entries_judge_roles_not_named_typefaces(self) -> None:
        # Type is flagged by the role it plays, never by naming a typeface or a
        # font service as generic; a family name would read as a provenance or
        # taste claim the catalog cannot support.
        audit_text = read(CATALOG) + read(RUBRIC)
        families = re.compile(
            r"\b(?:Inter|Roboto|Open Sans|Poppins|Montserrat|Lato|Geist|Satoshi|"
            r"Space Grotesk|Space Mono|IBM Plex|JetBrains Mono|Plus Jakarta|Cal Sans|"
            r"DM Sans|Manrope|Helvetica|Arial|SF Pro|Noto)\b"
        )
        self.assertEqual(families.findall(audit_text), [])
        for service in ("Google Fonts", "Adobe Fonts", "fonts.googleapis.com"):
            self.assertNotIn(service, audit_text)
        typography = bullet(read(CATALOG), "Typography without identity.")
        self.assertIn("roles", typography)
        monospace = bullet(read(CATALOG), "Decorative monospace.")
        self.assertIn("have a role", monospace)

    def test_motion_and_data_entries(self) -> None:
        catalog = read(CATALOG)
        motion = raw_section(catalog, "## Motion")
        self.assertIn("**One timing for everything.**", motion)
        self.assertIn("`transition: all`", motion)
        data = raw_section(catalog, "## Data display")
        self.assertIn("Route remediation to `review-visuals`", data)
        self.assertIn("`verify-content`", data)
        self.assertIn("**Unanchored metric tiles.**", data)
        self.assertIn("period, baseline, or source", flat(data))
        self.assertIn("**Decorative chart form.**", data)
        self.assertIn("sorted bar chart or a table", flat(data))


class ProximityTests(unittest.TestCase):
    """Gaps are ordered by relationship level, without a ratio."""

    def test_proximity_sits_under_grouping_cues(self) -> None:
        rules = read(BUDGET)
        grouping = rules.split("\n## Grouping cues\n", 1)[1].split("\n## ", 1)[0]
        self.assertIn("### Proximity ordering and alignment axes", grouping)

    def test_proximity_and_alignment_rules(self) -> None:
        text = section(read(BUDGET), "### Proximity ordering and alignment axes")
        for phrase in (
            "equal to or larger than its outer gap",
            "space above is not larger",
            "nearer to another field",
            "several relationship levels",
            "`getBoundingClientRect()`, are `measured`",
            "still includes their half-leading",
            "ink edges",
            "declarations are `inferred`",
            "on purpose",
            "Do not prescribe a fixed spacing ratio between levels",
            "alignment axes",
            "needs a reason",
        ):
            self.assertIn(phrase, text)
        self.assertIsNone(re.search(r"\d+\s?px", text))


class TypeRoleTests(unittest.TestCase):
    """Adjacent roles, figures, axes, and fluid sizes are recorded."""

    def type_section(self) -> str:
        rules = read(BUDGET)
        typography = rules.split("## Type roles and typography context", 1)[1]
        return flat(typography.split("\n### ", 1)[0])

    def test_adjacent_roles_are_distinguished(self) -> None:
        text = self.type_section()
        for phrase in (
            "adjacent roles",
            "size ratio",
            "side-by-side specimen",
            "modular ratio",
            "design hypotheses",
        ):
            self.assertIn(phrase, text)

    def test_figures_axes_and_fluid_sizes(self) -> None:
        text = self.type_section()
        for phrase in (
            "lining or oldstyle",
            "tabular figures",
            "variable axes",
            "`font-optical-sizing`",
            "optical-size axis",
            "`rem` or `em` term",
            "`clamp(<rem>, <rem> + <vw>, <rem>)`",
            "viewport units alone",
            "necessary but not sufficient",
            "`check-accessibility`",
        ):
            self.assertIn(phrase, text)


class CjkTextTests(unittest.TestCase):
    """Korean, Japanese, and mixed-script typesetting checks."""

    HEADING = "### CJK and mixed-script text"

    def test_section_follows_the_optical_section_inside_type_roles(self) -> None:
        rules = read(BUDGET)
        typography = rules.split("## Type roles and typography context", 1)[1].split("\n## ", 1)[0]
        self.assertIn(self.HEADING, typography)
        self.assertLess(
            typography.index("### Optical typography and text-box trimming"),
            typography.index(self.HEADING),
        )

    def test_checks(self) -> None:
        text = section(read(BUDGET), self.HEADING)
        for phrase in (
            "`word-break: keep-all`",
            "`overflow-wrap: break-word`",
            "min-content width",
            "`line-break`",
            "Under `strict`",
            "one character alone",
            "`word-break: auto-phrase`",
            "progressive enhancements",
            "rendered result",
            "own `lang`",
            "3.1.2",
            "letter spacing per script",
            "monospace stack",
            "`font-synthesis: none`",
            "`text-emphasis`",
            "`size-adjust`",
            "per-element font sizes",
            "full-width",
            "Japanese only",
            "universal line-height",
        ):
            self.assertIn(phrase, text)

    def test_keep_all_pairs_with_break_word_not_anywhere(self) -> None:
        text = section(read(BUDGET), self.HEADING)
        korean = text.split("1. **Korean breaks between words.**", 1)[1].split("2. **", 1)[0]
        self.assertIn("Pair `keep-all` with `overflow-wrap: break-word`", korean)
        # `anywhere` lowers min-content width, so it is not offered as an equal choice.
        self.assertNotIn("`overflow-wrap: anywhere` or `break-word`", korean)
        # break-word leaves min-content width alone, so in a shrink-to-fit box the
        # URL still overflows; anywhere goes on the element holding the string.
        self.assertIn("on the element that holds the long", korean)
        self.assertIn("the string still overflows", korean)

    def test_examples_and_no_universal_values(self) -> None:
        text = section(read(BUDGET), self.HEADING)
        for example in ("디자인 시스 / 템", "フォン / ト", "ー", "。、」", "（）？！："):
            self.assertIn(example, text)
        # No leading or tracking value becomes a rule.
        self.assertIsNone(
            re.search(r"line-height:\s*\d|letter-spacing:\s*-?\d|(?<![\d.])1\.\d(?![\d.])", text)
        )

    def test_contract_rules_point_to_the_section(self) -> None:
        rules = read(CONTRACT)
        content = flat(rules.split("## Content and localization", 1)[1].split("\n### ", 1)[0])
        self.assertIn("line breaking in each script", content)
        self.assertIn("CJK and mixed-script text", content)


class ForcedColorsTests(unittest.TestCase):
    """Boundaries and focus survive forced colors; a guardrail, not conformance."""

    def test_budget_rules(self) -> None:
        rules = read(BUDGET)
        grouping = rules.split("\n## Grouping cues\n", 1)[1].split("\n## ", 1)[0]
        self.assertIn("### Boundaries and focus under forced colors", grouping)
        text = section(rules, "### Boundaries and focus under forced colors")
        for phrase in (
            "`forced-colors: active`",
            "transparent",
            "draw focus with `outline`",
            "forced-colors mode preserves outlines and removes `box-shadow`",
            "other than fill color",
            "forced-colors emulation",
            "3:1",
            "each color it touches",
            "touches only the surface",
            "surface alone",
            "not a WCAG conformance claim",
            "`check-accessibility`",
        ):
            self.assertIn(phrase, text)
        # An offset ring is not measured against the fill it does not touch.
        self.assertNotIn("the colors next to it: the control's own fill and the surface", text)

    def test_contract_rules(self) -> None:
        rules = read(CONTRACT)
        states = section(rules, "## State coverage")
        for phrase in (
            "3:1",
            "each color it touches",
            "surface alone",
            "forced-colors mode",
            "`outline`",
            "`box-shadow`",
            "not WCAG conformance claims",
        ):
            self.assertIn(phrase, states)
        responsive = section(rules, "## Responsive and input behavior")
        self.assertIn("including forced colors", responsive)

    def test_checklist_measures_focus_per_color_and_keeps_forced_colors_apart(self) -> None:
        checklist = read(CHECKLIST)
        guardrail = section(checklist, "### Forced colors and focus contrast")
        for phrase in (
            "forced-colors mode",
            "each color it touches",
            "surface alone",
            "not a WCAG success criterion",
            "level `project`",
            "`observed`",
        ):
            self.assertIn(phrase, guardrail)
        # The guardrail sits with the other project guardrails; no criterion
        # entry claims it, so the 1.4.11 entry stays as WCAG states it.
        guardrails = raw_section(checklist, "## Strong project guardrails")
        self.assertIn("### Forced colors and focus contrast", guardrails)
        contrast = section(checklist, "### 1.4.11 Non-text Contrast — AA")
        self.assertNotIn("each color it touches", contrast)


class MotionTimingTests(unittest.TestCase):
    """Timing and easing as relationships, with no copyable values."""

    def test_timing_relationships(self) -> None:
        rules = read(MOTION_RULES)
        text = section(rules, "## Timing and easing")
        for phrase in (
            "per role",
            "not values",
            "distance traveled",
            "no slower than its entrance",
            "decelerates",
            "accelerates",
            "eases at both ends",
            "one easing family per purpose",
            "current value",
            "`transition: all`",
            "`transitionend`",
        ):
            self.assertIn(phrase, text)
        # The layout-cost rule defers to the anchoring section instead of contradicting it.
        self.assertIn("(#height-and-layout-transitions-on-interactive-containers)", text)

    def test_timing_review_and_edit_share_the_same_source(self) -> None:
        data = json.loads(read(MOTION / "evals" / "evals.json"))
        cases = {case["id"]: case for case in data["evals"]}
        review = cases["menu-timing-coherence"]
        edit = cases["edit-menu-playback"]
        self.assertRegex(review["prompt"], r"[가-힣]")
        self.assertRegex(cases["longer-travel"]["prompt"], r"[ぁ-んァ-ン]")
        routing = json.loads(read(ROOT / "evals" / "catalog-routing.json"))
        timing = next(case for case in routing["cases"] if case["id"] == "motion-timing-only")
        self.assertEqual(timing["fixtures"], review["files"])
        self.assertEqual(review["files"], edit["files"])

    def test_timing_precedes_anchoring_and_keeps_its_fallback_pins(self) -> None:
        rules = read(MOTION_RULES)
        self.assertLess(
            rules.index("## Timing and easing"),
            rules.index("## Height and layout transitions on interactive containers"),
        )
        before_anchor = rules.split("## Height and layout transitions", 1)[0]
        self.assertNotIn("When `verify-changes` is not installed", before_anchor)
        self.assertNotIn("may be required", flat(rules))

    def test_reduced_motion_asset_uses_tokens_not_numbers(self) -> None:
        css = read(MOTION / "assets" / "reduced-motion.css")
        motion = css.split("@media (prefers-reduced-motion: no-preference)", 1)[1]
        motion = motion.split("@media", 1)[0]
        self.assertIsNone(re.search(r"\d+\s?m?s\b", motion))
        self.assertIn("var(--motion-duration-", motion)
        self.assertIn("var(--motion-ease-", motion)
        self.assertIn("motion tokens", motion)

    def test_sample_uses_tokens_not_numbers(self) -> None:
        rules = read(MOTION_RULES)
        self.assertIsNone(re.search(r"\d+\s?ms\b", rules))
        sample = rules.split("```css", 1)[1].split("```", 1)[0]
        self.assertIn("var(--motion-duration-", sample)
        self.assertIn("var(--motion-ease-", sample)
        self.assertIn("motion tokens", sample)


class DataDisplayTests(unittest.TestCase):
    """A conditional data-display reference and a data-overview pattern."""

    def test_reference_loads_conditionally(self) -> None:
        text = read(DATA)
        self.assertRegex(text.split("\n## ", 1)[0], r"Read this file (?:only )?(?:when|for)")

    def test_reference_rules(self) -> None:
        text = read(DATA)
        expected = {
            "## Chart form follows the comparison": (
                "Compare other chart types with a sorted bar chart or a table first",
            ),
            "## Axes and baselines": ("starts at zero", "not as zero"),
            "## Series color and contrast": (
                "accent and status colors",
                "distinguishable without hue",
                "3:1",
                "one direction",
                "neutral midpoint",
            ),
            "## Numbers and tables": ("tabular-nums", "locale"),
            "## Deltas and metric tiles": ("period and baseline",),
            "## Text alternatives": ("text summary", "table"),
            "## Charts without a data role": ("`verify-content`",),
        }
        for heading, phrases in expected.items():
            body = section(text, heading)
            for phrase in phrases:
                self.assertIn(phrase, body, msg=heading)
        ownership = section(text, "## Ownership and evidence")
        for state in ("`measured`", "`observed`", "`inferred`"):
            self.assertIn(state, ownership)
        self.assertIn("not the removal", ownership)

    def test_reference_sets_no_universal_values(self) -> None:
        text = read(DATA)
        self.assertIsNone(re.search(r"\d+\s?(?:px|ms)\b", text))

    def test_data_overview_pattern(self) -> None:
        patterns = read(PATTERNS)
        text = section(patterns, "## data-overview")
        self.assertIn("question → key figures with period and source → breakdown → detail table", text)
        self.assertIn("`review-visuals`", text)
        self.assertIn("follow-up", text)
        # Structure groups figures by question; containers belong to review-visuals.
        self.assertIn("under the question they answer", text)
        self.assertNotIn("card", text)

    def test_every_pattern_heading_is_a_grammar_the_validator_accepts(self) -> None:
        headings = set(re.findall(r"(?m)^## ([a-z-]+)$", read(PATTERNS)))
        validator = read(STRUCTURE / "scripts" / "validate_structure.py")
        block = validator.split("GRAMMARS = {", 1)[1].split("}", 1)[0]
        grammars = set(re.findall(r'"([a-z-]+)"', block))
        self.assertIn("data-overview", grammars)
        self.assertEqual(headings, grammars)
        schema = json.loads(read(STRUCTURE / "assets" / "structure-decision.schema.json"))
        self.assertEqual(set(schema["properties"]["dominant_grammar"]["enum"]), grammars)
        rejected = schema["properties"]["rejected_patterns"]["items"]["properties"]["pattern"]
        self.assertEqual(set(rejected["enum"]), grammars)
        # The SKILL.md list is what an agent reads first; it names the same set.
        skill = read(STRUCTURE / "SKILL.md")
        listed = raw_section(skill, "## Available dominant grammars")
        self.assertEqual(set(re.findall(r"(?m)^\d+\. `([a-z-]+)`$", listed)), grammars)

    def test_validator_accepts_a_data_overview_decision(self) -> None:
        example = json.loads(read(STRUCTURE / "assets" / "structure-decision-example.json"))
        example["dominant_grammar"] = "data-overview"
        example["rejected_patterns"] = [
            {"pattern": "collection-catalog", "reason": "Leads compare totals before records."},
            {"pattern": "task-workflow", "reason": "No ordered steps decide success."},
        ]
        example.pop("hybrid_justification", None)
        with tempfile.TemporaryDirectory() as directory:
            decision = Path(directory) / "decision.json"
            decision.write_text(json.dumps(example), encoding="utf-8")
            completed = subprocess.run(
                [
                    sys.executable,
                    str(STRUCTURE / "scripts" / "validate_structure.py"),
                    str(decision),
                ],
                capture_output=True,
                text=True,
                encoding="utf-8",
                check=False,
            )
        self.assertEqual(completed.returncode, 0, msg=completed.stdout + completed.stderr)
        self.assertTrue(json.loads(completed.stdout)["valid"])

    def test_structure_eval_exercises_data_overview(self) -> None:
        evals = json.loads(read(STRUCTURE / "evals" / "evals.json"))["evals"]
        case = next(item for item in evals if item["id"] == "data-overview-dashboard")
        self.assertIn("The dominant grammar is data-overview.", case["assertions"])


if __name__ == "__main__":
    unittest.main()
