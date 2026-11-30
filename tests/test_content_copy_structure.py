#!/usr/bin/env python3
"""Behavior tests for verify-content, edit-copy, and plan-structure."""

from __future__ import annotations

import copy
import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import ModuleType
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
PYTHON = sys.executable
VERIFY = ROOT / "skills" / "verify-content"
COPY = ROOT / "skills" / "edit-copy"
STRUCTURE = ROOT / "skills" / "plan-structure"


def load_module(path: Path, name: str) -> ModuleType:
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def triggers_by_id(skill: Path) -> dict[str, dict[str, Any]]:
    items = read_json(skill / "evals" / "trigger_queries.json")
    return {item["id"]: item for item in items}


inventory = load_module(VERIFY / "scripts" / "validate_inventory.py", "validate_inventory")
structure = load_module(STRUCTURE / "scripts" / "validate_structure.py", "validate_structure")
lint = load_module(COPY / "scripts" / "lint_copy.py", "lint_copy")


def inventory_document() -> dict[str, Any]:
    return copy.deepcopy(read_json(VERIFY / "assets" / "content-inventory-example.json"))


def structure_document() -> dict[str, Any]:
    return copy.deepcopy(read_json(STRUCTURE / "assets" / "structure-decision-example.json"))


class VerifyContentTests(unittest.TestCase):
    def fact(self, fact_id: str, status: str, **extra: Any) -> dict[str, Any]:
        item: dict[str, Any] = {
            "id": fact_id,
            "claim": f"Claim {fact_id}.",
            "status": status,
            "sources": ["notes.md#a"] if status in {"verified", "inferred"} else [],
            "confidence": "medium",
        }
        if status != "verified":
            item["rationale"] = "Reason."
        item.update(extra)
        return item

    def test_example_is_valid_and_demonstrates_new_fields(self) -> None:
        document = inventory_document()
        result = inventory.validate(document)
        self.assertTrue(result["valid"], result)
        self.assertEqual(result["warnings"], [])
        facts = {fact["id"]: fact for fact in document["facts"]}
        # The prohibited confidential client stays under constraints.
        self.assertIn("F-003", document["content_groups"]["constraints"])
        # Every allowed placeholder is deliberately temporary and says what
        # replaces it; the unsupported draft figure is not one of them.
        for fact_id in document["allowed_placeholders"]:
            fact = facts[fact_id]
            self.assertEqual(fact["status"], "placeholder")
            self.assertTrue(fact.get("replacement"))
            self.assertNotIn("18%", fact["claim"])
        self.assertTrue(any("18%" in item for item in document["missing"]))
        self.assertTrue(any(fact.get("owner") for fact in facts.values()))
        self.assertTrue(any(fact.get("as_of") for fact in facts.values()))

    def test_prohibited_fact_in_publishable_group_is_rejected(self) -> None:
        # Reproduction: a prohibited fact under proof with empty safe_claims
        # used to validate.
        document = inventory_document()
        document["content_groups"]["proof"] = ["F-003"]
        document["safe_claims"] = []
        result = inventory.validate(document)
        self.assertFalse(result["valid"])
        self.assertTrue(any("content_groups.proof" in error for error in result["errors"]))

    def test_placeholder_fact_in_any_group_is_rejected(self) -> None:
        for group in ("identity", "offer", "task_support", "proof", "constraints", "actions"):
            document = inventory_document()
            document["content_groups"][group] = ["F-002"]
            result = inventory.validate(document)
            self.assertFalse(result["valid"], group)

    def test_constraints_group_may_hold_prohibited_and_safe_facts(self) -> None:
        document = inventory_document()
        document["content_groups"]["constraints"] = ["F-003", "F-001"]
        self.assertTrue(inventory.validate(document)["valid"])

    def test_group_names_are_pinned(self) -> None:
        document = inventory_document()
        document["content_groups"]["testimonials"] = ["F-001"]
        result = inventory.validate(document)
        self.assertFalse(result["valid"])
        document = inventory_document()
        document["content_groups"]["task_support"] = ["F-001"]
        self.assertTrue(inventory.validate(document)["valid"])
        document["content_groups"] = {}
        self.assertTrue(inventory.validate(document)["valid"])
        schema = read_json(VERIFY / "assets" / "content-inventory.schema.json")
        groups = schema["properties"]["content_groups"]
        self.assertEqual(set(groups["properties"]), set(inventory.GROUPS))
        self.assertIs(groups["additionalProperties"], False)
        skill = (VERIFY / "SKILL.md").read_text(encoding="utf-8")
        for group in inventory.GROUPS:
            self.assertIn(f"`{group}`", skill)

    def test_owner_as_of_and_replacement_are_typed(self) -> None:
        document = inventory_document()
        document["facts"][0]["as_of"] = "last spring"
        self.assertFalse(inventory.validate(document)["valid"])
        for value in ("2025", "2025-11", "2025-11-14", None):
            document["facts"][0]["as_of"] = value
            self.assertTrue(inventory.validate(document)["valid"], value)
        document["facts"][0]["owner"] = ""
        self.assertFalse(inventory.validate(document)["valid"])
        document = inventory_document()
        document["facts"][1]["replacement"] = 3
        self.assertFalse(inventory.validate(document)["valid"])
        # Malformed values are reported, never raised.
        for field in ("as_of", "owner", "replacement"):
            for value in (["2025"], {"year": 2025}):
                with self.subTest(field=field, value=value):
                    document = inventory_document()
                    document["facts"][0][field] = value
                    self.assertFalse(inventory.validate(document)["valid"])

    def test_placeholder_without_replacement_warns(self) -> None:
        document = inventory_document()
        for fact in document["facts"]:
            if fact["status"] == "placeholder":
                fact.pop("replacement", None)
        result = inventory.validate(document)
        self.assertTrue(result["valid"])
        self.assertTrue(any("replacement" in warning for warning in result["warnings"]))

    def test_contradictions_accept_strings_and_fact_links(self) -> None:
        document = inventory_document()
        document["facts"].append(self.fact("F-010", "verified", claim="$29 per month."))
        document["facts"].append(self.fact("F-011", "verified", claim="$39 per month."))
        document["contradictions"] = [
            "The deck and the product page disagree about the price.",
            {
                "summary": "The deck says $29; the product page says $39.",
                "facts": ["F-010", "F-011"],
                "resolution": "Pricing owner confirms the current price.",
            },
        ]
        self.assertTrue(inventory.validate(document)["valid"])

        for broken in (
            {"summary": "", "facts": ["F-010", "F-011"]},
            {"summary": "Price conflict.", "facts": ["F-010", "F-404"]},
            {"summary": "Price conflict.", "facts": ["F-010"]},
            {"summary": "Price conflict.", "facts": ["F-010", "F-011"], "resolution": 7},
        ):
            document["contradictions"] = [broken]
            self.assertFalse(inventory.validate(document)["valid"], broken)

    def test_schema_requires_rationale_for_inferred_facts(self) -> None:
        schema = read_json(VERIFY / "assets" / "content-inventory.schema.json")
        fact_schema = schema["properties"]["facts"]["items"]
        rules = {
            rule["if"]["properties"]["status"]["const"]: rule["then"]
            for rule in fact_schema["allOf"]
        }
        self.assertIn("rationale", rules["inferred"]["required"])
        self.assertEqual(rules["inferred"]["properties"]["sources"]["minItems"], 1)
        self.assertEqual(rules["verified"]["properties"]["sources"]["minItems"], 1)
        for field in ("owner", "as_of", "replacement"):
            self.assertIn(field, fact_schema["properties"])
        # The validator enforces the same rule.
        document = inventory_document()
        document["facts"].append(self.fact("F-020", "inferred", rationale=""))
        self.assertFalse(inventory.validate(document)["valid"])

    def test_status_rules_and_evidence_label_mapping_are_stated(self) -> None:
        skill = " ".join((VERIFY / "SKILL.md").read_text(encoding="utf-8").split())
        self.assertIn("without a source", skill)
        self.assertIn("not publishable evidence", skill)
        for label in ("`observed`", "`inferred`", "`measured`"):
            self.assertIn(label, skill)

    def test_contradicted_fact_in_safe_claims_warns(self) -> None:
        document = inventory_document()
        document["facts"].append(self.fact("F-010", "verified", claim="$29 per month."))
        document["facts"].append(self.fact("F-011", "verified", claim="$39 per month."))
        document["contradictions"] = [{
            "summary": "The deck says $29; the product page says $39.",
            "facts": ["F-010", "F-011"],
            "resolution": "Pricing owner confirms the current price.",
        }]
        result = inventory.validate(document)
        self.assertTrue(result["valid"], result)
        self.assertEqual(result["warnings"], [])

        document["safe_claims"].append("F-011")
        result = inventory.validate(document)
        # A warning, not an error: the exit code does not change.
        self.assertTrue(result["valid"], result)
        flagged = [w for w in result["warnings"] if "safe_claims" in w]
        self.assertEqual(len(flagged), 1, result["warnings"])
        self.assertIn("F-011", flagged[0])
        self.assertIn("contradictions[0]", flagged[0])

        # Malformed safe_claims or contradiction links do not crash it.
        document["safe_claims"] = "F-011"
        self.assertFalse(inventory.validate(document)["valid"])
        document["safe_claims"] = ["F-011"]
        document["contradictions"] = [{"summary": "Conflict.", "facts": "F-011"}]
        self.assertFalse(inventory.validate(document)["valid"])

    def test_malformed_status_and_confidence_are_errors_not_crashes(self) -> None:
        for value in (["verified"], {"status": "verified"}):
            # A list or object status used to raise TypeError.
            document = inventory_document()
            document["facts"][0]["status"] = value
            result = inventory.validate(document)
            self.assertFalse(result["valid"])
            self.assertTrue(
                any("facts[0].status must be one of" in e for e in result["errors"]),
                result["errors"],
            )
            # The fact's IDs in groups and safe_claims are checked, not crashed on.
            fact_id = document["facts"][0]["id"]
            document["content_groups"]["identity"] = [fact_id]
            document["safe_claims"] = [fact_id]
            result = inventory.validate(document)
            self.assertFalse(result["valid"])
            self.assertTrue(any("safe_claims contains" in e for e in result["errors"]))

            document = inventory_document()
            document["facts"][0]["confidence"] = value
            result = inventory.validate(document)
            self.assertFalse(result["valid"])
            self.assertTrue(
                any("facts[0].confidence must be one of" in e for e in result["errors"]),
                result["errors"],
            )

    def test_cli_reports_malformed_values_as_json(self) -> None:
        document = inventory_document()
        document["facts"][0]["status"] = ["verified"]
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "inventory.json"
            path.write_text(json.dumps(document), encoding="utf-8")
            completed = subprocess.run(
                [PYTHON, str(VERIFY / "scripts" / "validate_inventory.py"), str(path)],
                capture_output=True, text=True, encoding="utf-8", check=False,
            )
        self.assertEqual(completed.returncode, 1, completed.stderr)
        self.assertNotIn("Traceback", completed.stderr)
        self.assertFalse(json.loads(completed.stdout)["valid"])

    def test_mapping_names_missing_as_unknown(self) -> None:
        skill = " ".join((VERIFY / "SKILL.md").read_text(encoding="utf-8").split())
        self.assertIn("an item in `missing` is `unknown`", skill)
        self.assertIn("omit a group, or leave it empty, when the sources do not support it", skill)

    def test_inventory_rules_headings(self) -> None:
        rules = (VERIFY / "references" / "inventory-rules.md").read_text(encoding="utf-8")
        self.assertNotIn("## Evidence labels", rules)
        self.assertIn("## Fact statuses", rules)
        task = rules.split("## Task orientation", 1)[1].split("\n## ", 1)[0]
        self.assertIn("`plan-structure`", task)
        self.assertIn("follow-up", task)
        self.assertNotIn("org chart", task)
        contradictions = rules.split("## Contradictions", 1)[1].split("\n## ", 1)[0]
        self.assertIn("bundled example", contradictions)
        self.assertIn("`safe_claims`", contradictions)

    def test_triggers_cover_claim_checks_and_the_edit_copy_boundary(self) -> None:
        triggers = triggers_by_id(VERIFY)
        for language in ("en", "ko", "ja"):
            self.assertTrue(triggers[f"{language}-positive-3"]["should_trigger"])
            self.assertFalse(triggers[f"{language}-negative-3"]["should_trigger"])


class EditCopyLintTests(unittest.TestCase):
    def matches(self, text: str, kind: str) -> list[str]:
        return [item["match"] for item in lint.scan(text)["findings"] if item["type"] == kind]

    def test_latin_terms_respect_word_boundaries(self) -> None:
        # Reproduction: the mixed sample used to match only `robust` inside
        # "robustness" and nothing else.
        self.assertEqual(self.matches("Robustness matters.", "watchlist-phrase"), [])
        self.assertEqual(self.matches("A robust tool.", "watchlist-phrase"), ["robust"])
        self.assertEqual(self.matches("It empowers teams.", "watchlist-phrase"), ["empowers"])
        self.assertEqual(self.matches("Streamlining and unlocked.", "watchlist-phrase"),
                         ["Streamlining", "unlocked"])
        self.assertEqual(self.matches("robust한 설계, seamlessな連携", "watchlist-phrase"),
                         ["robust", "seamless"])

    def test_curly_apostrophes_are_normalized(self) -> None:
        found = self.matches("It’s not just a tool, whether you’re new or not.",
                             "watchlist-phrase")
        self.assertEqual(found, ["It’s not just", "whether you’re"])

    def test_korean_and_japanese_universal_claims(self) -> None:
        found = self.matches(
            "항상 빠릅니다. 모든 팀이 언제나 무조건 씁니다. "
            "必ず届きます。すべての人が常にいつでも使えます。",
            "universal-claim",
        )
        self.assertEqual(
            found,
            ["항상", "모든", "언제나", "무조건", "必ず", "すべての", "常に", "いつでも"],
        )
        # Negated or embedded forms are not universal claims.
        self.assertEqual(
            self.matches("必ずしも速くはありません。非常に便利で、正常に動きます。", "universal-claim"),
            [],
        )

    def test_cjk_numeric_units(self) -> None:
        found = self.matches(
            "하루 2시간을 아끼고 3배 빠르며 30분 만에 끝납니다. "
            "作業を10倍速く、2時間を30分に短縮。最大40%向上。",
            "numeric-claim",
        )
        self.assertEqual(found, ["2시간", "3배", "30분", "10倍", "2時間", "30分", "40%"])
        self.assertEqual(self.matches("10만 명이 씁니다. 1万社が導入。", "numeric-claim"),
                         ["10만 명", "1万社"])
        # A number followed by an unrelated word is not a unit claim.
        self.assertEqual(
            self.matches("섹션 2 주요 기능\nステップ1 分析\n1\n分", "numeric-claim"), []
        )
        # Offsets stay correct for CJK text.
        result = lint.scan("작업을 2시간 단축")
        numeric = [item for item in result["findings"] if item["type"] == "numeric-claim"]
        self.assertEqual((numeric[0]["line"], numeric[0]["column"]), (1, 5))

    def test_multi_word_phrases_match_plain_inflections(self) -> None:
        self.assertEqual(self.matches("These game changers ship.", "watchlist-phrase"),
                         ["game changers"])
        self.assertEqual(self.matches("A game changer.", "watchlist-phrase"),
                         ["game changer"])
        self.assertEqual(self.matches("Everything you needed.", "watchlist-phrase"),
                         ["Everything you needed"])
        # The leading and trailing word boundaries still hold.
        self.assertEqual(self.matches("Entrusted by many.", "watchlist-phrase"), [])
        self.assertEqual(self.matches("Elevate yourself.", "watchlist-phrase"), [])
        self.assertEqual(self.matches("Whether you're new.", "watchlist-phrase"),
                         ["Whether you're"])

    def test_function_words_at_a_phrase_end_do_not_inflect(self) -> None:
        # Reproduction: these matched "more than justly", "Transform yours",
        # and "elevate yours".
        for text in ("It was more than justly paid.", "Transform yours.", "elevate yours"):
            self.assertEqual(self.matches(text, "watchlist-phrase"), [], text)
        # The phrases themselves, and inflected content words, still match.
        self.assertEqual(self.matches("More than just a tool.", "watchlist-phrase"),
                         ["More than just"])
        self.assertEqual(self.matches("Transform your team.", "watchlist-phrase"),
                         ["Transform your"])
        self.assertEqual(self.matches("These game changers ship.", "watchlist-phrase"),
                         ["game changers"])

    def test_cjk_currency_and_percent_before_particles(self) -> None:
        self.assertEqual(self.matches("月額¥980から", "numeric-claim"), ["¥980"])
        self.assertEqual(self.matches("가격은 $10부터", "numeric-claim"), ["$10"])
        self.assertEqual(self.matches("最大40%から", "numeric-claim"), ["40%"])
        self.assertEqual(self.matches("10x로 빠름", "numeric-claim"), ["10x"])
        # A Latin letter, accented or not, or a digit still blocks a match.
        self.assertEqual(self.matches("A$10 and 10xyz", "numeric-claim"), [])
        self.assertEqual(self.matches("café10x and é$10", "numeric-claim"), [])

    def test_cjk_counts_and_years(self) -> None:
        self.assertEqual(self.matches("1,000개 기업이 씁니다.", "numeric-claim"), ["1,000개"])
        self.assertEqual(self.matches("創業50年の老舗", "numeric-claim"), ["50年"])
        self.assertEqual(self.matches("10년 경력", "numeric-claim"), ["10년"])
        self.assertEqual(self.matches("100個以上のテンプレート", "numeric-claim"), ["100個"])
        # Longer units win over 개.
        self.assertEqual(self.matches("3개월 무료, 20개사 도입", "numeric-claim"),
                         ["3개월", "20개사"])
        # A bare four-digit year, or a Japanese era year, is a date, not a count.
        self.assertEqual(self.matches("2025년 출시. 2025年に公開。令和7年度", "numeric-claim"),
                         [])
        self.assertEqual(self.matches("２０２５年に公開", "numeric-claim"), [])
        # 1분기 is a quarter and 3주년 an anniversary, not minutes or weeks.
        self.assertEqual(self.matches("2025년 1분기, 창립 3주년", "numeric-claim"), [])
        self.assertEqual(self.matches("30분, 2주", "numeric-claim"), ["30분", "2주"])

    def test_day_of_month_is_a_date_not_a_count(self) -> None:
        # Reproduction: each of these reported the day as a count claim.
        for text in (
            "3월 1일",
            "3월1일",
            "2025年3月1日に公開",
            "12월 25일까지",
            "毎月1日",
            "毎月 1日",
            "3月 1日",
            "매월 1일",
        ):
            with self.subTest(text=text):
                self.assertEqual(self.matches(text, "numeric-claim"), [])
        # The guard holds only for a day of the month; per-month amounts count.
        for text, expected in (
            ("月10時間の作業", ["10時間"]),
            ("月10日勤務", ["10日"]),
            ("월 10일 근무", ["10일"]),
            ("毎月10日間", ["10日"]),
            ("7일 무료 체험", ["7일"]),
        ):
            with self.subTest(text=text):
                self.assertEqual(self.matches(text, "numeric-claim"), expected)

    def test_fractions_ordinals_and_country_counts(self) -> None:
        # 4분의 1 is a fraction, 3주차 and 1日目 or 第1日 are ordinals.
        for text in (
            "4분의 1", "3분의1", "4分の1", "3주차", "1일차", "3년차",
            "1日目", "1年目", "3人目", "第1日",
        ):
            with self.subTest(text=text):
                self.assertEqual(self.matches(text, "numeric-claim"), [])
        # Counts are reported whole, and a duration before 의 is still a claim.
        for text, expected in (
            ("10개국에서 씁니다", ["10개국"]),
            ("10개국어 지원", ["10개국어"]),
            ("단 5분의 투자로", ["5분"]),
            ("30분의 무료 상담", ["30분"]),
        ):
            with self.subTest(text=text):
                self.assertEqual(self.matches(text, "numeric-claim"), expected)

    def test_universal_word_inside_watchlist_phrase_is_reported_once(self) -> None:
        for text, phrase in (
            ("누구나 쉽게", "누구나 쉽게"),
            ("모든 것을 한 곳에서", "모든 것을 한 곳에서"),
            ("誰でも簡単に", "誰でも簡単に"),
        ):
            result = lint.scan(text)
            self.assertEqual(result["finding_count"], 1, (text, result["findings"]))
            self.assertEqual(result["findings"][0]["type"], "watchlist-phrase")
            self.assertEqual(result["findings"][0]["match"], phrase)
        # A universal word outside a watchlist phrase is still reported.
        self.assertEqual(self.matches("누구나 씁니다", "universal-claim"), ["누구나"])

    def test_watchlist_header_disclaims_authorship(self) -> None:
        path = COPY / "references" / "phrase-watchlist.txt"
        lines = path.read_text(encoding="utf-8").splitlines()
        header = []
        for line in lines:
            if not line.startswith("#"):
                break
            header.append(line)
        header_text = " ".join(" ".join(header).split())
        self.assertIn("never", header_text)
        self.assertIn("authorship", header_text)
        # Comment lines are not loaded as phrases.
        entries = lint.load_watchlist()
        self.assertTrue(entries)
        self.assertFalse(any(entry["language"].startswith("#") for entry in entries))
        self.assertFalse(any("authorship" in entry["phrase"] for entry in entries))

    def test_english_numeric_claims_are_not_duplicated(self) -> None:
        self.assertEqual(self.matches("Improves results by 40% in 2 hours.", "numeric-claim"),
                         ["40%", "2 hours"])

    def test_cli_still_exits_zero(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "copy.txt"
            path.write_text("항상 2시간 robustness", encoding="utf-8")
            completed = subprocess.run(
                [PYTHON, str(COPY / "scripts" / "lint_copy.py"), str(path), "--format", "json"],
                capture_output=True, text=True, encoding="utf-8", check=False,
            )
        self.assertEqual(completed.returncode, 0, completed.stderr)
        result = json.loads(completed.stdout)
        self.assertEqual(result["finding_count"], 2)
        self.assertIn("not", result["note"])


class EditCopyContractTests(unittest.TestCase):
    def setUp(self) -> None:
        self.skill = " ".join((COPY / "SKILL.md").read_text(encoding="utf-8").split())

    def test_evidence_labels_are_defined_and_mapped(self) -> None:
        for phrase in ("`observed` —", "`measured` —", "`inferred` —", "`unknown` —"):
            self.assertIn(phrase, self.skill)
        self.assertIn("lint count", self.skill)
        self.assertIn("not publishable evidence", self.skill)

    def test_prohibited_claims_are_never_softened(self) -> None:
        rules = " ".join((COPY / "references" / "copy-rules.md").read_text(encoding="utf-8").split())
        self.assertIn("`prohibited`", rules)
        self.assertIn("never softened", rules)
        self.assertIn("approved roadmap", rules)

    def test_removed_claims_have_a_stated_evidence_status(self) -> None:
        # A prohibited claim with a source keeps that source's state; one with
        # no source, such as the draft note's figure, is unknown.
        precedence = (
            "A `prohibited` claim that a source does support keeps that source's "
            "state, such as `observed` for a confidential client named in a "
            "contract; a `prohibited` claim with no source, such as a figure from "
            "an unsourced draft note, is `unknown`."
        )
        self.assertIn("write `unknown`", self.skill)
        self.assertIn(precedence, self.skill)
        self.assertIn("Reason names `prohibited`", self.skill)
        self.assertNotIn("keeps the state of the evidence that was seen", self.skill)
        template = " ".join(
            (COPY / "assets" / "rewrite-template.md").read_text(encoding="utf-8").split()
        )
        removed = template.split("## Removed claims", 1)[1].split(" ## ", 1)[0]
        self.assertIn("`unknown`", removed)
        self.assertIn(precedence, removed)
        self.assertNotIn("keeps the state of the evidence that was seen", removed)

    def test_description_excludes_translation_only_as_the_only_task(self) -> None:
        text = (COPY / "SKILL.md").read_text(encoding="utf-8")
        description = text.split("description: ", 1)[1].split("\n", 1)[0]
        self.assertIn(
            "Not for deciding whether sources support a claim or translating a whole "
            "document as the only task;",
            description,
        )
        # The i18n near-miss is covered by trigger queries, not the description.
        self.assertNotIn("i18n", description)
        self.assertLessEqual(len(description), 1024)
        self.assertNotIn(": ", description)

    def test_direct_edits_and_proposals_are_distinguished(self) -> None:
        self.assertNotIn("If the user asks for direct edits, apply", self.skill)
        self.assertIn("Edit directly", self.skill)
        self.assertIn("propose", self.skill)

    def test_template_records_each_decision_once(self) -> None:
        template = (COPY / "assets" / "rewrite-template.md").read_text(encoding="utf-8")
        removed = template.split("## Removed claims", 1)[1].split("\n## ", 1)[0]
        self.assertIn("Evidence status", removed)
        rewrites = template.split("## Rewrites", 1)[1].split("\n## ", 1)[0]
        self.assertIn("Actions", rewrites)

    def test_preserve_voice_eval_supplies_copy(self) -> None:
        evals = {item["id"]: item for item in read_json(COPY / "evals" / "evals.json")["evals"]}
        prompt = evals["preserve-voice"]["prompt"]
        self.assertGreater(len(prompt), 300)
        self.assertIn("'", prompt)

    def test_triggers_cover_neighbouring_requests(self) -> None:
        triggers = triggers_by_id(COPY)
        for language in ("en", "ko", "ja"):
            self.assertTrue(triggers[f"{language}-positive-4"]["should_trigger"])
            for number in (3, 4, 5):
                self.assertFalse(triggers[f"{language}-negative-{number}"]["should_trigger"])


class PlanStructureTests(unittest.TestCase):
    def test_example_is_valid_and_consistent(self) -> None:
        document = structure_document()
        result = structure.validate(document)
        self.assertTrue(result["valid"], result)
        self.assertEqual(result["warnings"], [])
        self.assertIn(document["status"], {"final", "provisional"})
        if document["navigation"]["mode"] != "filter":
            self.assertNotIn("filter", document["growth_test"].casefold())

    def test_unknown_user_or_task_requires_a_provisional_status(self) -> None:
        # Reproduction: the literal "unknown" used to pass as a real user.
        for field in ("primary_user", "primary_task"):
            document = structure_document()
            document.pop("status", None)
            document[field] = "unknown"
            self.assertFalse(structure.validate(document)["valid"], field)
            document["status"] = "final"
            self.assertFalse(structure.validate(document)["valid"], field)
            document["status"] = "provisional"
            document["unknowns"] = []
            self.assertFalse(structure.validate(document)["valid"], field)
            document["unknowns"] = ["The primary user has not been chosen."]
            self.assertTrue(structure.validate(document)["valid"], field)

    def test_status_values(self) -> None:
        document = structure_document()
        document["status"] = "draft"
        self.assertFalse(structure.validate(document)["valid"])
        document.pop("status")
        self.assertTrue(structure.validate(document)["valid"])
        document["status"] = "provisional"
        document["unknowns"] = []
        self.assertFalse(structure.validate(document)["valid"])

    def test_result_reports_status(self) -> None:
        document = structure_document()
        self.assertEqual(structure.validate(document)["status"], "final")
        document.pop("status")
        # An absent status means final.
        self.assertEqual(structure.validate(document)["status"], "final")
        document["status"] = "provisional"
        document["unknowns"] = ["The primary user has not been chosen."]
        result = structure.validate(document)
        self.assertTrue(result["valid"], result)
        self.assertEqual(result["status"], "provisional")

    def test_malformed_enum_values_are_errors_not_crashes(self) -> None:
        # A list or object status, grammar, or navigation mode used to raise
        # TypeError; each is now a report error.
        for value in (["final"], {"value": "final"}):
            document = structure_document()
            document["status"] = value
            result = structure.validate(document)
            self.assertFalse(result["valid"])
            self.assertIn("status must be one of ['final', 'provisional']", result["errors"])
            # A non-string value is not echoed as the effective status.
            self.assertIsNone(result["status"])

        for value in (["portfolio-index"], {"value": "portfolio-index"}):
            document = structure_document()
            document["dominant_grammar"] = value
            result = structure.validate(document)
            self.assertFalse(result["valid"])
            self.assertTrue(any(e.startswith("dominant_grammar must be one of")
                                for e in result["errors"]))
            self.assertIsNone(result["dominant_grammar"])

            document = structure_document()
            document["navigation"]["mode"] = value
            result = structure.validate(document)
            self.assertFalse(result["valid"])
            self.assertTrue(any(e.startswith("navigation.mode must be one of")
                                for e in result["errors"]))

        # A string outside the enum is still echoed as written.
        document = structure_document()
        document["status"] = "draft"
        self.assertEqual(structure.validate(document)["status"], "draft")

    def test_cli_reports_malformed_status_as_json(self) -> None:
        document = structure_document()
        document["status"] = ["final"]
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "structure.json"
            path.write_text(json.dumps(document), encoding="utf-8")
            completed = subprocess.run(
                [PYTHON, str(STRUCTURE / "scripts" / "validate_structure.py"), str(path)],
                capture_output=True, text=True, encoding="utf-8", check=False,
            )
        self.assertEqual(completed.returncode, 1, completed.stderr)
        self.assertNotIn("Traceback", completed.stderr)
        result = json.loads(completed.stdout)
        self.assertFalse(result["valid"])
        self.assertIsNone(result["status"])

    def test_schema_unknowns_items_are_non_empty(self) -> None:
        schema = read_json(STRUCTURE / "assets" / "structure-decision.schema.json")
        self.assertEqual(schema["properties"]["unknowns"]["items"].get("minLength"), 1)
        document = structure_document()
        document["status"] = "provisional"
        document["unknowns"] = [""]
        self.assertFalse(structure.validate(document)["valid"])

    def test_status_is_optional_in_the_output_list(self) -> None:
        skill = " ".join((STRUCTURE / "SKILL.md").read_text(encoding="utf-8").split())
        self.assertIn(
            "`status` (optional): `provisional` while the user, task, or content is not "
            "grounded; omit it or write `final` otherwise",
            skill,
        )
        self.assertNotIn("an absent status means final", skill)
        # The map-flows handoff paragraph wraps at the file's 80 columns.
        text = (STRUCTURE / "SKILL.md").read_text(encoding="utf-8")
        handoff = text.split("When the grammar is `task-workflow`", 1)[1].split("\n\n", 1)[0]
        self.assertEqual([line for line in handoff.splitlines() if len(line) > 80], [])

    def test_rejected_patterns_must_be_other_known_grammars(self) -> None:
        cases = {
            "unknown grammar": {"pattern": "bento-grid", "reason": "Trendy."},
            "chosen grammar": {"pattern": "portfolio-index", "reason": "Same."},
            "duplicate": {"pattern": "chronological-ledger", "reason": "Again."},
        }
        for label, item in cases.items():
            document = structure_document()
            document["rejected_patterns"][1] = item
            self.assertFalse(structure.validate(document)["valid"], label)

    def test_schema_shapes_rejected_patterns_and_hybrid_rule(self) -> None:
        schema = read_json(STRUCTURE / "assets" / "structure-decision.schema.json")
        items = schema["properties"]["rejected_patterns"]["items"]
        self.assertEqual(set(items["required"]), {"pattern", "reason"})
        self.assertEqual(set(items["properties"]["pattern"]["enum"]), structure.GRAMMARS)
        self.assertEqual(set(schema["properties"]["status"]["enum"]), {"final", "provisional"})
        conditions = json.dumps(schema["allOf"])
        self.assertIn("justified-hybrid", conditions)
        self.assertIn("hybrid_justification", conditions)
        self.assertIn("provisional", conditions)

    def test_skill_defines_navigation_modes_and_names_unknowns(self) -> None:
        skill = (STRUCTURE / "SKILL.md").read_text(encoding="utf-8")
        for mode in structure.NAV_MODES:
            self.assertRegex(skill, rf"- `{mode}` — ")
        self.assertNotIn("unresolved evidence gaps", skill)
        self.assertIn("`unknowns`", skill)
        self.assertIn("`provisional`", skill)

    def test_evals_and_triggers_cover_boundaries(self) -> None:
        evals = {item["id"] for item in read_json(STRUCTURE / "evals" / "evals.json")["evals"]}
        self.assertTrue(
            {"small-adjustment", "map-flows-handoff", "provisional-decision"}.issubset(evals)
        )
        triggers = triggers_by_id(STRUCTURE)
        for language in ("en", "ko", "ja"):
            for number in (3, 4):
                self.assertFalse(triggers[f"{language}-negative-{number}"]["should_trigger"])


if __name__ == "__main__":
    unittest.main()
