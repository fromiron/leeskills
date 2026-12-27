#!/usr/bin/env python3
"""Tests for typeface specimen posters and opt-in Google Fonts loading."""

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
SKILL = ROOT / "skills" / "review-visuals"
SCRIPTS = SKILL / "scripts"
TEMPLATE = SKILL / "assets" / "token-proposal-template.html"
EXAMPLE = SKILL / "assets" / "token-proposal-new-system-example.json"
GOOGLE_URL = "https://fonts.googleapis.com/css2?family=Inter:wght@400;700&family=Noto+Sans+KR:wght@400;700&display=swap"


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


def example() -> dict:
    return json.loads(EXAMPLE.read_text(encoding="utf-8"))


def google_fonts_example(language: str = "en") -> dict:
    """The new-system example with an Inter poster delivered by Google Fonts."""
    document = example()
    document["language"] = language
    document["typeface_specimens"].append({
        "id": "inter",
        "family": "Inter",
        "category_label": "UI Sans",
        "token_ref": "--font-sans",
        "delivery": "google-fonts",
        "google_fonts_url": GOOGLE_URL,
        "cjk_fallback": ["Noto Sans KR"],
        "weights": [400, 700],
        "license": {"name": "OFL-1.1", "evidence_state": "observed", "evidence": ["Font package license file"]},
        "poster_surface": {"background": "surface-page", "foreground": "text-primary", "border": "text-primary"},
        "headline_specimen": "Booked · Arrived · Cancelled",
        "body_specimen": "Room 2 is free until 11:15.",
        "evidence": [],
        "basis": "hypothesis",
        "rationale": "Candidate web font for dense appointment tables.",
    })
    return document


def render(document: dict) -> tuple[dict, str]:
    report = VALIDATOR.validate(document)
    if not report["valid"]:
        raise AssertionError(report["errors"])
    return report, RENDERER.render(document, TEMPLATE.read_text(encoding="utf-8"), report)


def errors_for(document: dict) -> str:
    return "\n".join(VALIDATOR.validate(document)["errors"])


class GoogleFontsUrlTests(unittest.TestCase):
    def test_accepts_family_and_display_swap_only(self) -> None:
        families, problem = VALIDATOR.google_fonts_families(GOOGLE_URL)
        self.assertIsNone(problem)
        self.assertEqual(families, ["Inter", "Noto Sans KR"])
        for url in (
            "https://fonts.googleapis.com/css2?family=Inter",
            "https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:ital,wght@0,400;1,700&display=swap",
            "https://fonts.googleapis.com/css2?family=Inter:opsz,wght@14..32,100..900",
        ):
            self.assertIsNone(VALIDATOR.google_fonts_families(url)[1], msg=url)

    def test_refuses_text_and_other_exfiltration_paths(self) -> None:
        for url in (
            "https://fonts.googleapis.com/css2?family=Inter&text=Quarterly+churn",
            "https://fonts.googleapis.com/css2?family=Inter&TEXT=Quarterly",
            "https://fonts.googleapis.com/css2?family=Inter&text=Q3%20churn",
            "https://fonts.googleapis.com/css2?family=Inter%26text%3Dchurn",
            "http://fonts.googleapis.com/css2?family=Inter",
            "https://user@fonts.googleapis.com/css2?family=Inter",
            "https://fonts.googleapis.com:443/css2?family=Inter",
            "https://fonts.googleapis.com.evil.example/css2?family=Inter",
            "https://fonts.googleapis.com/css2/../css?family=Inter",
            "https://fonts.googleapis.com/css?family=Inter",
            "https://fonts.googleapis.com/css2?family=Inter#text=churn",
            "https://fonts.googleapis.com/css2?family=Inter&display=block",
            "https://fonts.googleapis.com/css2?family=Inter&display=swap&display=swap",
            "https://fonts.googleapis.com/css2?family=Inter&effect=fire",
            "https://fonts.googleapis.com/css2?family=Inter:wght@400;700<script>",
            "https://fonts.googleapis.com/css2?display=swap",
            "https://cdn.example.com/satoshi.css",
        ):
            self.assertIsNotNone(VALIDATOR.google_fonts_families(url)[1], msg=url)


class SpecimenValidationTests(unittest.TestCase):
    def test_example_is_valid_offline_and_marks_its_hypothesis(self) -> None:
        report = VALIDATOR.validate(example())
        self.assertTrue(report["valid"], msg=report["errors"])
        self.assertEqual(report["font_stylesheets"], [])
        self.assertIn("typeface:ui", report["hypothesis_values"])
        self.assertTrue(all(check["status"] == "pass" for check in report["specimen_contrast"]))

    def test_rejects_low_contrast_poster_pairs(self) -> None:
        document = example()
        document["typeface_specimens"][0]["poster_surface"]["foreground"] = "action-primary"
        self.assertIn("below 4.5:1", errors_for(document))

        dim = example()
        dim["foundations"]["color"]["primitives"].append(
            {"name": "teal-600", "value": "#2a8f87", "evidence": [], "basis": "hypothesis", "rationale": "Test."}
        )
        dim["typeface_specimens"][0]["poster_surface"]["muted"] = "teal-600"
        self.assertIn("muted (teal-600) on background", errors_for(dim))

        # A large display glyph needs 3:1, not 4.5:1.
        display = example()
        display["foundations"]["color"]["primitives"].append(
            {"name": "teal-200", "value": "#99d5cf", "evidence": [], "basis": "hypothesis", "rationale": "Test."}
        )
        display["typeface_specimens"][0]["poster_surface"]["display"] = "teal-200"
        report = VALIDATOR.validate(display)
        self.assertTrue(report["valid"], msg=report["errors"])
        check = next(c for c in report["specimen_contrast"] if c["foreground"] == "teal-200")
        self.assertEqual((check["minimum"], check["status"]), (3.0, "pass"))
        self.assertTrue(3.0 <= check["ratio"] < 4.5, msg=check["ratio"])
        # The same color as body text would fail the 4.5:1 text threshold.
        display["typeface_specimens"][0]["poster_surface"]["foreground"] = "teal-200"
        self.assertIn("foreground (teal-200) on background", errors_for(display))

        pills = example()
        pills["typeface_specimens"][0]["poster_surface"]["light_text"] = "surface-page"
        self.assertIn("light_text (surface-page) on light_surface", errors_for(pills))

    def test_fails_closed_on_unresolved_or_translucent_colors(self) -> None:
        missing = example()
        missing["typeface_specimens"][0]["poster_surface"]["background"] = "brand-400"
        self.assertIn("must name a color token in this proposal", errors_for(missing))

        dark_only = example()
        # surface-page maps only the light theme, so it has no dark value to draw.
        dark_only["typeface_specimens"][0]["poster_surface"].update(
            {"dark_surface": "surface-page", "dark_text": "text-primary"}
        )
        self.assertIn("in the dark context", errors_for(dark_only))

        half = example()
        half["typeface_specimens"][0]["poster_surface"]["dark_surface"] = "gray-900"
        self.assertIn("needs both dark_surface and dark_text", errors_for(half))

        translucent = example()
        translucent["foundations"]["color"]["primitives"].append(
            {"name": "veil", "value": "rgba(15, 118, 110, 0.5)", "evidence": [], "basis": "hypothesis", "rationale": "Test."}
        )
        translucent["typeface_specimens"][0]["poster_surface"]["background"] = "veil"
        self.assertIn("cannot be computed", errors_for(translucent))

    def test_rejects_placeholder_copy(self) -> None:
        for slogan in ("Good typography is invisible.", "A clean product starts with clean type.", "The quick brown fox"):
            document = example()
            document["typeface_specimens"][0]["headline_specimen"] = slogan
            self.assertIn("generic typography placeholder", errors_for(document), msg=slogan)

    def test_font_delivery_rules(self) -> None:
        local_with_url = example()
        local_with_url["typeface_specimens"][0]["google_fonts_url"] = "https://fonts.googleapis.com/css2?family=Inter"
        self.assertIn("only allowed with", errors_for(local_with_url))

        undeclared = google_fonts_example()
        undeclared["typeface_specimens"][1]["cjk_fallback"] = []
        undeclared["typeface_specimens"][1]["google_fonts_url"] = GOOGLE_URL
        self.assertIn("which this specimen does not declare", errors_for(undeclared))

        leaking = google_fonts_example()
        leaking["typeface_specimens"][1]["google_fonts_url"] = GOOGLE_URL + "&text=Room+2"
        self.assertIn("text= would send", errors_for(leaking))

        unknown_license = example()
        unknown_license["typeface_specimens"][0].update(
            {
                "family": "Satoshi", "delivery": "local", "cjk_fallback": ["Pretendard"],
                "license": {"name": "unknown", "evidence_state": "unknown"},
            }
        )
        self.assertIn("add an open decision that names 'Satoshi'", errors_for(unknown_license))
        unknown_license["decisions"]["open"].append("Satoshi: confirm hosting and license before adoption.")
        self.assertTrue(VALIDATOR.validate(unknown_license)["valid"])

    def test_latin_family_on_cjk_pages_needs_a_fallback(self) -> None:
        for language in ("ko", "ja"):
            document = google_fonts_example(language)
            document["typeface_specimens"][1]["cjk_fallback"] = []
            document["typeface_specimens"][1]["google_fonts_url"] = "https://fonts.googleapis.com/css2?family=Inter&display=swap"
            self.assertIn("cjk_fallback", errors_for(document), msg=language)
            covered = copy.deepcopy(document)
            covered["typeface_specimens"][1]["scripts"] = ["latin", "hangul", "kana", "han"]
            self.assertTrue(VALIDATOR.validate(covered)["valid"], msg=language)
        # Hangul in an English page's specimen copy needs a fallback too.
        mixed = google_fonts_example("en")
        mixed["typeface_specimens"][1]["cjk_fallback"] = []
        mixed["typeface_specimens"][1]["google_fonts_url"] = "https://fonts.googleapis.com/css2?family=Inter"
        mixed["typeface_specimens"][1]["body_specimen"] = "김민지 arrived at 10:30."
        self.assertIn("hangul", errors_for(mixed))
        # A CSS keyword such as system-ui is the platform's own stack.
        self.assertTrue(VALIDATOR.validate(dict(example(), language="ko"))["valid"])


class HtmlNetworkTests(unittest.TestCase):
    def test_default_page_stays_offline(self) -> None:
        report, html = render(example())
        self.assertEqual(report["font_stylesheets"], [])
        self.assertTrue(VALIDATOR.validate_html(html)["valid"])
        # The string catalog mentions Google Fonts for the notice; the head and
        # the rendered body must not reference it.
        head = html.split("</head>", 1)[0]
        shell = html.split("<!-- shell:start -->", 1)[1].split("<!-- shell:end -->", 1)[0]
        self.assertNotIn("fonts.googleapis.com", head + shell)
        injections = (
            '<link rel="stylesheet" href="https://example.com/x.css">',
            '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter">',
            '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>',
            '<script src="https://example.com/x.js"></script>',
            '<img src="//example.com/pixel.png" alt="">',
            '<iframe src="https://example.com"></iframe>',
            '<div style="background: url(https://example.com/x.png)"></div>',
            '<style>@import "https://example.com/x.css";</style>',
            '<base href="https://example.com/">',
        )
        for snippet in injections:
            page = html.replace("</body>", snippet + "</body>", 1)
            result = VALIDATOR.validate_html(page)
            self.assertFalse(result["valid"], msg=snippet)
            self.assertTrue(any("cannot load this external resource" in error for error in result["errors"]), msg=snippet)
        # A link people may follow is not a resource load; a data: icon is local.
        page = html.replace("</body>", '<a href="https://example.com">Docs</a></body>', 1)
        self.assertTrue(VALIDATOR.validate_html(page)["valid"])
        self.assertIn('<link rel="icon" href="data:,">', html)

    def test_opt_in_allows_only_the_declared_stylesheet(self) -> None:
        report, html = render(google_fonts_example())
        self.assertEqual(report["font_stylesheets"], [GOOGLE_URL])
        self.assertIn('<link rel="preconnect" href="https://fonts.googleapis.com">', html)
        self.assertIn('<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>', html)
        self.assertIn(GOOGLE_URL.replace("&", "&amp;"), html)
        checked = VALIDATOR.validate_html(html, report["font_stylesheets"])
        self.assertTrue(checked["valid"], msg=checked["errors"])
        self.assertEqual(checked["font_stylesheets"], [GOOGLE_URL])
        # Without the proposal JSON, the same page is refused.
        self.assertFalse(VALIDATOR.validate_html(html)["valid"])
        # A different Google Fonts stylesheet than the declared one is refused.
        other = html.replace("Noto+Sans+KR", "Roboto")
        self.assertFalse(VALIDATOR.validate_html(other, report["font_stylesheets"])["valid"])
        leaking = html.replace("display=swap", "text=Room+2")
        self.assertFalse(VALIDATOR.validate_html(leaking, report["font_stylesheets"])["valid"])
        extra = html.replace("</body>", '<script src="https://example.com/x.js"></script></body>', 1)
        self.assertFalse(VALIDATOR.validate_html(extra, report["font_stylesheets"])["valid"])

    def test_cli_checks_html_against_its_proposal(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "proposal.json"
            output = Path(directory) / "proposal.html"
            source.write_text(json.dumps(google_fonts_example(), ensure_ascii=False), encoding="utf-8")
            rendered = subprocess.run(
                [sys.executable, str(SCRIPTS / "render_token_proposal.py"), str(source), "--output", str(output)],
                capture_output=True, text=True, encoding="utf-8", check=False,
            )
            self.assertEqual(rendered.returncode, 0, msg=rendered.stdout + rendered.stderr)
            for arguments, expected in (([str(source), "--html", str(output)], 0), (["--html", str(output)], 1)):
                checked = subprocess.run(
                    [sys.executable, str(SCRIPTS / "validate_token_proposal.py"), *arguments],
                    capture_output=True, text=True, encoding="utf-8", check=False,
                )
                self.assertEqual(checked.returncode, expected, msg=checked.stdout)


class PosterRenderTests(unittest.TestCase):
    def test_posters_render_localized_in_three_languages(self) -> None:
        template = TEMPLATE.read_text(encoding="utf-8")
        style = template.split("<style>", 1)[1].split("</style>", 1)[0]
        defined = set(re.findall(r"\.([a-z][a-z0-9-]*)", style))
        expectations = {
            "en": ("Typeface specimens", "Aa</p>", ("Glyphs", "Light surface", "Delivery", "License")),
            "ko": ("서체 견본", "Aa 가</p>", ("글리프", "밝은 표면", "제공 방식", "라이선스")),
            "ja": ("書体見本", "Aa あ</p>", ("グリフ", "明るい面", "配信方法", "ライセンス")),
        }
        for language, (title, hero, labels) in expectations.items():
            document = google_fonts_example(language)
            # The hero draws the page language's glyph only from a face that
            # declares that script; system-ui declares Latin, Hangul, and kana here.
            document["typeface_specimens"][0]["scripts"] = ["latin", "hangul", "kana", "han"]
            if language == "ja":
                document["typeface_specimens"][1]["cjk_fallback"] = ["Noto Sans JP"]
                document["typeface_specimens"][1]["google_fonts_url"] = (
                    "https://fonts.googleapis.com/css2?family=Inter:wght@400;700&family=Noto+Sans+JP:wght@400;700&display=swap"
                )
            report, html = render(document)
            shell = html.split("<!-- shell:start -->", 1)[1].split("<!-- shell:end -->", 1)[0]
            self.assertIn(title, shell)
            self.assertIn(hero, shell)
            for label in labels:
                self.assertIn(label, shell, msg=(language, label))
            if language != "en":
                for english in ("Glyphs", "Headline", "Light surface", "Weights", "Delivery", "License", "Self-hosted"):
                    self.assertNotIn(f">{english}<", shell, msg=(language, english))
            self.assertEqual(shell.count('class="poster"'), 2)
            self.assertIn("01 / 02", shell)
            self.assertEqual(html.count('data-basis="hypothesis"'), len(report["hypothesis_values"]))
            used = {name for value in re.findall(r'class="([^"]+)"', shell) for name in value.split()}
            self.assertEqual(sorted(used - defined), [], msg="poster classes missing from the template stylesheet")
            self.assertTrue(VALIDATOR.validate_html(html, report["font_stylesheets"])["valid"])
            # The light pair renders; the undecided dark theme draws no dark pills.
            self.assertIn("Aa 400", shell)
            self.assertEqual(shell.count('class="poster-pair"'), 1)

    def test_template_keeps_neutral_chrome_and_no_tonal_ramp(self) -> None:
        template = TEMPLATE.read_text(encoding="utf-8")
        style = template.split("<style>", 1)[1].split("</style>", 1)[0]
        posters = style.split("/* Typeface specimen posters.", 1)[1].split("/* Layout frames */", 1)[0]
        self.assertNotIn("box-shadow", posters)
        self.assertNotIn("gradient", posters)
        self.assertIn("var(--poster-bg)", posters)
        self.assertIn("text-box: trim-both cap alphabetic", posters)
        self.assertNotRegex(style, r"(?:https?:)?//[a-z]")


if __name__ == "__main__":
    unittest.main()
