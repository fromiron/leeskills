#!/usr/bin/env python3
"""The token proposal page shows tokens as drawings with numbers, not as text alone."""

from __future__ import annotations

import copy
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "skills" / "review-visuals" / "scripts"
ASSETS = ROOT / "skills" / "review-visuals" / "assets"
TEMPLATE = ASSETS / "token-proposal-template.html"

sys.dont_write_bytecode = True
sys.path.insert(0, str(SCRIPTS))

import render_token_proposal as renderer  # noqa: E402
import validate_token_proposal as validator  # noqa: E402


def load(name: str) -> dict:
    return json.loads((ASSETS / name).read_text(encoding="utf-8"))


def render(document: dict) -> tuple[dict, str]:
    report = validator.validate(document)
    assert report["valid"], report["errors"]
    html = renderer.render(document, TEMPLATE.read_text(encoding="utf-8"), report)
    return report, html.split("<!-- shell:start -->", 1)[1].split("<!-- shell:end -->", 1)[0]


def style() -> str:
    template = TEMPLATE.read_text(encoding="utf-8")
    return template.split("<style>", 1)[1].split("</style>", 1)[0]


def with_type_scale(document: dict, sizes: list[str]) -> dict:
    document = copy.deepcopy(document)
    primitives = document["foundations"]["typography"]["primitives"]
    base = primitives[0]
    for size in sizes:
        item = copy.deepcopy(base)
        item["name"] = f"type-{size.replace('.', '-').replace('rem', '')}"
        item["value"]["font_size"] = size
        primitives.append(item)
    return document


class CoverTests(unittest.TestCase):
    def test_cover_is_page_one_without_extra_labels(self) -> None:
        _, shell = render(load("token-proposal-new-system-example.json"))
        cover = shell.split('<section class="cover"', 1)[1].split("</section>", 1)[0]
        self.assertIn("<h1", cover)
        self.assertIn("cover-meta", cover)
        # The cover carries no caption, footer row, or badge: only the art,
        # the title, the summary, and the status facts.
        for noise in ("cover-label", "cover-foot", "cover-art-note", "badge"):
            self.assertNotIn(noise, cover)
        # It sits before the document and the sidebar, as page one.
        self.assertLess(shell.index('class="cover"'), shell.index('class="app"'))

    def test_cover_takes_the_brand_color_and_a_readable_text_color(self) -> None:
        report, shell = render(load("token-proposal-new-system-example.json"))
        match = re.search(r'class="cover"[^>]*style="--cover-bg: ([^;]+); --cover-fg: ([^"]+)"', shell)
        self.assertIsNotNone(match)
        background, foreground = match.group(1), match.group(2)
        self.assertGreaterEqual(validator.contrast_ratio(foreground, background), 4.5)

    def test_cover_art_comes_from_radius_and_spacing_tokens(self) -> None:
        _, shell = render(load("token-proposal-example.json"))
        art = shell.split('class="cover-art"', 1)[1].split("</svg>", 1)[0]
        # Three radius tokens (two corners and a full radius) and five spacing
        # arcs plus their frame.
        self.assertEqual(art.count("<path"), 3 + 5 + 1)
        # Without radius or spacing tokens there is nothing to draw, so no art.
        document = load("token-proposal-new-system-example.json")
        document["foundations"].pop("spacing")
        document["foundations"].pop("layout")
        report = validator.validate(document)
        self.assertTrue(report["valid"], report["errors"])
        html = renderer.render(document, TEMPLATE.read_text(encoding="utf-8"), report)
        self.assertNotIn('class="cover-art"', html)


class SidebarTests(unittest.TestCase):
    def test_sidebar_is_the_project_and_a_numbered_index_only(self) -> None:
        _, shell = render(load("token-proposal-example.json"))
        sidebar = shell.split('<aside class="sidebar">', 1)[1].split("</aside>", 1)[0]
        self.assertNotIn("badge", sidebar)
        self.assertNotIn("brand_suffix", sidebar)
        numbers = re.findall(r'<span class="nav-index" aria-hidden="true">(\d\d)</span>', sidebar)
        self.assertEqual(numbers, [f"{index:02d}" for index in range(1, len(numbers) + 1)])


class LadderTests(unittest.TestCase):
    def test_ladder_needs_three_sizes_and_names_px_and_roles(self) -> None:
        document = load("token-proposal-new-system-example.json")
        _, shell = render(document)
        self.assertNotIn('class="poster-ladder"', shell)
        rich = with_type_scale(document, ["0.75rem", "1.25rem", "2rem"])
        _, shell = render(rich)
        ladder = shell.split('class="poster-ladder"', 1)[1].split("</ol>", 1)[0]
        sizes = re.findall(r'<span class="ladder-size">([\d.]+)', ladder)
        self.assertEqual(sizes, ["12", "16", "20", "32"])
        # The size a role uses names that role; no unexplained marker.
        self.assertIn('<span class="ladder-role">text-body</span>', ladder)
        self.assertNotIn("is-base", ladder)

    def test_ladder_rows_use_the_surface_ramp_and_readable_text(self) -> None:
        rich = with_type_scale(load("token-proposal-new-system-example.json"), ["0.75rem", "1.25rem", "2rem"])
        _, shell = render(rich)
        for background, foreground, size in re.findall(
            r'class="ladder-row" style="--row-bg: ([^;]+); --row-fg: ([^;]+); --row-size: ([^;]+);', shell
        ):
            # Every row also holds the 13px size and role labels, so large rows need 4.5:1 too.
            self.assertGreaterEqual(validator.contrast_ratio(foreground, background), 4.5, size)


class SpecimenGlyphTests(unittest.TestCase):
    def test_hero_draws_only_scripts_the_face_declares(self) -> None:
        document = load("token-proposal-example.json")
        for spec in document["typeface_specimens"]:
            # Hangul still reaches the page through the declared fallback; the
            # face itself declares Latin only, so its hero must not show 가.
            spec["scripts"] = ["latin"]
            spec["cjk_fallback"] = ["Noto Sans KR"]
        report = validator.validate(document)
        self.assertTrue(report["valid"], report["errors"])
        html = renderer.render(document, TEMPLATE.read_text(encoding="utf-8"), report)
        self.assertNotIn("Aa 가</p>", html)


class ColorTests(unittest.TestCase):
    def test_ramps_run_from_lightest_to_darkest(self) -> None:
        document = load("token-proposal-example.json")
        primitives = document["foundations"]["color"]["primitives"]
        document["foundations"]["color"]["primitives"] = list(reversed(primitives))
        _, shell = render(document)
        ramp = shell.split('<ol class="ramp" aria-label="gray">', 1)[1].split("</ol>", 1)[0]
        steps = re.findall(r"<strong>([^<]+)</strong>", ramp)
        self.assertEqual(steps, ["0", "10", "30", "60", "90"])

    def test_story_stage_repeats_content_and_is_hidden_from_assistive_technology(self) -> None:
        _, shell = render(load("token-proposal-example.json"))
        story = shell.split('id="color-story"', 1)[1]
        self.assertIn('class="story-stage" aria-hidden="true"', story)
        self.assertIn('class="story-step"', story)

    def test_contrast_ratios_show_the_result_and_required_ratio_in_both_views(self) -> None:
        report, shell = render(load("token-proposal-new-system-example.json"))
        check = next(pair for pair in report["contrast"] if pair["status"] == "pass")
        result = f'{check["ratio"]}:1 · Pass · ≥ {check["minimum"]}:1'
        for section, end in (("story-checks", "</ul>"), ("contrast-check", "</div>")):
            block = shell.split(f'class="{section}"', 1)[1].split(end, 1)[0]
            self.assertIn(result, re.sub(r"<[^>]*>", "", block))


class DrawingTests(unittest.TestCase):
    def test_spacing_is_drawn_magnified_with_the_factor_stated(self) -> None:
        _, shell = render(load("token-proposal-example.json"))
        spacing = shell.split('<section id="spacing"', 1)[1].split("</section>", 1)[0]
        zoom = re.search(r'class="zoomed" style="--zoom: ([\d.]+)"', spacing)
        self.assertIsNotNone(zoom)
        self.assertIn(f"{renderer.svg_number(float(zoom.group(1)))}", spacing.split('class="zoom-note"', 1)[1][:80])
        numbers = re.findall(r'<span class="space-num">([\d.]+)</span>', spacing)
        self.assertEqual(numbers, ["8", "16", "24", "40", "64"])

    def test_frames_keep_their_breakpoint_proportions(self) -> None:
        _, shell = render(load("token-proposal-new-system-example.json"))
        shares = [float(value) for value in re.findall(r"--frame-share: ([\d.]+)%", shell)]
        self.assertEqual(shares, sorted(shares))
        self.assertEqual(shares[-1], 100.0)
        self.assertRegex(shell, r'class="frame-pad" aria-hidden="true"><span>\d+</span>')
        self.assertIn('class="frame-width">≥ 0px</span>', shell)
        self.assertIn('class="frame-width">≥ 64rem (1024px)</span>', shell)

    def test_radius_tokens_are_drawn_at_their_own_size(self) -> None:
        _, shell = render(load("token-proposal-example.json"))
        shapes = re.findall(r'class="radius-shape" style="--token-value: ([^;]+);', shell)
        self.assertEqual(shapes, ["8px", "16px", "999px"])


class ReviewRegressionTests(unittest.TestCase):
    """Defects an independent review found and reproduced."""

    def test_zero_and_undrawable_radii_render_without_dividing_by_zero(self) -> None:
        document = load("token-proposal-example.json")
        radii = {item["name"]: item for item in document["foundations"]["radius"]["primitives"]}
        radii["radius-8"]["value"] = "0"
        radii["radius-16"]["value"] = "0px"
        _, shell = render(document)
        figure = shell.split('class="radius-shapes"', 1)[1].split("</ol>", 1)[0]
        self.assertEqual(re.findall(r'<span class="radius-num">([^<]+)</span>', figure)[:2], ["0px", "0px"])
        radii["radius-16"]["value"] = "0.5em"
        _, shell = render(document)
        figure = shell.split('class="radius-shapes"', 1)[1].split("</ol>", 1)[0]
        # An em radius cannot be drawn at a known size; it stays in the table, never drawn as full.
        self.assertNotIn("radius-16", figure)
        self.assertEqual(figure.count('class="radius-shape"'), 2)

    def test_small_text_is_never_faded_below_its_contrast(self) -> None:
        css = style()
        for selector in (".cover-meta dt", ".cover-summary", ".brand-token", ".brand-role", ".brand-values dt", ".brand-note", ".lch-key", ".ladder-role"):
            rule = re.search(re.escape(selector) + r"\s*\{([^}]*)\}", css)
            self.assertIsNotNone(rule, selector)
            self.assertNotIn("opacity", rule.group(1), selector)
        # Mid-tone brands fail both white and near-black; the fallback still reads.
        for brand in ("#d9480f", "#0b8a5f", "#7c5cff", "oklch(0.6 0.15 30)"):
            text = renderer.Page.readable_on(brand, ["#ffffff", "#111111"], large=False)
            self.assertGreaterEqual(validator.contrast_ratio(text, brand), 4.5, brand)

    def test_single_theme_roles_still_paint_the_interface(self) -> None:
        document = json.loads((ROOT / "examples" / "token-proposal-showcase.en.json").read_text(encoding="utf-8"))
        for item in document["foundations"]["color"]["semantic"]:
            light = item["references"]["light"]
            item["references"] = {"default": light}
            item.pop("contrast", None)
        for spec in document.get("typeface_specimens", []):
            spec.pop("poster_surfaces", None)
        report = validator.validate(document)
        self.assertTrue(report["valid"], report["errors"])
        html = renderer.render(document, TEMPLATE.read_text(encoding="utf-8"), report)
        self.assertRegex(html, r'class="ui-spec" data-context="default"')

    def test_breakpoints_in_em_or_unknown_never_override_the_base(self) -> None:
        document = json.loads((ROOT / "examples" / "token-proposal-showcase.en.json").read_text(encoding="utf-8"))
        for breakpoint in document["breakpoints"]:
            breakpoint["min_width"] = breakpoint["min_width"].replace("rem", "em")
        document["breakpoints"][1]["min_width"] = "unknown"
        unknown_name = document["breakpoints"][1]["name"]
        _, shell = render(document)
        self.assertIn('<span class="frame-width"><span class="unknown">unknown</span></span>', shell)
        css = ExportTests.code(self, shell, "export-css")
        root = css.split(":root {", 1)[1].split("}", 1)[0]
        self.assertEqual(root.count("--page-padding:"), 1, "only the base value belongs on :root")
        widths = [float(width) for width in re.findall(r"@media \(min-width: ([\d.]+)em\)", css)]
        self.assertGreater(len(widths), 1)
        self.assertEqual(widths, sorted(widths))
        self.assertIn(f'[data-context="{unknown_name}"] {{', css)

    def test_a_title_cannot_close_the_css_comment(self) -> None:
        document = load("token-proposal-example.json")
        document["title"] = "Tokens */ v2 /* draft"
        _, shell = render(document)
        css = ExportTests.code(self, shell, "export-css")
        first = css.split("\n", 1)[0]
        self.assertEqual(first.count("*/"), 1, first)
        self.assertTrue(first.endswith("*/"), first)

    def test_export_code_is_a_named_region_and_headings_do_not_skip(self) -> None:
        _, shell = render(load("token-proposal-guided-example.json"))
        self.assertRegex(shell, r'<pre class="export-code" id="export-css" role="region" tabindex="0" aria-labelledby="export-css-title">')
        levels = [int(level) for level in re.findall(r"<h([1-6])\b", shell)]
        for before, after in zip(levels, levels[1:]):
            self.assertLessEqual(after, before + 1, levels)

    def test_copy_button_restores_its_own_label(self) -> None:
        template = TEMPLATE.read_text(encoding="utf-8")
        script = template.split("const status = document.querySelector(\".copy-status\")", 1)[1].split("// Mark the section", 1)[0]
        # Record the original label before the first click. A second click must
        # never capture the success label as the text to restore.
        setup, handler = script.split('button.addEventListener("click"', 1)
        self.assertIn("const label = button.textContent;", setup)
        self.assertNotIn("= button.textContent;", handler)
        self.assertIn("button.textContent = label;", handler)
        self.assertIn("window.clearTimeout(", script)

    def test_ramps_fit_their_row_instead_of_scrolling(self) -> None:
        rule = re.search(r"\n    \.ramp \{([^}]*)\}", style())
        self.assertIsNotNone(rule)
        self.assertNotIn("overflow", rule.group(1))

    def test_categorical_color_groups_keep_their_order(self) -> None:
        document = json.loads((ROOT / "examples" / "token-proposal-showcase.en.json").read_text(encoding="utf-8"))
        authored = [item["name"] for item in document["foundations"]["color"]["primitives"] if item["name"].startswith("chart-light-")]
        _, shell = render(document)
        group = re.search(r'<ol class="ramp" aria-label="chart-light">(.*?)</ol>', shell, re.S)
        self.assertIsNotNone(group)
        shown = ["chart-light-" + step for step in re.findall(r"<strong>([^<]+)</strong>", group.group(1))]
        self.assertEqual(shown, authored)


class VerificationRegressionTests(unittest.TestCase):
    """Defects the independent verification of the fixes found and reproduced."""

    def showcase(self) -> dict:
        return json.loads((ROOT / "examples" / "token-proposal-showcase.en.json").read_text(encoding="utf-8"))

    def export(self, document: dict) -> dict:
        _, shell = render(document)
        return json.loads(ExportTests.code(self, shell, "export-json"))

    def test_intro_keeps_a_wide_table_inside_its_own_scroll_region(self) -> None:
        rule = re.search(r"\n    \.intro \{([^}]*)\}", style())
        self.assertIsNotNone(rule)
        self.assertIn("grid-template-columns: minmax(0, 1fr)", rule.group(1))
        _, shell = render(load("token-proposal-guided-example.json"))
        intro = shell.split('<header class="intro">', 1)[1].split("</header>", 1)[0]
        self.assertIn('id="choices-title"', intro)

    def test_pinned_stage_keeps_two_themes_side_by_side(self) -> None:
        self.assertIn(
            "@media (min-width: 961px) { .ui-specs { grid-template-columns: repeat(auto-fit, minmax(min(160px, 100%), 1fr)); } }",
            style(),
        )

    def test_zero_font_size_renders_and_keeps_the_type_token_as_css(self) -> None:
        for size in ("0px", "0", "0rem"):
            with self.subTest(size=size):
                document = self.showcase()
                types = {item["name"]: item for item in document["foundations"]["typography"]["primitives"]}
                types["type-base"]["value"].update(font_size=size, line_height="1.5rem")
                tokens = self.export(document)
                self.assertNotIn("type-base", tokens["typography"])
                css = tokens["typography"]["$extensions"]["io.github.fromiron.leeskills"]["css"]
                self.assertEqual(css["type-base"]["font-size"], size)

    def test_poster_tags_are_not_tinted_below_the_checked_pair(self) -> None:
        rule = re.search(r"\n    \.poster \.tag \{([^}]*)\}", style())
        self.assertIsNotNone(rule)
        self.assertNotIn("color-mix", rule.group(1))
        self.assertIn("background: none", rule.group(1))

    def test_breakpoints_in_any_unit_reach_the_json_with_their_basis(self) -> None:
        document = self.showcase()
        document["breakpoints"][1]["min_width"] = "48em"
        document["breakpoints"][2]["min_width"] = "clamp(60rem, 80vw, 70rem)"
        tokens = self.export(document)
        group = tokens["breakpoint"]
        key = "io.github.fromiron.leeskills"
        name_em, name_clamp = document["breakpoints"][1]["name"], document["breakpoints"][2]["name"]
        self.assertEqual(group[name_em]["$value"], {"value": 48, "unit": "rem"})
        self.assertEqual(group[name_em]["$extensions"][key]["basis"], "hypothesis")
        self.assertEqual(group["$extensions"][key]["css"][name_clamp], "clamp(60rem, 80vw, 70rem)")
        self.assertEqual(group["$extensions"][key]["basis"][name_clamp], "hypothesis")
        document["breakpoints"][2]["min_width"] = "unknown"
        self.assertNotIn(name_clamp, json.dumps(self.export(document)["breakpoint"]))

    def test_css_only_typography_roles_point_at_defined_properties(self) -> None:
        document = self.showcase()
        types = {item["name"]: item for item in document["foundations"]["typography"]["primitives"]}
        types["type-base"]["value"]["font_family"] = "var(--font-sans)"
        _, shell = render(document)
        tokens = json.loads(ExportTests.code(self, shell, "export-json"))
        css_text = ExportTests.code(self, shell, "export-css")
        key = "io.github.fromiron.leeskills"
        roles = tokens["default"]["typography"]["$extensions"][key]["css"]
        self.assertEqual(roles["text-body"]["font-size"], "var(--type-base-font-size)")
        for reference in roles["text-body"].values():
            self.assertIn(reference[4:-1] + ":", css_text)

    def test_a_declared_surface_named_default_keeps_its_own_colors(self) -> None:
        document = self.showcase()
        _, shell = render(document)
        styles = dict(re.findall(r'<article class="poster" data-context="[^"]+" style="([^"]+)" aria-labelledby="poster-system-ui-([a-z-]+)"', shell)[i][::-1] for i in range(4))
        document["typeface_specimens"][0]["poster_surfaces"][2]["id"] = "default"
        _, shell = render(document)
        renamed = re.search(r'<article class="poster" data-context="dark" style="([^"]+)" aria-labelledby="poster-system-ui-default"', shell)
        self.assertIsNotNone(renamed)
        # The renderer never recognizes a declared surface by its id, so the dark card stays dark.
        self.assertEqual(renamed.group(1), styles["primary-dark"])

    def test_every_context_selector_is_tied_to_the_root_and_zero_is_a_breakpoint(self) -> None:
        document = self.showcase()
        document["breakpoints"][0]["min_width"] = "0"
        names = [item["name"] for item in document["breakpoints"]]
        layout = document["foundations"]["layout"]["semantic"][0]
        base = layout["references"].get("default", next(iter(layout["references"].values())))
        layout["references"]["print"] = base
        layout["references"][names[0]] = base
        _, shell = render(document)
        css = ExportTests.code(self, shell, "export-css")
        # A breakpoint starting at 0 is a media block, so it wins over the base by kind, not by order.
        self.assertIn(f"@media (min-width: 0) {{ /* {names[0]} · hypothesis */", css)
        self.assertIn(':where(:root)[data-context="print"] {', css)
        self.assertNotRegex(css, r"(?m)^\[data-context")
        # The theme block comes last, after every context block.
        self.assertGreater(css.index("\n.dark {"), css.index(':where(:root)[data-context="print"]'))

    def test_css_only_type_roles_list_only_fields_the_css_defines(self) -> None:
        document = self.showcase()
        types = {item["name"]: item for item in document["foundations"]["typography"]["primitives"]}
        types["type-base"]["value"].update(font_family="var(--font-sans)", letter_spacing="unknown")
        _, shell = render(document)
        tokens = json.loads(ExportTests.code(self, shell, "export-json"))
        roles = tokens["default"]["typography"]["$extensions"]["io.github.fromiron.leeskills"]["css"]
        self.assertNotIn("letter-spacing", roles["text-body"])
        self.assertIn("font-size", roles["text-body"])
        primitive = tokens["typography"]["$extensions"]["io.github.fromiron.leeskills"]["css"]["type-base"]
        self.assertEqual(set(primitive), {"font-family", "font-size", "font-weight", "line-height"})

    def test_oklch_hue_stays_below_360(self) -> None:
        page = renderer.Page.__new__(renderer.Page)
        color = renderer.Page.dtcg_color(page, "oklch(0.6 0.1 359.99999)")
        self.assertLess(color["components"][2], 360)

    def test_failed_copy_resets_the_button(self) -> None:
        script = TEMPLATE.read_text(encoding="utf-8").split("} catch (error) {\n            window.clearTimeout", 1)
        self.assertEqual(len(script), 2, "the catch branch must clear the pending reset")
        self.assertIn("button.textContent = label;", script[1].split("const range", 1)[0])

    def test_contrast_wording_never_claims_a_measurement(self) -> None:
        self.assertNotIn("measured contrast", TEMPLATE.read_text(encoding="utf-8"))


class ValidatorRegressionTests(unittest.TestCase):
    def errors(self, document: dict) -> list[str]:
        return validator.validate(document)["errors"]

    def test_contrast_is_checked_in_every_context_either_side_maps(self) -> None:
        document = load("token-proposal-new-system-example.json")
        roles = {item["name"]: item for item in document["foundations"]["color"]["semantic"]}
        roles["surface-page"]["references"] = {"light": "gray-0", "dark": "gray-900"}
        roles["text-primary"]["references"] = {"default": "gray-900"}
        roles["action-primary"]["references"] = {"default": "teal-700"}
        self.assertIn("text-primary on surface-page (dark): contrast 1.0:1 is below the declared 4.5:1", self.errors(document))

    def test_a_default_mapping_is_checked_against_a_primitive_background(self) -> None:
        document = load("token-proposal-new-system-example.json")
        document["foundations"]["color"]["semantic"].append({
            "name": "text-on-plate", "role": "Text on a fixed plate", "status": "proposed",
            "references": {"default": "gray-0", "dark": "gray-900"},
            "contrast": {"against": "gray-0", "minimum": 4.5},
        })
        self.assertIn("text-on-plate on gray-0 (default): contrast 1.0:1 is below the declared 4.5:1", self.errors(document))

    def test_default_is_not_checked_alone_when_the_other_side_falls_back_to_it(self) -> None:
        document = load("token-proposal-new-system-example.json")
        roles = {item["name"]: item for item in document["foundations"]["color"]["semantic"]}
        roles["surface-page"]["references"] = {"default": "gray-0"}
        roles["text-primary"]["references"] = {"light": "gray-900", "dark": "gray-900"}
        report = validator.validate(document)
        contexts = [entry["context"] for entry in report["contrast"] if entry["token"] == "text-primary"]
        self.assertEqual(contexts, ["light", "dark"])

    def test_a_language_mapping_is_checked_in_dark_too(self) -> None:
        document = load("token-proposal-new-system-example.json")
        primitives = document["foundations"]["color"]["primitives"]
        primitives.append(dict(primitives[-1], name="gray-800", value="#333333"))
        primitives.append(dict(primitives[-1], name="gray-50", value="#f5f5f5"))
        roles = {item["name"]: item for item in document["foundations"]["color"]["semantic"]}
        roles["surface-page"]["references"] = {"default": "gray-0", "dark": "gray-900"}
        roles["action-primary"]["references"] = {"default": "teal-700", "dark": "gray-50"}
        # With a dark value, the theme wins over the language, as the export orders it.
        roles["text-primary"]["references"] = {"default": "gray-900", "dark": "gray-50", "ko": "gray-800"}
        report, shell = render(document)
        entry = next(entry for entry in report["contrast"] if (entry["token"], entry["context"]) == ("text-primary", "ko+dark"))
        self.assertEqual((entry["foreground"], entry["status"]), ("#f5f5f5", "pass"))
        self.assertIn("surface-page · ko+dark", shell)
        # Without one, the ko value stays in dark and meets the dark surface.
        roles["text-primary"]["references"] = {"light": "gray-900", "ko": "gray-800"}
        errors = self.errors(document)
        self.assertTrue(any(error.startswith("text-primary on surface-page (ko+dark): contrast") for error in errors), errors)

    def test_a_breakpoint_mapping_follows_the_min_width_cascade(self) -> None:
        document = load("token-proposal-new-system-example.json")
        primitives = document["foundations"]["color"]["primitives"]
        primitives.append(dict(primitives[-1], name="gray-100", value="#eeeeee"))
        names = [item["name"] for item in document["breakpoints"]]
        roles = {item["name"]: item for item in document["foundations"]["color"]["semantic"]}
        narrow, wide = names[0], names[-1]
        roles["surface-page"]["references"] = {"default": "gray-0", wide: "gray-900"}
        roles["text-primary"]["references"] = {"default": "gray-900", narrow: "gray-100"}
        report = validator.validate(document)
        entries = {entry["context"]: entry for entry in report["contrast"] if entry["token"] == "text-primary"}
        # At the wide breakpoint the text still uses its narrower mapping, as the
        # min-width cascade applies it, against the wide surface.
        self.assertEqual(entries[wide]["foreground"], "#eeeeee")
        self.assertEqual(entries[wide]["background"], document["foundations"]["color"]["primitives"][2]["value"])
        self.assertEqual(entries[narrow]["status"], "fail")

    def test_a_language_at_a_breakpoint_is_checked_when_it_shows_a_new_pair(self) -> None:
        document = load("token-proposal-new-system-example.json")
        primitives = document["foundations"]["color"]["primitives"]
        primitives.append(dict(primitives[-1], name="gray-100", value="#eeeeee"))
        wide = document["breakpoints"][-1]["name"]
        roles = {item["name"]: item for item in document["foundations"]["color"]["semantic"]}
        # Korean text is dark, the wide surface is dark: only the two together fail.
        roles["surface-page"]["references"] = {"default": "gray-0", wide: "gray-900"}
        roles["text-primary"]["references"] = {"default": "gray-100", "ko": "gray-900"}
        roles["action-primary"]["references"] = {"default": "teal-700"}
        report = validator.validate(document)
        contexts = [entry["context"] for entry in report["contrast"] if entry["token"] == "text-primary"]
        self.assertIn(f"ko+{wide}", contexts)
        self.assertIn(f"text-primary on surface-page (ko+{wide}): contrast 1.0:1 is below the declared 4.5:1", report["errors"])

    def test_default_and_light_cannot_both_set_the_base(self) -> None:
        document = load("token-proposal-new-system-example.json")
        document["foundations"]["color"]["semantic"][0]["references"]["default"] = "gray-0"
        self.assertTrue(any("maps both default and light" in error for error in self.errors(document)))

    def test_breakpoints_need_their_own_name_width_and_safe_value(self) -> None:
        document = load("token-proposal-new-system-example.json")
        document["breakpoints"].append(dict(document["breakpoints"][0]))
        self.assertTrue(any("duplicate breakpoint" in error for error in self.errors(document)))
        document = load("token-proposal-new-system-example.json")
        first = document["breakpoints"][0]
        document["breakpoints"].append(dict(first, name="tablet", min_width=first["min_width"]))
        self.assertTrue(any("start at the same width" in error for error in self.errors(document)))
        document = load("token-proposal-new-system-example.json")
        document["breakpoints"][0]["min_width"] = "40rem; } body { display: none"
        self.assertTrue(any(error.startswith("breakpoints[0].min_width") for error in self.errors(document)))
        # Non-ASCII digits are no width a browser reads.
        self.assertIsNone(validator.breakpoint_ranks([{"name": "md", "min_width": "٦٤rem"}]).get("md"))

    def test_a_reference_must_name_a_primitive(self) -> None:
        document = load("token-proposal-new-system-example.json")
        document["foundations"]["color"]["semantic"][0]["references"]["light"] = ["gray-0"]
        self.assertTrue(any("must be a primitive name" in error for error in self.errors(document)))
        document = load("token-proposal-new-system-example.json")
        document["foundations"]["color"]["primitives"][0]["name"] = "teal-700\n"
        self.assertTrue(any("lowercase token name" in error for error in self.errors(document)))

    def test_names_that_export_to_the_same_property_are_rejected(self) -> None:
        document = load("token-proposal-new-system-example.json")
        primitives = document["foundations"]["color"]["primitives"]
        primitives.append(dict(primitives[0], name="teal.700", value="#000000"))
        self.assertIn("token names 'teal-700' and 'teal.700' both export as --teal-700; rename one", self.errors(document))

    def test_context_and_breakpoint_names_stay_plain(self) -> None:
        document = load("token-proposal-new-system-example.json")
        document["foundations"]["color"]["semantic"][0]["references"]["$extensions"] = "gray-0"
        self.assertTrue(any("context '$extensions' must be a plain name" in error for error in self.errors(document)))
        for name in ("dark", "md.x", 'a"b', "md\n"):
            with self.subTest(name=name):
                document = load("token-proposal-new-system-example.json")
                document["breakpoints"][0]["name"] = name
                self.assertTrue(any("must be a plain name such as md" in error for error in self.errors(document)))
        document = load("token-proposal-new-system-example.json")
        document["foundations"]["color"]["semantic"][0]["references"]["md\n"] = "gray-0"
        self.assertTrue(any("must be a plain name such as dark or md" in error for error in self.errors(document)))

    def test_a_type_token_field_property_cannot_be_reused_as_a_name(self) -> None:
        document = load("token-proposal-new-system-example.json")
        type_name = document["foundations"]["typography"]["primitives"][0]["name"]
        spacing = document["foundations"]["spacing"]["primitives"]
        spacing.append(dict(spacing[0], name=f"{type_name}-font-size", value="2px"))
        self.assertTrue(any(f"both export as --{type_name}-font-size" in error for error in self.errors(document)))


class ExportTests(unittest.TestCase):
    def showcase(self) -> tuple[dict, str]:
        document = json.loads((ROOT / "examples" / "token-proposal-showcase.en.json").read_text(encoding="utf-8"))
        return render(document)

    def code(self, shell: str, ident: str) -> str:
        import html as html_lib

        match = re.search(rf'id="{ident}"[^>]*><code>(.*?)</code>', shell, re.S)
        self.assertIsNotNone(match, ident)
        return html_lib.unescape(match.group(1))

    def test_css_export_maps_each_context_to_a_selector(self) -> None:
        _, shell = self.showcase()
        css = self.code(shell, "export-css")
        root = css.split(":root {", 1)[1].split("}", 1)[0]
        self.assertIn("--neutral-0: oklch(1 0 0);", root)
        self.assertIn("--background: var(--neutral-0);", root)
        self.assertIn("/* hypothesis */", root)
        dark = css.split(".dark {", 1)[1].split("}", 1)[0]
        self.assertIn("--background: var(--neutral-950);", dark)
        # Each media block names its breakpoint and keeps the hypothesis label.
        self.assertRegex(css, r"@media \(min-width: 48rem\) \{ /\* md · hypothesis \*/\n  :root \{")
        # Typography roles expand into one property per field.
        self.assertIn("--text-body-font-size: var(--type-base-font-size);", css)

    def test_css_export_puts_wider_breakpoints_last_and_wraps_every_context(self) -> None:
        document = load("token-proposal-example.json")
        layout = document["foundations"]["layout"]["semantic"][0]
        layout["references"]["high-contrast"] = layout["references"]["narrow"]
        _, shell = render(document)
        css = self.code(shell, "export-css")
        widths = [int(width) for width in re.findall(r"@media \(min-width: (\d+)px\)", css)]
        self.assertGreater(len(widths), 1)
        self.assertEqual(widths, sorted(widths), "a narrower media block after a wider one would override it")
        self.assertIn('[data-context="high-contrast"] {', css)
        # Every declaration sits inside a rule, so pasting it cannot swallow the next selector.
        depth = 0
        for line in re.sub(r"/\*.*?\*/", "", css, flags=re.S).splitlines():
            if re.match(r"\s*--[a-z0-9-]+\s*:", line):
                self.assertGreater(depth, 0, line)
            depth += line.count("{") - line.count("}")
        self.assertEqual(depth, 0)

    def test_unknown_values_stay_comments(self) -> None:
        _, shell = render(load("token-proposal-example.json"))
        css = self.code(shell, "export-css")
        self.assertRegex(css, r"/\* --[a-z0-9-]+: unknown \*/")
        self.assertNotRegex(css, r": unknown;")

    def assert_design_token_json(self, tokens: dict) -> list[dict]:
        """Check the export against the Design Tokens Format Module 2025.10 and return its tokens."""
        spaces = {"srgb", "srgb-linear", "hsl", "hwb", "lab", "lch", "oklab", "oklch", "display-p3",
                  "a98-rgb", "prophoto-rgb", "rec2020", "xyz-d65", "xyz-d50"}
        found: list[dict] = []

        def resolve(path: str) -> dict:
            node: object = tokens
            for part in path.split("."):
                self.assertIsInstance(node, dict, path)
                self.assertIn(part, node, f"alias {{{path}}} does not resolve")
                node = node[part]
            self.assertIn("$value", node, path)
            return node

        def dimension(value: object, where: str) -> None:
            self.assertIsInstance(value, dict, where)
            self.assertEqual(set(value), {"value", "unit"}, where)
            self.assertIn(value["unit"], {"px", "rem"}, where)
            self.assertIsInstance(value["value"], (int, float), where)

        def walk(node: dict, where: str) -> None:
            for key, child in node.items():
                if key.startswith("$"):
                    self.assertIn(key, {"$type", "$value", "$description", "$extensions"}, where)
                    continue
                self.assertNotRegex(key, r"[.{}]", f"{where}.{key}: names may not contain . {{ }}")
                self.assertIsInstance(child, dict, f"{where}.{key}")
                if "$value" not in child:
                    walk(child, f"{where}.{key}")
                    continue
                value, kind = child["$value"], child.get("$type")
                found.append(child)
                if isinstance(value, str):
                    self.assertRegex(value, r"^\{[^{}]+\}$", f"{where}.{key}: a string value must be an alias")
                    target = resolve(value[1:-1])
                    if kind:
                        self.assertEqual(kind, target["$type"], f"{where}.{key}")
                    continue
                self.assertIn(kind, {"color", "dimension", "typography"}, f"{where}.{key}")
                if kind == "color":
                    self.assertIn(value["colorSpace"], spaces)
                    self.assertEqual(len(value["components"]), 3)
                    if "hex" in value:
                        self.assertRegex(value["hex"], r"^#[0-9a-f]{6}$")
                elif kind == "dimension":
                    dimension(value, f"{where}.{key}")
                else:
                    self.assertEqual(set(value), {"fontFamily", "fontSize", "fontWeight", "letterSpacing", "lineHeight"})
                    dimension(value["fontSize"], f"{where}.{key}.fontSize")
                    dimension(value["letterSpacing"], f"{where}.{key}.letterSpacing")
                    self.assertIsInstance(value["lineHeight"], (int, float))

        walk(tokens, "")
        return found

    def test_json_export_follows_the_design_token_format(self) -> None:
        _, shell = self.showcase()
        tokens = json.loads(self.code(shell, "export-json"))
        self.assert_design_token_json(tokens)
        white = tokens["color"]["neutral-0"]
        self.assertEqual(white["$value"], {"colorSpace": "oklch", "components": [1, 0, 0], "hex": "#ffffff"})
        self.assertEqual(white["$extensions"]["io.github.fromiron.leeskills"]["basis"], "observed")
        self.assertEqual(tokens["dark"]["color"]["background"]["$value"], "{color.neutral-950}")
        self.assertEqual(tokens["light"]["color"]["background"]["$value"], "{color.neutral-0}")
        self.assertEqual(tokens["typography"]["type-base"]["$type"], "typography")
        self.assertEqual(tokens["breakpoint"]["md"]["$value"], {"value": 48, "unit": "rem"})

    def test_json_export_keeps_what_the_format_cannot_express_as_css(self) -> None:
        document = json.loads((ROOT / "examples" / "token-proposal-showcase.en.json").read_text(encoding="utf-8"))
        layout = {item["name"]: item for item in document["foundations"]["layout"]["primitives"]}
        layout["container-72"]["value"] = "min(100%, 72rem)"
        types = {item["name"]: item for item in document["foundations"]["typography"]["primitives"]}
        types["type-base"]["value"]["letter_spacing"] = "-0.01em"
        report, shell = render(document)
        self.assertTrue(report["valid"], report["errors"])
        tokens = json.loads(self.code(shell, "export-json"))
        self.assert_design_token_json(tokens)
        key = "io.github.fromiron.leeskills"
        self.assertEqual(tokens["layout"]["$extensions"][key]["css"]["container-72"], "min(100%, 72rem)")
        self.assertNotIn("container-72", tokens["layout"])
        roles = tokens["default"]["layout"]
        self.assertEqual(roles["$extensions"][key]["css"]["content-width"], "var(--container-72)")
        # An em letter-spacing becomes a length in the font size's own unit.
        self.assertEqual(tokens["typography"]["type-base"]["$value"]["letterSpacing"], {"value": -0.01, "unit": "rem"})

    def test_json_export_keeps_aliases_across_foundations_and_every_example_conforms(self) -> None:
        _, shell = render(load("token-proposal-example.json"))
        tokens = json.loads(self.code(shell, "export-json"))
        self.assert_design_token_json(tokens)
        # Layout roles may point at spacing primitives; those aliases must survive.
        padding = [
            group["layout"]["layout-page-padding"]["$value"]
            for group in tokens.values()
            if isinstance(group, dict) and "layout-page-padding" in group.get("layout", {})
        ]
        self.assertIn("{spacing.space-4}", padding)
        for path in [*sorted((ROOT / "examples").glob("token-proposal-*.json")), *sorted(ASSETS.glob("token-proposal*example*.json"))]:
            with self.subTest(example=path.name):
                _, page = render(json.loads(path.read_text(encoding="utf-8")))
                self.assert_design_token_json(json.loads(self.code(page, "export-json")))

    def test_copy_buttons_have_a_status_region_and_fall_back_to_selection(self) -> None:
        for language, action in (("en", "Copy"), ("ko", "복사"), ("ja", "コピー")):
            _, shell = render(dict(load("token-proposal-guided-example.json"), language=language))
            self.assertEqual(shell.count('class="copy-button"'), 2)
            self.assertIn('class="copy-status" role="status" aria-live="polite"', shell)
            for kind in ("CSS", "JSON"):
                label = re.search(rf'data-copy="export-{kind.lower()}"[^>]*>([^<]+)</button>', shell).group(1)
                self.assertIn(action, label)
                self.assertIn(kind, label)
        template = TEMPLATE.read_text(encoding="utf-8")
        self.assertIn("navigator.clipboard.writeText", template)
        self.assertIn("selection.addRange(range)", template)


class MotionTests(unittest.TestCase):
    def test_scroll_motion_is_progressive_and_never_hides_content(self) -> None:
        css = style()
        guarded = css.split("@supports (animation-timeline: view())", 1)[1].split("@media (max-width", 1)[0]
        self.assertIn("@media (prefers-reduced-motion: no-preference)", guarded)
        for keyframes in ("corner-round", "k-in", "field-pour", "ladder-grow"):
            self.assertIn(f"@keyframes {keyframes}", guarded)
        before = css.split("@supports (animation-timeline: view())", 1)[0]
        # Outside the guarded block nothing animates and nothing starts hidden.
        self.assertNotIn("animation:", before)
        self.assertNotRegex(before, r"opacity:\s*0[;\s]")
        # Print stops pseudo-element animations too, such as the ramp tiles.
        self.assertIn("*, *::before, *::after { animation: none !important;", css.split("@media print", 1)[1])
        # The registered property's initial value is the final state.
        self.assertIn('@property --k { syntax: "<number>"; inherits: false; initial-value: 1; }', css)

    def test_poster_clips_without_becoming_a_scroll_container(self) -> None:
        # A scroll container would capture the ladder's view() timeline, so the
        # samples would never reach their real size while motion is on.
        rule = re.search(r"\n    \.poster \{([^}]*)\}", style()).group(1)
        self.assertIn("overflow: clip;", rule)
        self.assertLess(rule.index("overflow: hidden;"), rule.index("overflow: clip;"), "hidden is only the fallback")
        for selector in (".poster-ladder", ".ladder-row"):
            block = re.search(r"\n    " + re.escape(selector) + r" \{([^}]*)\}", style())
            if block:
                self.assertNotRegex(block.group(1), r"overflow:\s*(?:hidden|auto|scroll)")

    def test_print_shows_every_story_swatch_at_full_strength(self) -> None:
        printed = style().split("@media print", 1)[1]
        self.assertIn(".story[data-active] .story-tile::before { opacity: 1; transform: none; }", printed)

    def test_page_is_light_only_so_swatches_are_never_inverted(self) -> None:
        self.assertIn("color-scheme: only light;", style())


if __name__ == "__main__":
    unittest.main()
