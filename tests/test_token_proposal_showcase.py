#!/usr/bin/env python3
"""Tests for the showcase proposals on a neutral base theme and the validator rules they use:
contrast pair lists, poster surface variants, delivered weights, and brand colors."""

from __future__ import annotations

import copy
import importlib.util
import json
import re
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "review-visuals"
VALIDATOR_PATH = SKILL / "scripts" / "validate_token_proposal.py"
SCHEMA = SKILL / "assets" / "token-proposal.schema.json"
NEW_SYSTEM = SKILL / "assets" / "token-proposal-new-system-example.json"
LANGUAGES = ("en", "ko", "ja")
MARKERS = {"en": "(example)", "ko": "(예시)", "ja": "（例）"}


def load_validator():
    # Only the validator: the renderer is edited separately and is not under test here.
    sys.dont_write_bytecode = True
    spec = importlib.util.spec_from_file_location("validate_token_proposal", VALIDATOR_PATH)
    if spec is None or spec.loader is None:
        raise RuntimeError("unable to load the validator")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


VALIDATOR = load_validator()

# The neutral base theme's published light and dark values, kept verbatim.
BASE_LIGHT = {
    "background": "oklch(1 0 0)", "foreground": "oklch(0.145 0 0)", "card": "oklch(1 0 0)",
    "card-foreground": "oklch(0.145 0 0)", "popover": "oklch(1 0 0)", "popover-foreground": "oklch(0.145 0 0)",
    "primary": "oklch(0.205 0 0)", "primary-foreground": "oklch(0.985 0 0)", "secondary": "oklch(0.97 0 0)",
    "secondary-foreground": "oklch(0.205 0 0)", "muted": "oklch(0.97 0 0)", "muted-foreground": "oklch(0.556 0 0)",
    "accent": "oklch(0.97 0 0)", "accent-foreground": "oklch(0.205 0 0)", "destructive": "oklch(0.577 0.245 27.325)",
    "border": "oklch(0.922 0 0)", "input": "oklch(0.922 0 0)", "ring": "oklch(0.708 0 0)",
    "chart-1": "oklch(0.646 0.222 41.116)", "chart-2": "oklch(0.6 0.118 184.704)", "chart-3": "oklch(0.398 0.07 227.392)",
    "chart-4": "oklch(0.828 0.189 84.429)", "chart-5": "oklch(0.769 0.188 70.08)",
}
BASE_DARK = {
    "background": "oklch(0.145 0 0)", "foreground": "oklch(0.985 0 0)", "card": "oklch(0.205 0 0)",
    "card-foreground": "oklch(0.985 0 0)", "popover": "oklch(0.205 0 0)", "popover-foreground": "oklch(0.985 0 0)",
    "primary": "oklch(0.922 0 0)", "primary-foreground": "oklch(0.205 0 0)", "secondary": "oklch(0.269 0 0)",
    "secondary-foreground": "oklch(0.985 0 0)", "muted": "oklch(0.269 0 0)", "muted-foreground": "oklch(0.708 0 0)",
    "accent": "oklch(0.269 0 0)", "accent-foreground": "oklch(0.985 0 0)", "destructive": "oklch(0.704 0.191 22.216)",
    "border": "oklch(1 0 0 / 10%)", "input": "oklch(1 0 0 / 15%)", "ring": "oklch(0.556 0 0)",
    "chart-1": "oklch(0.488 0.243 264.376)", "chart-2": "oklch(0.696 0.17 162.48)", "chart-3": "oklch(0.769 0.188 70.08)",
    "chart-4": "oklch(0.627 0.265 303.9)", "chart-5": "oklch(0.645 0.246 16.439)",
}
# Mappings the showcase changes on purpose: primary gets the example brand hue,
# and two light pairings that miss their minimum are remapped and listed as open.
REMAPPED = {
    ("primary", "light"), ("primary", "dark"), ("primary-foreground", "light"), ("primary-foreground", "dark"),
    ("muted-foreground", "light"), ("ring", "light"),
}
DECLARED_PAIRS = {
    ("foreground", "background", "text"),
    ("card-foreground", "card", "text"),
    ("popover-foreground", "popover", "text"),
    ("primary-foreground", "primary", "text"),
    ("secondary-foreground", "secondary", "text"),
    ("muted-foreground", "muted", "text"),
    ("muted-foreground", "background", "text"),
    ("accent-foreground", "accent", "text"),
    ("ring", "background", "non-text"),
}


def showcase(language: str) -> dict:
    return json.loads((ROOT / "examples" / f"token-proposal-showcase.{language}.json").read_text(encoding="utf-8"))


def new_system() -> dict:
    return json.loads(NEW_SYSTEM.read_text(encoding="utf-8"))


def errors_for(document: dict) -> str:
    return "\n".join(VALIDATOR.validate(document)["errors"])


def primitives(document: dict) -> dict:
    return {
        item["name"]: item
        for block in document["foundations"].values()
        for item in block.get("primitives", [])
    }


def semantic(document: dict, foundation: str) -> dict:
    return {item["name"]: item for item in document["foundations"][foundation].get("semantic", [])}


class ShowcaseFileTests(unittest.TestCase):
    def test_showcase_files_validate_offline(self) -> None:
        for language in LANGUAGES:
            path = ROOT / "examples" / f"token-proposal-showcase.{language}.json"
            completed = subprocess.run(
                [sys.executable, "-B", str(VALIDATOR_PATH), str(path)],
                check=False, capture_output=True, text=True, encoding="utf-8",
            )
            self.assertEqual(completed.returncode, 0, msg=completed.stdout + completed.stderr)
            report = json.loads(completed.stdout)["proposal"]
            self.assertTrue(report["valid"], msg=report["errors"])
            self.assertEqual(report["mode"], "new-system")
            self.assertEqual(report["font_stylesheets"], [], msg="a bundled example must not load fonts")
            document = showcase(language)
            self.assertEqual(document["language"], language)
            self.assertIn(MARKERS[language], document["title"])
            self.assertTrue(document["decisions"]["open"])
            for spec in document["typeface_specimens"]:
                self.assertNotEqual(spec.get("delivery"), "google-fonts")
                self.assertEqual(len(spec["poster_surfaces"]), 4)

    def test_every_declared_pair_passes_in_both_themes(self) -> None:
        for language in LANGUAGES:
            report = VALIDATOR.validate(showcase(language))
            pairs = {(item["token"], item["against"], item["kind"]) for item in report["contrast"]}
            self.assertEqual(pairs, DECLARED_PAIRS | {("destructive", "background", "text")}, msg=language)
            for token, against, kind in pairs:
                contexts = {
                    item["context"]: item for item in report["contrast"]
                    if (item["token"], item["against"], item["kind"]) == (token, against, kind)
                }
                self.assertEqual(set(contexts), {"light", "dark"}, msg=(language, token, against))
                for context, item in contexts.items():
                    self.assertEqual(item["status"], "pass", msg=(language, token, against, context, item["ratio"]))
                    self.assertGreaterEqual(item["ratio"], 4.5 if kind == "text" else 3.0)
            self.assertTrue(all(check["status"] == "pass" for check in report["specimen_contrast"]), msg=language)

    def test_every_semantic_color_maps_light_and_dark(self) -> None:
        for language in LANGUAGES:
            document = showcase(language)
            values = primitives(document)
            for name, item in semantic(document, "color").items():
                self.assertEqual(set(item["references"]), {"light", "dark"}, msg=(language, name))
                for context, target in item["references"].items():
                    self.assertIn(target, values, msg=(language, name, context))
                    self.assertIsNotNone(VALIDATOR.parse_color(values[target]["value"]), msg=(language, name, context))

    def test_base_values_stay_verbatim_and_deviations_are_open(self) -> None:
        for language in LANGUAGES:
            document = showcase(language)
            values = primitives(document)
            colors = semantic(document, "color")
            self.assertEqual(set(colors), set(BASE_LIGHT), msg=language)
            observed = {
                item["value"] for item in document["foundations"]["color"]["primitives"]
                if item.get("basis", "observed") == "observed"
            }
            # Every published value is an observed primitive with evidence.
            self.assertTrue(set(BASE_LIGHT.values()) | set(BASE_DARK.values()) <= observed, msg=language)
            for item in document["foundations"]["color"]["primitives"]:
                if item.get("basis", "observed") == "observed":
                    self.assertTrue(item["evidence"], msg=item["name"])
                else:
                    self.assertTrue(item.get("rationale"), msg=item["name"])
            for name, item in colors.items():
                for context, table in (("light", BASE_LIGHT), ("dark", BASE_DARK)):
                    value = values[item["references"][context]]["value"]
                    if (name, context) in REMAPPED:
                        self.assertNotEqual(value, table[name], msg=(language, name, context))
                    else:
                        self.assertEqual(value, table[name], msg=(language, name, context))
            # The base pairings that miss their minimum are measured and named, not hidden.
            self.assertLess(VALIDATOR.contrast_ratio(BASE_LIGHT["muted-foreground"], BASE_LIGHT["muted"]), 4.5)
            self.assertLess(VALIDATOR.contrast_ratio(BASE_LIGHT["ring"], BASE_LIGHT["background"]), 3.0)
            open_items = "\n".join(document["decisions"]["open"])
            for text in ("muted-foreground", "4.34:1", "ring", "2.59:1"):
                self.assertIn(text, open_items, msg=(language, text))
            radius = {name: item["value"] for name, item in values.items() if name.startswith("radius-")}
            self.assertEqual(
                radius,
                {"radius-sm": "0.375rem", "radius-md": "0.5rem", "radius-lg": "0.625rem", "radius-xl": "0.875rem",
                 "radius-full": "9999px"},
            )

    def test_localized_evidence_lists_all_base_theme_color_roles(self) -> None:
        # The evidence describes the original theme, before the proposal remaps colors.
        for language in LANGUAGES:
            for item in showcase(language)["foundations"]["color"]["primitives"]:
                if item.get("basis") == "hypothesis":
                    continue
                roles = {
                    name for theme in (BASE_LIGHT, BASE_DARK)
                    for name, value in theme.items() if value == item["value"]
                }
                names = set(re.findall(r"[a-z][a-z0-9-]*", " ".join(item["evidence"])))
                self.assertFalse(roles - names, msg=(language, item["name"], roles - names))

    def test_language_files_share_the_same_tokens(self) -> None:
        documents = {language: showcase(language) for language in LANGUAGES}

        def tokens(document: dict) -> dict:
            result = {}
            for foundation, block in document["foundations"].items():
                for item in block.get("primitives", []):
                    result[item["name"]] = (foundation, item["value"])
                for item in block.get("semantic", []):
                    result[item["name"]] = (foundation, item["references"], item.get("contrast"))
            return result

        english = tokens(documents["en"])
        for language in ("ko", "ja"):
            self.assertEqual(tokens(documents[language]), english, msg=language)
            self.assertEqual(
                [(item["token"]) for item in documents[language]["brand_colors"]],
                [item["token"] for item in documents["en"]["brand_colors"]],
            )
            self.assertEqual(documents[language]["breakpoints"][0]["min_width"], "40rem")
        # Text is written in each language, not copied from English.
        self.assertNotEqual(documents["ko"]["summary"], documents["en"]["summary"])
        self.assertNotEqual(documents["ja"]["summary"], documents["en"]["summary"])

    def test_each_language_adds_its_own_typeface(self) -> None:
        families = {
            language: [spec["family"] for spec in showcase(language)["typeface_specimens"]] for language in LANGUAGES
        }
        self.assertEqual(families, {"en": ["system-ui"], "ko": ["system-ui", "Pretendard"],
                                    "ja": ["system-ui", "Noto Sans JP"]})
        for language in ("ko", "ja"):
            report = VALIDATOR.validate(showcase(language))
            added = report["specimens"][1]
            self.assertEqual(added["delivery"], "local")
            self.assertEqual(added["license"]["evidence_state"], "inferred")
            expected = ["latin", "hangul"] if language == "ko" else ["latin", "kana", "han"]
            self.assertEqual(added["scripts"], expected)


class ContrastListTests(unittest.TestCase):
    def test_single_object_form_still_works_and_reports_text_kind(self) -> None:
        report = VALIDATOR.validate(new_system())
        self.assertTrue(report["valid"], msg=report["errors"])
        self.assertTrue(report["contrast"])
        self.assertTrue(all(item["kind"] == "text" for item in report["contrast"]))
        self.assertEqual({item["minimum"] for item in report["contrast"]}, {4.5})

    def test_list_form_checks_each_pair_with_kind_defaults(self) -> None:
        document = new_system()
        document["foundations"]["color"]["primitives"].append(
            {"name": "gray-600", "value": "#6b7280", "evidence": [], "basis": "hypothesis", "rationale": "Test."}
        )
        document["foundations"]["color"]["semantic"].append({
            "name": "focus-ring", "role": "Focus ring", "references": {"light": "gray-600"}, "status": "proposed",
            "contrast": [{"against": "surface-page", "kind": "non-text"}, {"against": "surface-page"}],
        })
        report = VALIDATOR.validate(document)
        self.assertTrue(report["valid"], msg=report["errors"])
        ring = {item["kind"]: item for item in report["contrast"] if item["token"] == "focus-ring"}
        self.assertEqual(set(ring), {"text", "non-text"})
        self.assertEqual(ring["non-text"]["minimum"], 3.0)
        self.assertEqual(ring["text"]["minimum"], 4.5)
        self.assertEqual(ring["non-text"]["status"], "pass")

        # A pale ring passes nothing: the non-text pair fails at 3:1.
        pale = copy.deepcopy(document)
        pale["foundations"]["color"]["primitives"][-1]["value"] = "#d0d0d0"
        pale["foundations"]["color"]["semantic"][-1]["contrast"] = [{"against": "surface-page", "kind": "non-text"}]
        errors = errors_for(pale)
        self.assertIn("focus-ring on surface-page: non-text contrast", errors)
        self.assertIn("below the declared 3.0:1", errors)

    def test_list_form_checks_light_and_dark(self) -> None:
        document = showcase("en")
        ring = semantic(document, "color")["ring"]
        ring["references"]["dark"] = "neutral-800"
        errors = errors_for(document)
        self.assertIn("ring on background (dark): non-text contrast", errors)
        self.assertNotIn("ring on background (light)", errors)

    def test_rejects_malformed_pairs(self) -> None:
        cases = [
            ([], "must list at least one pair"),
            ([{"against": "surface-page", "kind": "decorative"}], "kind must be one of"),
            (["surface-page"], "must be an object with against"),
            ([{"against": "surface-page"}, {"against": "surface-page", "kind": "text"}], "already declares a text pair"),
            ([{"against": "missing-token"}], ".contrast[0].against must name a color token"),
            ([{"against": "surface-page", "minimum": 1}], ".contrast[0].minimum must be a number greater than 1"),
            ("surface-page", "as an object or an array of objects"),
        ]
        for contrast, message in cases:
            document = new_system()
            document["foundations"]["color"]["semantic"][1]["contrast"] = contrast
            self.assertIn(message, errors_for(document), msg=contrast)

    def test_unknown_contrast_names_each_pair(self) -> None:
        document = new_system()
        document["foundations"]["color"]["primitives"].append(
            {"name": "veil", "value": "rgba(255, 255, 255, 0.5)", "evidence": [], "basis": "hypothesis",
             "rationale": "Test."}
        )
        document["foundations"]["color"]["semantic"].append(
            {"name": "surface-veil", "role": "Veil", "references": {"light": "veil"}, "status": "proposed"}
        )
        document["foundations"]["color"]["semantic"][1]["contrast"] = [
            {"against": "surface-page"}, {"against": "surface-veil"},
        ]
        report = VALIDATOR.validate(document)
        self.assertTrue(report["valid"], msg=report["errors"])
        self.assertIn("text-primary on surface-veil contrast", report["unknown_values"])
        self.assertNotIn("text-primary on surface-page contrast", report["unknown_values"])


class PosterSurfaceTests(unittest.TestCase):
    def test_surfaces_resolve_in_their_own_context(self) -> None:
        report = VALIDATOR.validate(showcase("en"))
        surfaces = {surface["id"]: surface for surface in report["specimens"][0]["surfaces"]}
        self.assertEqual(list(surfaces), ["primary-light", "neutral-light", "primary-dark", "neutral-dark"])
        self.assertEqual(surfaces["primary-light"]["colors"]["background"], "oklch(0.487 0.18 259)")
        self.assertEqual(surfaces["primary-dark"]["colors"]["background"], "oklch(0.763 0.11 259)")
        self.assertEqual(surfaces["neutral-light"]["colors"]["foreground"], "oklch(0.145 0 0)")
        self.assertEqual(surfaces["neutral-dark"]["colors"]["foreground"], "oklch(0.985 0 0)")
        # A translucent border is drawn, not read, so it is allowed.
        self.assertEqual(surfaces["neutral-dark"]["colors"]["border"], "oklch(1 0 0 / 10%)")
        self.assertEqual(
            set(surfaces["primary-light"]),
            {"id", "label", "context", "colors"},
        )
        checked = {
            (check["surface"], check["context"]) for check in report["specimen_contrast"] if "surface" in check
        }
        self.assertIn(("primary-dark", "dark"), checked)
        # The fields the renderer already reads stay in place.
        spec = report["specimens"][0]
        for field in ("colors", "radius", "stack", "weights", "weights_text", "license", "headline", "body"):
            self.assertIn(field, spec)
        self.assertEqual(spec["radius"], "0.875rem")
        self.assertEqual(spec["scripts"], ["latin"])

    def test_poster_surface_alone_gives_one_default_surface(self) -> None:
        report = VALIDATOR.validate(new_system())
        spec = report["specimens"][0]
        self.assertEqual(spec["surfaces"], [{
            "id": "default", "label": "UI Sans", "context": "light",
            "colors": {"background": "#0f766e", "foreground": "#ffffff"},
        }])
        self.assertEqual(spec["scripts"], [])

    def test_surfaces_alone_are_enough(self) -> None:
        document = showcase("en")
        spec = document["typeface_specimens"][0]
        del spec["poster_surface"]
        report = VALIDATOR.validate(document)
        self.assertTrue(report["valid"], msg=report["errors"])
        resolved = report["specimens"][0]
        self.assertEqual(resolved["colors"], resolved["surfaces"][0]["colors"])
        self.assertIsNone(resolved["radius"])
        del spec["poster_surfaces"]
        self.assertIn("poster_surface must be an object", errors_for(document))

    def test_unreadable_or_unresolved_variants_fail(self) -> None:
        unreadable = showcase("en")
        unreadable["typeface_specimens"][0]["poster_surfaces"][2]["foreground"] = "blue-400"
        errors = errors_for(unreadable)
        self.assertIn("poster_surfaces[2]: foreground (blue-400) on background (primary) in the dark context", errors)
        self.assertIn("below 4.5:1", errors)

        dim_muted = showcase("en")
        dim_muted["typeface_specimens"][0]["poster_surfaces"][1]["muted"] = "neutral-400"
        self.assertIn("poster_surfaces[1]: muted (neutral-400) on background (muted) in the light context", errors_for(dim_muted))

        light_only = showcase("en")
        semantic(light_only, "color")["muted"]["references"].pop("dark")
        self.assertIn("poster_surfaces[3].background (muted) has no known hex, rgb(), or oklch() value in the dark context",
                      errors_for(light_only))

        translucent = showcase("en")
        translucent["typeface_specimens"][0]["poster_surfaces"][3]["background"] = "border"
        self.assertIn("cannot be computed", errors_for(translucent))

        cases = [
            ({"context": "sepia"}, "context must be one of"),
            ({"id": "Primary Light"}, "id must be a lowercase slug"),
            ({"id": "neutral-light"}, "duplicate surface id"),
            ({"label": ""}, "label must be a short name"),
            ({"foreground": "brand-400"}, "poster_surfaces[0].foreground must name a color token in this proposal"),
        ]
        for change, message in cases:
            document = showcase("en")
            document["typeface_specimens"][0]["poster_surfaces"][0].update(change)
            self.assertIn(message, errors_for(document), msg=change)
        empty = showcase("en")
        empty["typeface_specimens"][0]["poster_surfaces"] = []
        self.assertIn("poster_surfaces must be a non-empty array", errors_for(empty))


class DeliveredWeightTests(unittest.TestCase):
    def test_rejects_a_weight_the_typeface_does_not_deliver(self) -> None:
        document = showcase("en")
        primitives(document)["type-sm-medium"]["value"]["font_weight"] = "800"
        self.assertIn(
            "type token type-sm-medium uses weight 800, which typeface system-ui does not deliver",
            errors_for(document),
        )
        primitives(document)["type-sm-medium"]["value"]["font_weight"] = "bold"
        self.assertTrue(VALIDATOR.validate(document)["valid"])

        missing = showcase("en")
        missing["typeface_specimens"][0]["weights"] = [400, 700]
        errors = errors_for(missing)
        self.assertIn("type token type-sm-medium uses weight 500", errors)
        self.assertIn("type token type-xl uses weight 600", errors)
        self.assertIn("add the weight or change the token", errors)

    def test_range_is_inclusive_and_unknowns_are_skipped(self) -> None:
        document = showcase("en")
        document["typeface_specimens"][0]["weights"] = "400..700"
        primitives(document)["type-sm-medium"]["value"]["font_weight"] = "650"
        self.assertTrue(VALIDATOR.validate(document)["valid"], msg=errors_for(document))
        primitives(document)["type-sm-medium"]["value"]["font_weight"] = "300"
        self.assertIn("uses weight 300", errors_for(document))
        primitives(document)["type-sm-medium"]["value"]["font_weight"] = "unknown"
        self.assertTrue(VALIDATOR.validate(document)["valid"])

    def test_matches_by_first_family_or_custom_property(self) -> None:
        document = showcase("ko")
        pretendard = document["typeface_specimens"][1]
        pretendard["weights"] = [400, 700]
        # system-ui still delivers 500, so the default tokens pass.
        self.assertTrue(VALIDATOR.validate(document)["valid"])
        primitives(document)["type-sm-medium"]["value"]["font_family"] = '"Pretendard", system-ui, sans-serif'
        self.assertIn("which typeface Pretendard does not deliver", errors_for(document))
        primitives(document)["type-sm-medium"]["value"]["font_family"] = "var(--font-sans-ko)"
        self.assertIn("which typeface Pretendard does not deliver", errors_for(document))
        # A family no specimen declares is not checked.
        primitives(document)["type-sm-medium"]["value"]["font_family"] = '"Inter", sans-serif'
        self.assertTrue(VALIDATOR.validate(document)["valid"])

    def test_bundled_examples_deliver_their_weights(self) -> None:
        paths = sorted(SKILL.glob("assets/token-proposal*example.json")) + sorted(
            (ROOT / "examples").glob("token-proposal-*.json")
        )
        self.assertGreaterEqual(len(paths), 8)
        # Count the weights the validator actually compares, so the pass is not vacuous.
        checked = []
        original = VALIDATOR.delivers_weight

        def counting(spec, weight):
            checked.append((spec["family"], weight))
            return original(spec, weight)

        VALIDATOR.delivers_weight = counting
        try:
            for path in paths:
                report = VALIDATOR.validate(json.loads(path.read_text(encoding="utf-8")))
                self.assertTrue(report["valid"], msg=(path.name, report["errors"]))
        finally:
            VALIDATOR.delivers_weight = original
        self.assertGreater(len(checked), 0, "no bundled type token is checked against delivered weights")


class BrandColorTests(unittest.TestCase):
    def test_reports_brand_colors_in_three_notations(self) -> None:
        report = VALIDATOR.validate(showcase("en"))
        brand = report["brand_colors"]
        self.assertEqual([item["token"] for item in brand], ["blue-700", "neutral-950", "neutral-0"])
        main = brand[0]
        self.assertEqual(set(main), {"token", "name", "role", "value", "formats", "basis"})
        self.assertEqual(main["name"], "Brand Blue")
        self.assertEqual(main["value"], "oklch(0.487 0.18 259)")
        self.assertEqual(set(main["formats"]), {"hex", "rgb", "oklch", "in_srgb_gamut"})
        self.assertEqual(main["formats"], report["color_formats"]["blue-700"])
        self.assertEqual(main["basis"], "hypothesis")
        self.assertEqual(brand[1]["basis"], "observed")
        # The brand blue is the step primary uses in the light theme.
        self.assertEqual(semantic(showcase("en"), "color")["primary"]["references"]["light"], main["token"])
        self.assertEqual(VALIDATOR.validate(new_system())["brand_colors"], [])

    def test_rejects_unknown_semantic_or_unnamed_brand_colors(self) -> None:
        cases = [
            ([{"token": "primary", "name": "Brand"}], "is a semantic token"),
            ([{"token": "blue-999", "name": "Brand"}], "brand_colors[0].token must name a color primitive"),
            ([{"token": "blue-700"}], "brand_colors[0].name must be a short display name"),
            ([{"token": "blue-700", "name": "Brand", "role": ""}], "role must be a non-empty string"),
            ([{"token": "blue-700", "name": "A"}, {"token": "blue-700", "name": "B"}], "duplicate brand color"),
            ({"token": "blue-700"}, "brand_colors must be an array"),
        ]
        for brand, message in cases:
            document = showcase("en")
            document["brand_colors"] = brand
            self.assertIn(message, errors_for(document), msg=brand)
        unknown = showcase("en")
        primitives(unknown)["blue-700"]["value"] = "unknown"
        self.assertIn("(blue-700) has no known hex", errors_for(unknown))


class SchemaTests(unittest.TestCase):
    def test_schema_declares_the_new_fields(self) -> None:
        schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
        contrast = schema["properties"]["foundations"]["properties"]["color"]["properties"]["semantic"]["items"][
            "properties"]["contrast"]
        pair, pairs = contrast["oneOf"]
        self.assertEqual(pair["properties"]["kind"]["enum"], ["text", "non-text"])
        self.assertEqual(pair["required"], ["against"])
        self.assertEqual(pairs["items"], pair)
        specimen = schema["properties"]["typeface_specimens"]["items"]
        self.assertNotIn("poster_surface", specimen["required"])
        self.assertEqual(specimen["anyOf"], [{"required": ["poster_surface"]}, {"required": ["poster_surfaces"]}])
        surface = specimen["properties"]["poster_surfaces"]["items"]
        self.assertEqual(surface["properties"]["context"]["enum"], ["light", "dark"])
        self.assertEqual(set(surface["required"]), {"id", "label", "context", "background", "foreground"})
        brand = schema["properties"]["brand_colors"]["items"]
        self.assertEqual(brand["required"], ["token", "name"])
        # Print conversions depend on profiles and are not part of the contract.
        self.assertEqual(set(brand["properties"]), {"token", "name", "role", "evidence"})
        # Context names follow the validator, read from it so the two cannot drift apart.
        breakpoint = schema["properties"]["breakpoints"]["items"]["properties"]["name"]
        self.assertEqual(breakpoint["pattern"], VALIDATOR.CONTEXT_NAME.pattern)
        self.assertEqual(set(breakpoint["not"]["enum"]), set(VALIDATOR.RESERVED_CONTEXTS))
        for foundation, block in schema["properties"]["foundations"]["properties"].items():
            references = block["properties"]["semantic"]["items"]["properties"]["references"]
            self.assertEqual(references["propertyNames"]["pattern"], VALIDATOR.CONTEXT_NAME.pattern, foundation)
            # default and light both set the base value, so a token maps one of them.
            self.assertEqual(references["not"], {"required": ["default", "light"]}, foundation)


if __name__ == "__main__":
    unittest.main()
