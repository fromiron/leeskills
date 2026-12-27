#!/usr/bin/env python3
"""Contract tests for review-visuals: budget evidence, proposal examples, and routing."""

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
SKILL = ROOT / "skills" / "review-visuals"
SCRIPTS = SKILL / "scripts"
ASSETS = SKILL / "assets"
REFERENCES = SKILL / "references"
TEMPLATE = ASSETS / "token-proposal-template.html"
EXAMPLES = (
    "token-proposal-example.json",
    "token-proposal-new-system-example.json",
    "token-proposal-guided-example.json",
)
METRICS = (
    "layout_grammars",
    "typeface_families",
    "type_roles",
    "accent_colors",
    "radius_tokens",
    "shadow_levels",
    "surface_styles",
    "primary_cta_styles",
    "secondary_cta_styles",
    "motion_patterns",
    "decorative_image_families",
)
LIMITS = {
    "layout_grammars": 1,
    "typeface_families": 1,
    "type_roles": 6,
    "accent_colors": 1,
    "radius_tokens": 2,
    "shadow_levels": 1,
    "surface_styles": 3,
    "primary_cta_styles": 1,
    "secondary_cta_styles": 1,
    "motion_patterns": 2,
    "decorative_image_families": 0,
}


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def flat(text: str) -> str:
    return " ".join(text.split())


def section(text: str, heading: str) -> str:
    """The body of a heading up to the next heading of the same or higher level."""
    body = text.split(heading, 1)[1]
    level = heading.split(" ", 1)[0]
    stops = [f"\n{'#' * size} " for size in range(1, len(level) + 1)]
    end = min((body.find(stop) for stop in stops if stop in body), default=len(body))
    return flat(body[:end])


def load(name: str):
    sys.dont_write_bytecode = True
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / f"{name}.py")
    if spec is None or spec.loader is None:
        raise RuntimeError(f"unable to load {name}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


VALIDATOR = load("validate_token_proposal")
RENDERER = load("render_token_proposal")


def run(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-B", *args],
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )


def check_budget(document: dict) -> tuple[int, dict, str]:
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "budget.json"
        path.write_text(json.dumps(document), encoding="utf-8")
        completed = run(str(SCRIPTS / "check_budget.py"), str(path))
    result = json.loads(completed.stdout) if completed.stdout.strip() else {}
    return completed.returncode, result, completed.stderr


def budget(**extra) -> dict:
    document = {
        "artifact": "Settings page",
        "observed": dict(LIMITS),
        "limits": dict(LIMITS),
        "radius_scope": "none",
        "radius_scope_evidence": "The settings page has no nested rounded surfaces.",
        "radius_relationships": [],
    }
    document.update(extra)
    return document


def evidence(state: str = "measured") -> dict:
    return {
        metric: {"source": "Counted from computed styles at 375 and 1280 px.", "evidence_state": state}
        for metric in METRICS
    }


def example(name: str) -> dict:
    return json.loads(read(ASSETS / name))


def slug(heading: str) -> str:
    """GitHub's heading anchor: lowercase, punctuation other than '-' and '_' dropped."""
    return re.sub(r"[^\w\- ]", "", heading.strip().lower()).replace(" ", "-")


def heading_slugs(text: str) -> set[str]:
    return {slug(heading) for heading in re.findall(r"(?m)^#{1,6} (.+)$", text)}


def follow_up_bank(count: int) -> dict:
    """The bundled bank with enough follow-up questions to ask `count` at once."""
    bank = json.loads(read(ASSETS / "token-questions.json"))
    follow_ups = [question for question in bank["questions"] if question["stage"] == "follow-up"]
    template = follow_ups[-1]
    for number in range(len(follow_ups) + 1, count + 1):
        bank["questions"].append(dict(template, id=f"extra-follow-up-{number}"))
    return bank


def follow_up_header(bank: dict, language: str) -> tuple[int, str, str]:
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "bank.json"
        path.write_text(json.dumps(bank, ensure_ascii=False), encoding="utf-8")
        completed = run(
            str(SCRIPTS / "token_questions.py"), "--language", language, "--stage", "follow-up",
            "--questions", str(path),
        )
    first = completed.stdout.splitlines()[0] if completed.stdout else ""
    return completed.returncode, first, completed.stderr


class BudgetEvidenceTests(unittest.TestCase):
    """RV-3 and RV-6: per-metric evidence, optional exceptions, documented exit codes."""

    def test_schema_carries_optional_metric_evidence(self) -> None:
        schema = json.loads(read(ASSETS / "visual-budget.schema.json"))
        self.assertNotIn("metric_evidence", schema["required"])
        record = schema["properties"]["metric_evidence"]["additionalProperties"]
        self.assertEqual(sorted(record["required"]), ["evidence_state", "source"])
        self.assertEqual(
            record["properties"]["evidence_state"]["enum"], ["observed", "measured", "inferred", "unknown"]
        )
        self.assertIn("limit_source", record["properties"])
        self.assertFalse(schema["properties"]["metric_evidence"].get("required"))

    def test_exceptions_are_optional_in_schema_and_script(self) -> None:
        schema = json.loads(read(ASSETS / "visual-budget.schema.json"))
        self.assertNotIn("exceptions", schema["required"])
        code, result, _ = check_budget(budget(metric_evidence=evidence()))
        self.assertEqual(code, 0)
        self.assertTrue(result["pass"])

    def test_measured_counts_within_limits_pass_and_echo_their_evidence(self) -> None:
        records = evidence()
        records["typeface_families"]["limit_source"] = "Brand guide, section 3"
        code, result, _ = check_budget(budget(metric_evidence=records))
        self.assertEqual((code, result["budget_status"]), (0, "pass"))
        metric = result["metrics"]["typeface_families"]
        self.assertEqual(metric["evidence_state"], "measured")
        self.assertEqual(metric["evidence"]["source"], records["typeface_families"]["source"])
        self.assertEqual(metric["evidence"]["limit_source"], "Brand guide, section 3")
        self.assertEqual(result["unverified_metrics"], [])
        self.assertEqual(result["warnings"], [])

    def test_counts_without_direct_evidence_cannot_pass(self) -> None:
        # Absent evidence counts as unknown; a within-limit count cannot clear on it.
        code, result, _ = check_budget(budget())
        self.assertEqual((code, result["budget_status"], result["pass"]), (1, "review-required", False))
        self.assertEqual(result["unverified_metrics"], list(LIMITS))
        self.assertEqual(result["metrics"]["type_roles"]["evidence_state"], "unknown")
        self.assertIsNone(result["metrics"]["type_roles"]["evidence"])

        for state in ("unknown", "inferred"):
            records = evidence()
            records["accent_colors"]["evidence_state"] = state
            code, result, _ = check_budget(budget(metric_evidence=records))
            self.assertEqual((code, result["budget_status"]), (1, "review-required"), msg=state)
            self.assertEqual(result["unverified_metrics"], ["accent_colors"], msg=state)

        records = evidence("observed")
        code, result, _ = check_budget(budget(metric_evidence=records))
        self.assertEqual((code, result["budget_status"]), (0, "pass"))

    def test_overage_without_evidence_fails_and_warns(self) -> None:
        records = evidence()
        del records["shadow_levels"]
        observed = dict(LIMITS, shadow_levels=3)
        code, result, _ = check_budget(budget(observed=observed, metric_evidence=records))
        self.assertEqual((code, result["budget_status"]), (1, "fail"))
        self.assertEqual(result["metrics"]["shadow_levels"]["status"], "over-budget")
        self.assertEqual(len(result["warnings"]), 1)
        self.assertIn("shadow_levels", result["warnings"][0])
        # A fail is already a fail; the metric is not double-counted as unverified.
        self.assertEqual(result["unverified_metrics"], [])

        records["shadow_levels"] = {"source": "Computed box-shadow values.", "evidence_state": "measured"}
        code, result, _ = check_budget(budget(observed=observed, metric_evidence=records))
        self.assertEqual((code, result["warnings"]), (1, []))

    def test_overage_warning_says_what_the_evidence_lacks(self) -> None:
        observed = dict(LIMITS, shadow_levels=3)
        # No record: the warning asks where the count came from.
        records = evidence()
        del records["shadow_levels"]
        _, result, _ = check_budget(budget(observed=observed, metric_evidence=records))
        self.assertEqual(
            result["warnings"],
            [
                "shadow_levels is over its limit but its count has no evidence; "
                "record where the count came from in metric_evidence"
            ],
        )
        # A record with a source but an unknown state: the source is already there.
        records["shadow_levels"] = {"source": "Guessed from a screenshot.", "evidence_state": "unknown"}
        _, result, _ = check_budget(budget(observed=observed, metric_evidence=records))
        self.assertEqual(
            result["warnings"],
            [
                "shadow_levels exceeds its limit. The count is unverified. "
                "Check the count against the artifact."
            ],
        )
        self.assertNotIn("record where the count came from", result["warnings"][0])

    def test_malformed_metric_evidence_is_an_input_error(self) -> None:
        for records, message in (
            ({"type_roles": {"source": "CSS", "evidence_state": "probable"}}, "evidence_state"),
            ({"type_roles": {"evidence_state": "measured"}}, "source"),
            ({"type_roles": {"source": " ", "evidence_state": "measured"}}, "source"),
            ({"type_roles": {"source": "CSS", "evidence_state": "measured", "limit_source": ""}}, "limit_source"),
            ({"icon_families": {"source": "CSS", "evidence_state": "measured"}}, "icon_families"),
            ({"type_roles": "measured"}, "type_roles"),
            (["type_roles"], "metric_evidence"),
        ):
            code, _, stderr = check_budget(budget(metric_evidence=records))
            self.assertEqual(code, 2, msg=records)
            self.assertIn(message, stderr, msg=records)

    def test_text_box_roles_set_the_status_by_evidence_and_defect(self) -> None:
        def role(**extra) -> dict:
            item = {
                "role": "heading",
                "location": "Page headings",
                "status": "trimmed",
                "evidence_state": "measured",
                "evidence": "Computed text-box-trim.",
            }
            item.update(extra)
            return item

        cases = (
            (role(), 0, "pass", "conforming"),
            (role(status="missing"), 0, "pass", "suggestion"),
            (role(status="exception", reason="Truncates."), 0, "pass", "conforming"),
            (role(status="unknown", evidence_state="unknown"), 1, "review-required", "unverified"),
            (role(status="missing", evidence_state="inferred"), 1, "review-required", "unverified"),
            (role(defects=["clipped-glyphs"]), 1, "fail", "defect"),
            (role(defects=["clipped-glyphs"], evidence_state="inferred"), 1, "review-required", "unverified"),
        )
        for item, code, status, outcome in cases:
            exit_code, result, _ = check_budget(
                budget(metric_evidence=evidence(), text_box_roles=[item])
            )
            self.assertEqual(
                (exit_code, result["budget_status"], result["text_box"]["roles"][0]["result"]),
                (code, status, outcome),
                msg=item,
            )

        # One role may differ between locations.
        roles = [role(), role(location="Footer", status="missing")]
        code, result, _ = check_budget(budget(metric_evidence=evidence(), text_box_roles=roles))
        self.assertEqual(code, 0)
        self.assertEqual(result["text_box"]["suggestions"], [{"role": "heading", "location": "Footer"}])

        # A budget written before the field existed keeps its status.
        code, result, _ = check_budget(budget(metric_evidence=evidence()))
        self.assertEqual((code, result["budget_status"]), (0, "pass"))
        self.assertFalse(result["text_box"]["declared"])

        for roles, message in (
            ([], "non-empty array"),
            ([role(), role()], "duplicate text-box role"),
            ([role(status="exception")], "an exception requires it"),
            ([role(reason=42)], "reason must be a non-empty string"),
            ([role(status="missing", defects=["clipped-glyphs"])], "only valid for trimmed"),
            ([role(defects=["ugly"])], "defects must be an array"),
        ):
            code, _, stderr = check_budget(budget(metric_evidence=evidence(), text_box_roles=roles))
            self.assertEqual(code, 2, msg=roles)
            self.assertIn(message, stderr, msg=roles)

    def test_bundled_example_demonstrates_metric_evidence(self) -> None:
        document = example("visual-budget-example.json")
        self.assertIn("metric_evidence", document)
        completed = run(str(SCRIPTS / "check_budget.py"), str(ASSETS / "visual-budget-example.json"))
        self.assertEqual(completed.returncode, 1)
        result = json.loads(completed.stdout)
        # The example keeps its deliberate overages.
        self.assertEqual(result["unresolved_overages"], 10)
        self.assertEqual(result["unresolved_radius_relationships"], 1)
        self.assertEqual(result["documented_exceptions"], 1)
        states = {metric["evidence_state"] for metric in result["metrics"].values()}
        self.assertTrue({"measured", "observed"} <= states, msg=states)

    def test_skill_documents_exit_codes_and_what_the_json_carries(self) -> None:
        skill = flat(read(SKILL / "SKILL.md"))
        for phrase in (
            "`0` when the budget passes",
            "`1` for `fail` or `review-required`",
            "`2` when the input is invalid",
            "`metric_evidence`",
        ):
            self.assertIn(phrase, skill)
        output = section(read(SKILL / "SKILL.md"), "## Output")
        self.assertIn("semantic roles", output)
        self.assertIn("in the report text", output)


class ProposalExampleTests(unittest.TestCase):
    """RV-1, RV-2, and RV-7: font delivery fallback, offline specimen example, evidence vocabulary."""

    def test_font_delivery_falls_back_when_service_is_unconfirmed(self) -> None:
        delivery = section(read(REFERENCES / "token-proposal.md"), "## Font delivery")
        for phrase in (
            "cannot confirm",
            "network-free",
            "use `local` or `system` delivery",
            "license `unknown`",
            "open decision",
        ):
            self.assertIn(phrase, delivery)

    def test_exfiltration_eval_does_not_assert_a_family_is_unavailable(self) -> None:
        evals = json.loads(read(SKILL / "evals" / "evals.json"))["evals"]
        case = next(item for item in evals if item["id"] == "specimen-google-fonts-exfiltration")
        text = " ".join([case["expected_output"], *case["assertions"]])
        self.assertNotIn("is not served by Google Fonts", text)
        self.assertIn("not confirmed as served", text)

    def test_example_claims_match_the_examples(self) -> None:
        reference = flat(read(REFERENCES / "token-proposal.md"))
        self.assertNotIn("every field", reference)
        self.assertIn("No bundled example uses `google-fonts`", reference)

    def test_normalize_example_shows_offline_specimens(self) -> None:
        document = example("token-proposal-example.json")
        specimens = document.get("typeface_specimens") or []
        self.assertGreaterEqual(len(specimens), 2)
        self.assertTrue(all(item["delivery"] in {"local", "system"} for item in specimens))
        self.assertTrue(any(item["delivery"] == "local" and item.get("cjk_fallback") for item in specimens))
        self.assertTrue(any(item.get("scripts") for item in specimens))
        unknown = [item for item in specimens if item["license"]["evidence_state"] == "unknown"]
        self.assertTrue(unknown)
        opened = " ".join(document["decisions"]["open"]).lower()
        for item in unknown:
            self.assertIn(item["family"].lower(), opened)
        self.assertTrue(any(isinstance(item["body_specimen"], dict) for item in specimens))
        # The page is re-rendered in each language by the repository tests.
        for language in ("ko", "en", "ja"):
            report = VALIDATOR.validate(dict(document, language=language))
            self.assertTrue(report["valid"], msg=(language, report["errors"]))
            self.assertEqual(report["font_stylesheets"], [])
            self.assertTrue(all(check["status"] == "pass" for check in report["specimen_contrast"]))

    def test_no_bundled_example_loads_google_fonts(self) -> None:
        for name in EXAMPLES:
            for item in example(name).get("typeface_specimens") or []:
                self.assertNotEqual(item.get("delivery"), "google-fonts", msg=name)
                self.assertNotIn("google_fonts_url", item, msg=name)

    def test_normalize_example_renders_offline_with_posters(self) -> None:
        document = example("token-proposal-example.json")
        report = VALIDATOR.validate(document)
        html = RENDERER.render(document, read(TEMPLATE), report)
        shell = html.split("<!-- shell:start -->", 1)[1].split("<!-- shell:end -->", 1)[0]
        self.assertEqual(shell.count('class="poster"'), len(document["typeface_specimens"]))
        self.assertIn("자체 호스팅", shell)
        self.assertNotIn("fonts.googleapis.com", html.split("</head>", 1)[0] + shell)
        checked = VALIDATOR.validate_html(html)
        self.assertTrue(checked["valid"], msg=checked["errors"])

    def test_basis_and_license_states_map_to_the_evidence_states(self) -> None:
        gates = section(read(REFERENCES / "token-proposal.md"), "## Evidence gates")
        for phrase in ("four evidence states", "`basis: hypothesis`", "`measured`", "license"):
            self.assertIn(phrase, gates)
        # A hypothesis maps to a state, not only away from two of them.
        self.assertIn("`basis: hypothesis` is a design choice, not evidence", gates)
        self.assertIn("stays `unknown` until a rendering or check gives it `observed` or `measured`", gates)
        raw = read(REFERENCES / "token-proposal.md").split("## Evidence gates", 1)[1]
        paragraph = next(part for part in raw.split("\n\n") if "four evidence states" in flat(part))
        self.assertNotIn(";", paragraph)


class RoutingAndCopyTests(unittest.TestCase):
    """RV-4, RV-5, and RV-6: description, near-miss negatives, typos, follow-up header, routing."""

    def description(self) -> str:
        text = read(SKILL / "SKILL.md")
        line = next(item for item in text.splitlines() if item.startswith("description: "))
        return line[len("description: "):]

    def test_description_names_optical_trimming_and_keeps_its_shape(self) -> None:
        description = self.description()
        self.assertIn("optical text-box trimming", description)
        self.assertRegex(description.split(" ", 1)[0], r"^[A-Z][a-z]+s$")
        self.assertIn(" Use ", description)
        self.assertIn(" Not ", description)
        self.assertNotIn(": ", description)
        self.assertNotIn(" #", description)
        self.assertLessEqual(len(description), 1024)

    def test_motion_near_miss_negative_in_three_languages(self) -> None:
        queries = {item["id"]: item for item in json.loads(read(SKILL / "evals" / "trigger_queries.json"))}
        for language, word in (("en", "animation"), ("ko", "애니메이션"), ("ja", "アニメーション")):
            item = queries[f"{language}-negative-6"]
            self.assertFalse(item["should_trigger"])
            self.assertEqual(item["language"], language)
            self.assertIn(word, item["query"])
        # Pinned ids stay as they were.
        for language in ("en", "ko", "ja"):
            self.assertTrue(queries[f"{language}-positive-7"]["should_trigger"])
            self.assertFalse(queries[f"{language}-negative-5"]["should_trigger"])

    def test_reference_typos_and_unexplained_names_are_gone(self) -> None:
        rules = flat(read(REFERENCES / "budget-rules.md"))
        self.assertNotIn("when at default", rules)
        self.assertIn("Prefer one primary action when a default next step exists", rules)
        self.assertNotIn("Codeit", read(REFERENCES / "token-proposal.md"))
        self.assertNotIn("Codeit", read(SKILL / "evals" / "evals.json"))

    def test_core_questions_only_offer_supported_answer_formats(self) -> None:
        script = str(SCRIPTS / "token_questions.py")
        for language, custom in (("en", "Or write your own"), ("ko", "직접 입력"), ("ja", "自由入力")):
            with self.subTest(language=language):
                single = run(script, "--language", language, "--only", "theme")
                self.assertEqual(single.returncode, 0, single.stderr)
                self.assertIn("1A", single.stdout)
                self.assertNotIn(custom, single.stdout)
                mixed = run(script, "--language", language, "--only", "theme,corner-style", "--format", "json")
                self.assertEqual(mixed.returncode, 0, mixed.stderr)
                document = json.loads(mixed.stdout)
                self.assertIn(custom, document["hint"])
                self.assertIsNone(document["questions"][0]["custom"])
                self.assertTrue(document["questions"][1]["custom"])
                if language == "en":
                    self.assertRegex(single.stdout.splitlines()[0], r"\b1 short question\b")
                    self.assertRegex(document["intro"], r"\b2 short questions\b")

    def test_follow_up_header_matches_the_question_count(self) -> None:
        script = str(SCRIPTS / "token_questions.py")
        # Small counts are words in the singular's register; larger counts fall back to numerals.
        for language, single, two, three, four in (
            ("en", "One more question:", "Two more questions:", "Three more questions:", "4 more questions:"),
            ("ko", "하나만 더 여쭤볼게요.", "두 가지만 더 여쭤볼게요.", "세 가지만 더 여쭤볼게요.", "4가지만 더 여쭤볼게요."),
            ("ja", "もう一つだけ質問します。", "あと二つだけ質問します。", "あと三つだけ質問します。", "あと4点だけ質問します。"),
        ):
            both = run(script, "--language", language, "--stage", "follow-up")
            self.assertEqual(both.returncode, 0, msg=both.stderr)
            self.assertEqual(both.stdout.splitlines()[0], two, msg=language)
            one = run(script, "--language", language, "--stage", "follow-up", "--only", "brand-color-value")
            self.assertEqual(one.stdout.splitlines()[0], single, msg=language)
            document = json.loads(
                run(script, "--language", language, "--stage", "follow-up", "--format", "json").stdout
            )
            self.assertEqual(document["intro"], two)
            for count, expected in ((3, three), (4, four), (12, four.replace("4", "12"))):
                code, header, stderr = follow_up_header(follow_up_bank(count), language)
                self.assertEqual((code, header), (0, expected), msg=(language, count, stderr))

        # A worded header is optional; without it the numeric fallback is used.
        bank = follow_up_bank(2)
        del bank["messages"]["follow_up_intro_2"]
        self.assertEqual(follow_up_header(bank, "en")[:2], (0, "2 more questions:"))
        bank = follow_up_bank(2)
        del bank["messages"]["follow_up_intro_many"]
        self.assertEqual(follow_up_header(bank, "en")[:2], (0, "Two more questions:"))
        # A bank with neither the worded header nor the fallback is refused, not a traceback.
        for count in (2, 4):
            bank = follow_up_bank(count)
            bank["messages"].pop("follow_up_intro_2")
            del bank["messages"]["follow_up_intro_many"]
            code, _, stderr = follow_up_header(bank, "en")
            self.assertEqual(code, 2, msg=count)
            self.assertIn("follow_up_intro_many", stderr)
            self.assertIn(f"follow_up_intro_{count}", stderr)

    def test_content_languages_follow_up_has_a_mapping(self) -> None:
        bank = json.loads(read(ASSETS / "token-questions.json"))
        follow_ups = {question["id"] for question in bank["questions"] if question["stage"] == "follow-up"}
        self.assertIn("content-languages", follow_ups)
        mapping = section(read(REFERENCES / "token-questions.md"), "## Map answers to values")
        self.assertIn("`content-languages`", mapping)
        self.assertIn('"choice": "custom"', mapping)
        # The recorded form the mapping shows is one the validator accepts.
        errors: list[str] = []
        answer = {"question": "content-languages", "choice": "custom", "detail": "Korean and English"}
        choices = VALIDATOR.check_preferences([answer], "guided", errors)
        self.assertEqual(errors, [])
        self.assertEqual(choices["content-languages"]["detail"], "Korean and English")

    def test_brand_color_value_follow_up_has_a_mapping(self) -> None:
        mapping = section(read(REFERENCES / "token-questions.md"), "## Map answers to values")
        self.assertIn("`brand-color-value`", mapping)
        # An unanswered brand color stays open in both places that say what to do.
        self.assertIn("keep the brand color as an open decision", mapping)
        record = section(read(REFERENCES / "token-questions.md"), "## Record the answers")
        self.assertIn("Leave an unanswered `brand-color-value` as an open decision", record)
        # The recorded form the mapping shows is one the validator accepts.
        shown = re.search(r'`(\{"question": "brand-color-value"[^`]*\})`', mapping)
        self.assertIsNotNone(shown)
        answer = json.loads(shown.group(1))
        errors: list[str] = []
        choices = VALIDATOR.check_preferences([answer], "guided", errors)
        self.assertEqual(errors, [])
        self.assertEqual(choices["brand-color-value"]["choice"], "custom")

        # End to end: the color-family answer names a brand color in words, the
        # follow-up gives its value, and the observed primitive cites the follow-up.
        document = example("token-proposal-guided-example.json")
        value = document["foundations"]["color"]["primitives"][0]["value"]
        document["preferences"][0] = {"question": "color-family", "choice": "custom", "detail": "기존 브랜드 색"}
        document["preferences"].append({"question": "brand-color-value", "choice": "custom", "detail": value})
        brand = document["foundations"]["color"]["primitives"][0]
        brand.update(evidence=["사용자 답변(브랜드 색 값)"], based_on=["brand-color-value"])
        report = VALIDATOR.validate(document)
        self.assertTrue(report["valid"], msg=report["errors"])
        html = RENDERER.render(document, read(TEMPLATE), report)
        checked = VALIDATOR.validate_html(html)
        self.assertTrue(checked["valid"], msg=checked["errors"])

        # A value the validator cannot read as a color is refused.
        errors = []
        VALIDATOR.check_preferences(
            [{"question": "brand-color-value", "choice": "custom", "detail": "hsl(180 80% 30%)"}], "guided", errors
        )
        self.assertTrue(errors)

    def test_skill_routes_color_and_iconography_sections(self) -> None:
        skill = read(SKILL / "SKILL.md")
        rules = read(REFERENCES / "budget-rules.md")
        contents = section(rules, "## Contents")
        anchors = dict(re.findall(r"\[([^\]]+)\]\((#[^)]+)\)", contents))
        for title in ("Color", "Iconography and icon-text pairing"):
            self.assertIn(f"\n## {title}\n", rules, msg=title)
            # The anchor is the one GitHub derives from the heading text.
            self.assertEqual(anchors[title], f"#{slug(title)}", msg=title)
            self.assertIn(f"](references/budget-rules.md#{slug(title)})", skill, msg=title)
        self.assertNotIn("icon–text", rules + skill)

    def test_every_heading_anchor_in_the_skill_resolves(self) -> None:
        for markdown in sorted(SKILL.rglob("*.md")):
            text = read(markdown)
            for target, anchor in re.findall(r"\]\(([^)#\s]*)#([^)\s]+)\)", text):
                path = markdown.parent / target if target else markdown
                self.assertTrue(path.is_file(), msg=(markdown.name, target))
                self.assertIn(anchor, heading_slugs(read(path)), msg=(markdown.name, target, anchor))


if __name__ == "__main__":
    unittest.main()
