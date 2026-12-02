#!/usr/bin/env python3
"""Behavior tests for the flow map page: the drawing, its key, the list version, and print."""

from __future__ import annotations

import importlib.util
import json
import re
import subprocess
import sys
import tempfile
import unittest
from html import unescape
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
PYTHON = sys.executable
SKILL = ROOT / "skills" / "map-flows"
SCRIPTS = SKILL / "scripts"
FIXTURE = ROOT / "evals" / "fixtures" / "flow-app"
BEFORE = FIXTURE / "before" / "ux-flows" / "log-workout.flow.json"
AFTER = FIXTURE / "after" / "ux-flows" / "log-workout.flow.json"
LANGUAGES = ("en", "ko", "ja")
STRINGS = json.loads((SKILL / "assets" / "flow-page-strings.json").read_text(encoding="utf-8"))
TEMPLATE = (SKILL / "assets" / "flow-page-template.html").read_text(encoding="utf-8")
STYLE = TEMPLATE.split("<style>", 1)[1].split("</style>", 1)[0]


def load_renderer() -> Any:
    spec = importlib.util.spec_from_file_location("render_flow_page_tests", SCRIPTS / "render_flow.py")
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(SCRIPTS))
    try:
        spec.loader.exec_module(module)
    finally:
        sys.path.remove(str(SCRIPTS))
    return module


RENDER = load_renderer()


def render(path: Path, language: str = "en") -> str:
    completed = subprocess.run(
        [PYTHON, str(SCRIPTS / "render_flow.py"), str(path), "--language", language],
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert completed.returncode == 0, completed.stderr
    return completed.stdout


def analysis_of(path: Path) -> dict[str, Any]:
    completed = subprocess.run(
        [PYTHON, str(SCRIPTS / "analyze_flow.py"), str(path)],
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert completed.returncode == 0, completed.stderr
    return json.loads(completed.stdout)


def media_block(style: str, query: str) -> str:
    """The body of one @media block, matched by its query, braces balanced."""
    start = style.index(query)
    depth = 0
    for index in range(style.index("{", start), len(style)):
        if style[index] == "{":
            depth += 1
        elif style[index] == "}":
            depth -= 1
            if depth == 0:
                return style[start:index]
    raise AssertionError(f"unbalanced block for {query}")


def journey_block(html: str, journey: str) -> str:
    start = html.index(f'<div class="sub" id="journey-{journey}-map">')
    return html[start : html.index("</figure>", start)]


def texts(fragment: str, css_class: str, tag: str = "text") -> list[str]:
    """Visible text of every element with this class, tags stripped."""
    pattern = rf'<{tag} class="{css_class}[^"]*"[^>]*>(.*?)</{tag}>'
    return [unescape(re.sub(r"<[^>]+>", "", match)) for match in re.findall(pattern, fragment)]


def list_cards(block: str) -> list[str]:
    return [unescape(re.sub(r"<[^>]+>", "", name)) for name in re.findall(r"<h4>(.*?)</h4>", block)]


def sign_in_map() -> dict[str, Any]:
    """A shopper pays for a cart; a declined card can be corrected."""

    def transition(tid: str, source: str, target: str, action: str, **extra: Any) -> dict[str, Any]:
        item = {
            "id": tid,
            "from": source,
            "to": target,
            "action": action,
            "actor": "user",
            "intent": "approved",
            "evidence": {"state": "unknown"},
        }
        item.update(extra)
        return item

    return {
        "schema_version": "1.0",
        "map": "checkout",
        "title": "Checkout",
        "product": "Test shop",
        "facts": [{"id": "card-declined", "description": "The provider rejects the card."}],
        "states": [
            {"id": "cart", "kind": "screen", "label": "Cart"},
            {"id": "payment", "kind": "screen", "label": "Payment"},
            {"id": "declined", "kind": "inline", "role": "failure", "label": "Card declined"},
            {"id": "done", "kind": "screen", "label": "Order confirmed"},
        ],
        "transitions": [
            transition("cart.pay", "cart", "payment", "Open payment"),
            transition("payment.pay", "payment", "done", "Pay", requires=["!card-declined"]),
            transition("payment.decline", "payment", "declined", "Pay with a declined card", requires=["card-declined"]),
            transition("declined.fix", "declined", "payment", "Choose another card", effects=["!card-declined"]),
        ],
        "journeys": [
            {
                "id": "buy",
                "user": "A shopper",
                "goal": "Pay for the cart",
                "success_condition": "An order number is shown.",
                "entry": "cart",
                "success": ["done"],
                "critical": True,
                "scenarios": [{"id": "declined-card", "description": "The card is declined.", "facts": ["card-declined"]}],
            }
        ],
        "unknowns": [],
    }


class FlowMapPageTests(unittest.TestCase):
    maxDiff = None
    pages: dict[tuple[str, str], str] = {}

    @classmethod
    def setUpClass(cls) -> None:
        for name, path in (("before", BEFORE), ("after", AFTER)):
            for language in LANGUAGES:
                cls.pages[(name, language)] = render(path, language)

    def render_map(self, flow: dict[str, Any], language: str = "en") -> str:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "checkout.flow.json"
            path.write_text(json.dumps(flow, ensure_ascii=False), encoding="utf-8")
            return render(path, language)

    # --- One drawing per journey, reused by print bands ------------------

    def test_each_journey_has_one_drawing_that_print_bands_reuse(self) -> None:
        for (name, language), html in self.pages.items():
            drawings = re.findall(r'<g id="(journey-[a-z0-9-]+)-drawing">', html)
            self.assertEqual(len(drawings), 2, msg=(name, language))
            for prefix in drawings:
                block = html[html.index(f'<div class="sub" id="{prefix}-map">') :]
                bands = re.findall(r'<svg class="map-band"[^>]*>(.*?)</svg>', block.split("</figure>", 1)[0])
                self.assertGreater(len(bands), 1)
                # A band holds only a reference to the drawing; the drawing is never repeated.
                self.assertEqual(set(bands), {f'<use href="#{prefix}-drawing"/>'})
            self.assertEqual(html.count("<svg xmlns"), 2, msg="one visual map per journey")

    def test_print_bands_tile_the_drawing_and_never_cut_a_card(self) -> None:
        html = self.pages[("before", "en")]
        block = journey_block(html, "log-workout")
        drawing = block.split('class="map-svg"', 1)[1].split("</svg>", 1)[0]
        height = float(re.search(r'class="map-svg" width="\d+" height="(\d+)"', block).group(1))
        boxes = [
            (float(y), float(y) + float(h))
            for y, h in re.findall(r'<rect class="card-box" x="[\d.]+" y="([\d.]+)" width="\d+" height="([\d.]+)"', drawing)
        ]
        self.assertEqual(len(boxes), len(list_cards(block)))
        views = [tuple(map(float, view.split())) for view in re.findall(r'class="map-band"[^>]*viewBox="([^"]+)"', block)]
        self.assertEqual(views[0][1], 0.0)
        for (_, top, _, size), (_, following, _, _) in zip(views, views[1:]):
            self.assertAlmostEqual(top + size, following, places=1, msg="bands must abut")
        self.assertAlmostEqual(views[-1][1] + views[-1][3], height, places=1)
        for _, top, _, _ in views[1:]:
            self.assertFalse(any(start < top < end for start, end in boxes), msg=f"cut at {top} splits a card")
        # The off-route divider stays with the cards it introduces.
        label = float(re.search(r'<text class="divider-label" x="[\d.]+" y="([\d.]+)"', drawing).group(1))
        above = max(end for _, end in boxes if end < label)
        self.assertTrue(any(above < top < label - 9 for _, top, _, _ in views), msg="cut between the route and the divider")

    # --- The list version is the accessible map --------------------------

    def test_list_version_is_the_accessible_map_at_every_width(self) -> None:
        flow = json.loads(BEFORE.read_text(encoding="utf-8"))
        labels = {state["id"]: state["label"] for state in flow["states"]}
        for language in LANGUAGES:
            html = self.pages[("before", language)]
            strings = STRINGS[language]
            block = journey_block(html, "log-workout")
            # The figure is named by its journey and the Map heading, so two maps are told apart.
            self.assertIn(
                '<figure class="map" aria-labelledby="journey-log-workout-title journey-log-workout-map-title">', block
            )
            self.assertIn('<h3 id="journey-log-workout-map-title">', block)
            # The key, the drawing, and the bands are each hidden; the list is not.
            visual = block.split('<div class="map-visual">', 1)[1].split('<div class="map-list">', 1)[0]
            self.assertIn('<ul class="legend" aria-hidden="true">', visual)
            self.assertRegex(visual, r'<svg xmlns="[^"]+" class="map-svg"[^>]*aria-hidden="true"')
            self.assertIn('<div class="map-bands" aria-hidden="true">', visual)
            # The only focusable element is the drawing's scroll region, named in words.
            drawing_region = re.findall(r'<div class="scroll map-drawing" role="region" tabindex="0" aria-label="([^"]+)">', visual)
            self.assertEqual(len(drawing_region), 1)
            goal = next(item["goal"] for item in flow["journeys"] if item["id"] == "log-workout")
            self.assertEqual(unescape(drawing_region[0]), strings["map_drawing_label"].format(goal=goal))
            self.assertEqual(len(re.findall(r"tabindex|<a |<button", visual)), 1)
            self.assertNotRegex(visual.split('<ul class="legend"', 1)[1].split("</ul>", 1)[0], r"tabindex")
            listed = block.split('<div class="map-list">', 1)[1]
            self.assertEqual(sorted(list_cards(listed)), sorted(labels[state] for state in labels))
            actions = texts(listed, "map-row-action", "span")
            self.assertEqual(sorted(actions), sorted(item["action"] for item in flow["transitions"]))
            for item in flow["transitions"]:
                if item["to"] != item["from"]:
                    self.assertIn(strings["row_to"].format(state=labels[item["to"]]), unescape(listed))
            # Route steps are announced in words; status words are the long forms the tables use.
            self.assertIn(strings["step_label"].format(n=1) + strings["label_separator"], listed)
            self.assertIn(strings["ev_measured"], listed)
            self.assertIn(strings["map_off_route"], listed)

    def test_list_names_which_input_failed_on_a_partly_blocked_step(self) -> None:
        listed = journey_block(self.pages[("before", "en")], "log-workout").split('<div class="map-list">', 1)[1]
        row = next(item for item in listed.split('<li class="map-row">') if "Activate “Add set”" in item)
        self.assertIn("Blocked · keyboard", row)
        self.assertIn("keyboard: blocked", row)
        self.assertIn("pointer: reached", row)

    def test_list_replaces_the_drawing_only_on_screens_narrower_than_a_phone_breakpoint(self) -> None:
        self.assertRegex(STYLE, r"\.visually-hidden,\s*\.map-list \{[^}]*clip-path: inset\(50%\)")
        phone = media_block(STYLE, "@media screen and (max-width: 600px)")
        self.assertRegex(phone, r"\.map-visual, \.map-caption-wires \{ display: none; \}")
        self.assertRegex(phone, r"\.map-list \{[^}]*position: static;[^}]*clip-path: none;")
        self.assertIn('content: attr(data-label) / "";', phone)
        self.assertIn(".scenario-table :is(table, tbody, tr, th, td) { display: block; }", phone)

    def test_scenarios_keep_table_semantics_and_name_columns_when_stacked(self) -> None:
        html = self.pages[("before", "ko")]
        strings = STRINGS["ko"]
        table = html.split('<div class="scroll scenario-table"', 1)[1].split("</table>", 1)[0]
        self.assertIn('<table role="table">', table)
        self.assertIn('<th scope="row" role="rowheader">', table)
        for key in ("col_design", "col_product", "col_effort", "col_recovery"):
            self.assertIn(f'data-label="{strings[key]}"', table)
        self.assertEqual(table.count('role="cell"'), 4 * table.count('role="rowheader"'))

    def test_scroll_areas_are_named_regions_that_take_focus_only_while_they_scroll(self) -> None:
        html = self.pages[("before", "en")]
        self.assertEqual(html.count('<div class="scroll '), 6, msg="two scenario tables, two drawings, transitions, runs")
        labelled = re.findall(r'<div class="scroll [^"]+" role="(?:region|group)" tabindex="0" aria-labelledby="([^"]+)">', html)
        named = re.findall(r'<div class="scroll [^"]+" role="region" tabindex="0" aria-label="([^"]+)">', html)
        self.assertEqual(len(labelled) + len(named), 6)
        # A table inside a section named by the same heading is a group, not a second landmark.
        for section in ("transitions", "runs"):
            self.assertIn(f'role="group" tabindex="0" aria-labelledby="{section}-title"', html)
            self.assertIn(f'<section class="section" id="{section}" aria-labelledby="{section}-title">', html)
        names = []
        for targets in labelled:
            for target in targets.split():
                self.assertIn(f'id="{target}"', html)
            names.append(targets)
        names += named
        # Two journeys' scenario tables and drawings never share a name.
        self.assertEqual(len(set(names)), len(names))
        self.assertIn('aria-labelledby="journey-log-workout-title journey-log-workout-scenarios-title"', html)
        # Markup keeps every area focusable; the script drops the tab stop while an area fits,
        # so a table stacked on a phone or a drawing that fits adds no empty stop.
        script = TEMPLATE.split("<script>", 1)[1]
        self.assertIn('document.querySelectorAll(".scroll[tabindex]")', script)
        self.assertIn("area.scrollWidth > area.clientWidth", script)
        self.assertIn('area.removeAttribute("tabindex")', script)
        # Role and name follow the tab stop, so a drawing that fits is no empty landmark.
        self.assertIn('const naming = ["role", "aria-label", "aria-labelledby"];', script)
        self.assertIn("area.removeAttribute(name)", script)
        self.assertIn("ResizeObserver", script)

    def test_drawing_keeps_full_size_and_the_key_moves_beside_it_only_where_both_fit(self) -> None:
        # Never scaled down: the drawing keeps its width and height, and its region scrolls instead.
        self.assertIn(".map-svg { display: block; max-width: none;", STYLE)
        self.assertNotRegex(STYLE, r"\.map-svg \{[^}]*height: auto")
        # The key goes beside only where the column left holds KEY_BESIDE_MAX at full size.
        query = re.search(r"@container \(min-width: calc\(14rem \+ (\d+)px \+ (\d+)px\)\)", STYLE)
        self.assertIsNotNone(query)
        gap, column = map(int, query.groups())
        self.assertEqual(column, RENDER.KEY_BESIDE_MAX)
        beside = STYLE[query.end() :]
        self.assertIn("grid-template-columns: 14rem minmax(0, 1fr);", beside.split("}", 1)[0])
        self.assertIn("gap: var(--space-4);", beside.split("}", 1)[0])
        space = int(re.search(r"--space-4: (\d+)px;", STYLE).group(1))
        self.assertEqual(gap, space, msg="the query adds the same gap the grid uses")
        # At the widest reading column the key fits beside a drawing of KEY_BESIDE_MAX.
        doc = int(re.search(r"--doc-width: (\d+)px;", STYLE).group(1))
        padding = int(re.search(r"--space-5: (\d+)px;", STYLE).group(1))
        self.assertGreaterEqual(doc - 2 * padding - 2, 14 * 16 + gap + column)
        self.assertRegex(STYLE, r"\.map:not\(\.map-wide\) \.legend \{[^}]*position: sticky;")
        # Both bundled drawings fit beside the key.
        for (name, language), html in self.pages.items():
            widths = [int(value) for value in re.findall(r'class="map-svg" width="(\d+)"', html)]
            self.assertTrue(all(width <= RENDER.KEY_BESIDE_MAX for width in widths), msg=(name, language, widths))
            self.assertNotIn('class="map map-wide"', html)

    def test_a_page_with_a_drawing_too_wide_for_the_key_puts_every_key_above(self) -> None:
        flow = sign_in_map()
        # Many back links from the last card widen the left side of the drawing.
        for index in range(40):
            flow["states"].append({"id": f"extra-{index}", "kind": "screen", "label": f"Extra {index}"})
            source = "payment" if index == 0 else f"extra-{index - 1}"
            flow["transitions"].append(
                {
                    "id": f"extra-{index}.go",
                    "from": source,
                    "to": f"extra-{index}",
                    "action": "Continue",
                    "actor": "user",
                    "intent": "approved",
                    "evidence": {"state": "unknown"},
                }
            )
            flow["transitions"].append(
                {
                    "id": f"extra-{index}.back",
                    "from": f"extra-{index}",
                    "to": "cart",
                    "action": "Back to the cart",
                    "actor": "user",
                    "intent": "approved",
                    "evidence": {"state": "unknown"},
                }
            )
        html = self.render_map(flow)
        width = int(re.search(r'class="map-svg" width="(\d+)"', html).group(1))
        self.assertGreater(width, RENDER.KEY_BESIDE_MAX)
        self.assertIn('<figure class="map map-wide"', html)
        self.assertRegex(html, rf'class="map-svg" width="{width}" height="\d+" viewBox="0 0 {width} \d+"')

    # --- The key above the drawing -----------------------------------------

    def test_legend_precedes_the_drawing_in_the_row_words_and_order(self) -> None:
        for language in LANGUAGES:
            strings = STRINGS[language]
            block = journey_block(self.pages[("before", language)], "log-workout")
            self.assertLess(block.index('<ul class="legend"'), block.index('class="map-svg"'))
            legend = block.split('<ul class="legend" aria-hidden="true">', 1)[1].split("</ul>", 1)[0]
            items = re.findall(r"<li>(.*?)</li>", legend)
            words = [
                unescape(re.sub(r"<[^>]+>", "", item.split('<b class="legend-word">', 1)[1].split("</b>", 1)[0]))
                if "legend-word" in item
                else ""
                for item in items
            ]
            either = strings["status_blocked"] + strings["or_separator"] + strings["status_diverged"]
            self.assertEqual(
                words,
                [
                    strings["status_verified"],
                    strings["status_seen"],
                    strings["status_inferred"],
                    strings["status_unknown"],
                    either,
                    either,
                    "",
                    "",
                    strings["role_failure"],
                    strings["or_separator"].join(
                        (strings["recovery_exit-only"].upper(), strings["recovery_trapped"].upper(), strings["role_stuck"])
                    ),
                    strings["role_goal"],
                ],
            )
            # The words are the ones the rows print, so a reader can match them by eye.
            rows = texts(block, "row-status")
            for word in words[:4]:
                if word in (strings["status_verified"], strings["status_seen"]):
                    self.assertIn(word, rows)
            # A term keeps its separator, so a line never starts with "/" or "／".
            first_term = strings["recovery_exit-only"].upper() + strings["or_separator"].rstrip()
            self.assertIn(f"<span>{first_term}</span>", legend)
            # The two × positions are told apart in words, not only by position.
            for key in ("legend_drift", "legend_partial"):
                self.assertIn(unescape(strings[key]).split("×")[0] + "×", unescape(legend))
            self.assertIn('class="route-band"', legend)
            self.assertIn('class="row-step"', legend)
            for style in ("card-failure", "card-stuck", "card-goal"):
                self.assertIn(f'<g class="{style}">', legend)

    def test_caption_describes_position_and_the_route_order(self) -> None:
        for language in LANGUAGES:
            strings = STRINGS[language]
            block = journey_block(self.pages[("before", language)], "log-workout")
            caption = unescape(block.split("<p>", 1)[1].split("</p>", 1)[0])
            self.assertIn(strings["map_caption"], caption)
            self.assertIn(strings["map_caption_wires"], caption)
        self.assertIn("down the page", STRINGS["en"]["map_caption_wires"])
        self.assertNotIn("forward", STRINGS["en"]["map_caption_wires"])

    def test_korean_dead_end_and_blocked_step_use_different_words(self) -> None:
        self.assertEqual(STRINGS["ko"]["role_stuck"], "진행 불가")
        self.assertNotEqual(STRINGS["ko"]["role_stuck"], STRINGS["ko"]["status_blocked"])

    # --- Wires ---------------------------------------------------------------

    def test_partly_blocked_wire_carries_a_stop_at_its_start(self) -> None:
        block = journey_block(self.pages[("before", "en")], "log-workout")
        drawing = block.split('class="map-svg"', 1)[1].split("</svg>", 1)[0]
        # workout.add-set reached with pointer and blocked with keyboard: one stop at a wire start.
        self.assertEqual(drawing.count('class="stop-halo"'), 1)
        self.assertGreaterEqual(drawing.count('class="stop"'), 2, msg="drift wires keep their stop at the end")
        after = journey_block(self.pages[("after", "en")], "log-workout")
        self.assertNotIn('class="stop-halo"', after.split('class="map-svg"', 1)[1])

    def test_each_evidence_level_has_one_ink_and_the_route_is_a_band(self) -> None:
        self.assertIn(".wire.is-observed { stroke: var(--c-muted);", STYLE)
        self.assertIn(".seg-observed { background: var(--c-muted); }", STYLE)
        self.assertIn(".head:is(.is-observed, .is-inferred, .is-unknown) { fill: var(--c-muted); }", STYLE)
        self.assertNotIn("is-route", STYLE, msg="the route never recolors a wire")
        block = journey_block(self.pages[("before", "en")], "log-workout")
        drawing = block.split('class="map-svg"', 1)[1].split("</svg>", 1)[0]
        self.assertNotIn("is-route", drawing)
        self.assertGreater(drawing.count('class="route-band"'), 0)
        wires = re.findall(r'<path class="wire [^"]+" d="([^"]+)"', drawing)
        for path in re.findall(r'<path class="route-band" d="([^"]+)"/>', drawing):
            if path in wires:
                # A stub repeats its piece of band over its own halo, right under the stub.
                self.assertRegex(drawing, rf'<path class="route-band" d="{re.escape(path)}"/><path class="wire [^"]+" d="{re.escape(path)}"')
            else:
                # One band under the whole wire, so the band has no seam at a corner:
                # it starts with the wire's first stub and ends where its last stub ends.
                self.assertTrue(any(path.startswith(stub) for stub in wires if " Q" in stub), msg=path)
                self.assertTrue(any(stub.endswith(path.rsplit(" ", 1)[1]) and " Q" in stub for stub in wires), msg=path)
        # Halos and bands have butt caps: no notch at a wire's own corner, no band past a card edge.
        self.assertIn("stroke-linecap: butt; }", STYLE.split(".wire-halo {", 1)[1].split("\n", 1)[0])
        self.assertIn("stroke-linecap: butt;", STYLE.split(".route-band {", 1)[1].split("}", 1)[0])
        self.assertNotIn("round", re.search(r"@supports[^{]*\{([^}]*)\}", STYLE).group(1))

    def test_vertical_runs_are_painted_before_any_stub_so_crossings_read_as_passing_under(self) -> None:
        block = journey_block(self.pages[("before", "en")], "log-workout")
        drawing = block.split('class="map-svg"', 1)[1].split("</svg>", 1)[0]
        paths = re.findall(r'<path class="(wire[^"]*)" d="([^"]+)"', drawing)
        kinds = ["run" if re.fullmatch(r"M[\d.]+ [\d.]+ V[\d.]+", d) else "stub" for _, d in paths if _ != "wire-halo"]
        self.assertIn("run", kinds)
        self.assertEqual(kinds, sorted(kinds, key=lambda kind: kind != "run"), msg="a run painted after a stub")
        first_halo = drawing.index('class="wire-halo"')
        self.assertTrue(all(drawing.index(d) < first_halo for _, d in paths if re.fullmatch(r"M[\d.]+ [\d.]+ V[\d.]+", d)))

    def test_wires_run_right_when_they_lead_down_and_left_when_they_lead_up(self) -> None:
        flow = json.loads(BEFORE.read_text(encoding="utf-8"))
        analysis = RENDER.analyze(flow, [], None, None)
        strings = RENDER.Strings("en")
        overlay = {item["id"]: item for item in analysis["transitions"]}
        for journey_result in analysis["journeys"]:
            journey = next(item for item in flow["journeys"] if item["id"] == journey_result["id"])
            layout = RENDER.build_cards(flow, journey, journey_result, overlay, strings)
            routed = RENDER.route_wires(layout["cards"])
            position = {card["id"]: index for index, card in enumerate(layout["cards"])}
            source = {row["id"]: card["id"] for card in layout["cards"] for row in card["rows"]}
            for wire in routed["wires"]:
                down = position[wire["row"]["to"]] > position[source[wire["row"]["id"]]]
                self.assertEqual(wire["side"], "right" if down else "left")

    # --- Card order and verdicts -------------------------------------------

    def test_default_route_and_goal_come_first_then_a_divider_then_ways_out_last(self) -> None:
        analysis = analysis_of(BEFORE)
        flow = json.loads(BEFORE.read_text(encoding="utf-8"))
        labels = {state["id"]: state["label"] for state in flow["states"]}
        targets = {item["id"]: item["to"] for item in flow["transitions"]}
        for journey_result in analysis["journeys"]:
            journey = next(item for item in flow["journeys"] if item["id"] == journey_result["id"])
            route = journey_result["scenarios"][0]["as_built"]["route"]
            on_route = list(dict.fromkeys([journey["entry"]] + [targets[item] for item in route]))
            block = journey_block(self.pages[("before", "en")], journey["id"])
            listed = block.split('<div class="map-list">', 1)[1]
            head, tail = listed.split('<p class="map-list-divider">', 1)
            self.assertEqual(list_cards(head), [labels[state] for state in on_route])
            self.assertIn(labels[journey["success"][0]], list_cards(head)[-1:])
            self.assertEqual(list_cards(tail)[-len(journey["exits"]) :], [labels[state] for state in journey["exits"]])
            # The drawing uses the same order.
            drawn = texts(block.split('class="map-svg"', 1)[1], "card-label")
            self.assertEqual(drawn[: len(on_route)], [labels[state] for state in on_route])

    def test_journey_without_a_route_has_no_divider_and_says_why_nothing_is_numbered(self) -> None:
        flow = sign_in_map()
        flow["transitions"] = [item for item in flow["transitions"] if item["id"] != "payment.pay"]
        html = self.render_map(flow)
        block = journey_block(html, "buy")
        self.assertNotIn('class="map-list-divider"', block)
        self.assertNotIn('class="divider-label"', block)
        self.assertIn(STRINGS["en"]["map_caption_no_route"], unescape(block))
        self.assertNotIn('class="route-band"', block, msg="no route key without a route")

    def test_failure_cards_state_their_worst_recovery_on_the_tables_layer(self) -> None:
        for language in LANGUAGES:
            strings = STRINGS[language]
            html = self.pages[("before", language)]
            block = journey_block(html, "log-workout")
            drawing = block.split('class="map-svg"', 1)[1]
            exit_only = strings["role_failure"] + strings["separator"] + strings["recovery_exit-only"].upper()
            recovers = strings["role_failure"] + strings["separator"] + strings["recovery_recoverable"].upper()
            self.assertRegex(drawing, rf'<g class="card-stuck">(?:(?!</g>).)*{re.escape(exit_only)}')
            self.assertRegex(drawing, rf'<g class="card-failure">(?:(?!</g>).)*{re.escape(recovers)}')
            # The Scenarios table says the same for the same states.
            self.assertIn(f'Save failed <span class="tag tag-problem">{strings["recovery_exit-only"]}</span>', html)
            self.assertIn(f'Reps missing <span class="tag">{strings["recovery_recoverable"]}</span>', html)
        # A failure no scenario of the journey enters gets no verdict, never "recovers".
        discard = journey_block(self.pages[("before", "en")], "discard-workout").split('class="map-svg"', 1)[1]
        self.assertNotIn("FAILURE · RECOVERS", discard)
        self.assertRegex(discard, r'<g class="card-failure">(?:(?!</g>).)*><tspan class="is-problem">FAILURE</tspan></text>')

    def test_trapped_failure_and_dead_end_are_dashed(self) -> None:
        flow = sign_in_map()
        flow["transitions"] = [item for item in flow["transitions"] if item["id"] != "declined.fix"]
        # A help screen with no way back: a dead end on the layer the route is drawn from.
        flow["states"].append({"id": "help", "kind": "overlay", "label": "Payment help"})
        flow["transitions"].append(
            {
                "id": "payment.help",
                "from": "payment",
                "to": "help",
                "action": "Open payment help",
                "actor": "user",
                "intent": "approved",
                "evidence": {"state": "unknown"},
            }
        )
        block = journey_block(self.render_map(flow), "buy")
        drawing = block.split('class="map-svg"', 1)[1]
        self.assertRegex(drawing, r'<g class="card-stuck">(?:(?!</g>).)*FAILURE · TRAPPED')
        self.assertRegex(drawing, r'<g class="card-stuck">(?:(?!</g>).)*NO WAY ON(?:(?!</g>).)*Payment help')
        listed = block.split('<div class="map-list">', 1)[1]
        self.assertIn('<li class="map-card is-stuck"><div class="map-card-head"><h4>Card declined</h4>', listed)
        self.assertIn('<li class="map-card is-stuck"><div class="map-card-head"><h4>Payment help</h4>', listed)
        # Only the problem role takes the problem color; START and GOAL keep the text color.
        self.assertIn('<span class="map-card-role is-problem">NO WAY ON</span>', listed)
        self.assertIn('<span class="map-card-role">START</span>', listed)
        self.assertIn(".map-card-role.is-problem { color: var(--c-problem); }", STYLE)
        self.assertIn(".card-role .is-problem { fill: var(--c-problem); }", STYLE)
        self.assertNotRegex(STYLE, r"\.card-(?:failure|stuck) \.card-role")

    def test_dead_ends_come_from_the_layer_the_route_is_drawn_from(self) -> None:
        # Only one transition has product evidence, so the product layer cannot leave the cart.
        # The numbered route is drawn from the design, so the cart is not a dead end there.
        flow = sign_in_map()
        flow["transitions"][2]["evidence"] = {"state": "inferred", "source": "code", "ref": "src/checkout.js"}
        analysis = RENDER.analyze(flow, [], None, None)
        scenario = analysis["journeys"][0]["scenarios"][0]
        self.assertIn("cart", scenario["as_built"]["dead_ends"], msg="the product layer alone would mark the start")
        self.assertEqual(RENDER.default_route(analysis["journeys"][0])[0], "intended")
        for language in LANGUAGES:
            strings = STRINGS[language]
            block = journey_block(self.render_map(flow, language), "buy")
            drawing = block.split('class="map-svg"', 1)[1]
            start = re.search(r'<g(?: class="[^"]*")?>(?:(?!</g>).)*?>Cart</text>(?:(?!</g>).)*</g>', drawing).group(0)
            self.assertNotIn("card-stuck", start)
            self.assertNotIn(strings["role_stuck"], start)
            self.assertIn(strings["role_start"], start)
            self.assertIn('class="row-step"', start, msg="the route leaves the start card")

    def test_a_state_on_the_route_is_never_marked_as_a_dead_end(self) -> None:
        # Form is on the route, but a side trip through help locks the account and
        # leaves it with no way on. The card keeps its route; Needs attention names it.
        def transition(tid, source, target, action, **extra):
            item = {"id": tid, "from": source, "to": target, "action": action, "actor": "user",
                    "intent": "approved", "evidence": {"state": "unknown"}}
            item.update(extra)
            return item

        flow = {
            "schema_version": "1.0", "map": "deadroute", "title": "Dead end on route", "product": "Test shop",
            "facts": [{"id": "locked", "description": "The account is locked."}],
            "states": [
                {"id": "start", "kind": "screen", "label": "Start"},
                {"id": "form", "kind": "screen", "label": "Form"},
                {"id": "help", "kind": "overlay", "label": "Help"},
                {"id": "done", "kind": "screen", "label": "Done"},
            ],
            "transitions": [
                transition("start.form", "start", "form", "Open the form"),
                transition("form.submit", "form", "done", "Submit", requires=["!locked"]),
                transition("form.help", "form", "help", "Open help"),
                transition("help.back", "help", "form", "Go back", effects=["locked"]),
            ],
            "journeys": [{"id": "send", "user": "A user", "goal": "Send the form", "success_condition": "Done shows.",
                          "entry": "start", "success": ["done"], "critical": True, "scenarios": []}],
            "unknowns": [],
        }
        analysis = RENDER.analyze(flow, [], None, None)
        scenario = analysis["journeys"][0]["scenarios"][0]
        layer = scenario.get("intended") or scenario["as_built"]
        self.assertIn("form", layer["dead_ends"], msg="the analysis still reports the side trip")
        for language in LANGUAGES:
            strings = STRINGS[language]
            drawing = journey_block(self.render_map(flow, language), "send").split('class="map-svg"', 1)[1]
            form = re.search(r'<g(?: class="[^"]*")?>(?:(?!</g>).)*?>Form</text>(?:(?!</g>).)*</g>', drawing).group(0)
            self.assertNotIn("card-stuck", form, msg=language)
            self.assertNotIn(strings["role_stuck"], form, msg=language)
            self.assertIn('class="row-step"', form, msg="the route leaves the form card")
            help_card = re.search(r'<g(?: class="[^"]*")?>(?:(?!</g>).)*?>Help</text>(?:(?!</g>).)*</g>', drawing).group(0)
            self.assertIn("card-stuck", help_card, msg=language)

    def test_a_wide_status_takes_its_own_line_and_the_meta_stays_whole(self) -> None:
        original = RENDER.transition_status
        long_status = "BLOCKED · ASSISTIVE TECHNOLOGY, KEYBOARD, TOUCH"

        def blocked(item, strings):
            # Every row reports the long English status a three-input block prints.
            return dict(original(item, strings), short=long_status, tone="problem", partial=False)

        flow = sign_in_map()
        RENDER.transition_status = blocked
        try:
            html = RENDER.render_page(flow, RENDER.analyze(flow, [], None, None), "en", "checkout.flow.json")
        finally:
            RENDER.transition_status = original
        drawing = journey_block(html, "buy").split('class="map-svg"', 1)[1].split("</svg>", 1)[0]
        statuses = [line for line in texts(drawing, "row-status") if "BLOCKED" in line or "TOUCH" in line]
        # The status breaks between inputs, keeps "BLOCKED ·" with the first one, and is never cut.
        self.assertGreater(len(statuses), 1, statuses)
        self.assertTrue(statuses[0].startswith("BLOCKED · ASSISTIVE TECHNOLOGY"), statuses)
        full = RENDER.CARD_W - RENDER.TEXT_X - RENDER.PAD_X
        for line in statuses:
            self.assertNotIn("…", line)
            self.assertLessEqual(RENDER.tracked_width(line, 10.5, 0.04) + 6, full, line)
        # Each destination stays whole on one line instead of breaking into fragments.
        labels = {state["label"] for state in flow["states"]}
        meta = texts(drawing, "row-meta")
        destinations = [line for line in meta if line.startswith("→")]
        self.assertTrue(destinations)
        for line in destinations:
            self.assertIn(line.split(RENDER.Strings("en").separator)[0][2:], labels, meta)

    def test_key_is_pinned_only_where_the_window_shows_all_of_it(self) -> None:
        query = media_block(STYLE, "@media (min-height: 48rem)")
        self.assertIn(".map:not(.map-wide) .legend { position: sticky; top: var(--space-4); }", query)
        beside = STYLE.split("@container (min-width: calc(14rem + 16px + 568px))", 1)[1].split("@media (min-height: 48rem)", 1)[0]
        self.assertNotIn("position: sticky", beside, msg="the key is not pinned outside the height query")

    def test_evidence_notes_follow_their_labels_and_phone_tags_wrap(self) -> None:
        self.assertRegex(STYLE, r"\.evidence-key li \{[^}]*align-content: start;")
        phones = media_block(STYLE, "@media screen and (max-width: 600px)")
        self.assertIn(".map-row-status .tag, .route .tag { white-space: normal; }", phones)

    def test_a_long_status_adds_its_lines_to_the_row_height(self) -> None:
        original = RENDER.transition_status
        flow = sign_in_map()
        heights = {}
        for name, short in (("short", "SEEN"), ("long", "BLOCKED · ASSISTIVE TECHNOLOGY, KEYBOARD, TOUCH, POINTER")):
            RENDER.transition_status = lambda item, strings, short=short: dict(original(item, strings), short=short, partial=False)
            try:
                html = RENDER.render_page(flow, RENDER.analyze(flow, [], None, None), "en", "checkout.flow.json")
            finally:
                RENDER.transition_status = original
            drawing = journey_block(html, "buy").split('class="map-svg"', 1)[1]
            heights[name] = float(re.search(r'height="([\d.]+)"', drawing).group(1))
            statuses = texts(drawing.split("</svg>", 1)[0], "row-status")
            if name == "long":
                lines = [line for line in statuses if line]
                self.assertGreater(len(lines), len(flow["transitions"]), msg="the long status takes more than one line per row")
        # Each extra status line grows its row, so nothing overlaps the meta below it.
        self.assertGreater(heights["long"], heights["short"])

    # --- Row text is wrapped, never cut ------------------------------------

    def test_meta_and_condition_lines_wrap_instead_of_truncating(self) -> None:
        for (name, language), html in self.pages.items():
            strings = STRINGS[language]
            for journey in ("log-workout", "discard-workout"):
                drawing = journey_block(html, journey).split('class="map-svg"', 1)[1].split("</svg>", 1)[0]
                meta = texts(drawing, "row-meta")
                self.assertTrue(meta)
                self.assertFalse([line for line in meta if "…" in line], msg=(name, language, journey))
                joined = " ".join(meta)
                for key in ("row_disclosed", "row_unplanned"):
                    if name == "before":
                        self.assertIn(strings[key], joined, msg=(language, key))
        # A part of the meta line moves whole to the next line.
        lines = RENDER.wrap_parts(["→ Discard confirmation", "unplanned", "in a menu"], 11.5, 200)
        self.assertEqual(lines, [["→ Discard confirmation", "unplanned"], ["in a menu"]])
        long = RENDER.wrap_parts(["→ " + "Very long destination name " * 4, "in a menu"], 11.5, 150)
        self.assertEqual(" ".join(" ".join(line) for line in long).split(), ("→ " + "Very long destination name " * 4 + " in a menu").split())
        # A long Japanese destination breaks after a particle, not inside a katakana word.
        phrased = RENDER.wrap_parts(["→ お支払い方法の選択とクレジットカード情報の入力"], 11.5, 216, "・")
        self.assertEqual(phrased, [["→ お支払い方法の選択と"], ["クレジットカード情報の入力"]])
        # English lines are the greedy ones, unchanged by the phrase-aware wrap.
        self.assertEqual(
            RENDER.wrap_text("Activate “Finish workout” while the connection is down", 13, 306, 3, pretty=True),
            ["Activate “Finish workout” while the", "connection is down"],
        )

    # --- Print ---------------------------------------------------------------

    def test_print_unwinds_grids_prints_full_tables_and_swaps_in_the_bands(self) -> None:
        print_rules = media_block(STYLE, "@media print")
        self.assertIn(".doc, .intro, .section, .sub, .map, .map-visual { display: block; }", print_rules)
        self.assertIn(".scroll { overflow: visible; }", print_rules)
        self.assertIn(".wide-table table, .scenario-table table { min-width: 0; }", print_rules)
        self.assertIn(".map-drawing { display: none; }", print_rules)
        self.assertIn(".map-bands { display: block; }", print_rules)
        # A heading stays with what follows, and the key with the first band; a caption may end a page.
        self.assertIn("h2, h3, .section-head, .legend { break-after: avoid; }", print_rules)
        self.assertRegex(print_rules, r"tr, \.signal, \.route li, \.sub > p, \.legend, \.map-band \{ break-inside: avoid; \}")
        self.assertNotRegex(print_rules, r"\.section[^{]*\{ break-inside: avoid")
        # A band wider than the page scales to the page instead of being cut off.
        self.assertRegex(STYLE, r"\.map-band \{ display: block; max-width: 100%; height: auto;")
        # The key beside the drawing is a screen layout; print keeps the key above.
        self.assertIn("@container", media_block(STYLE, "@media screen {"))
        self.assertNotIn("@container", print_rules)
        # Paper stays light whatever the screen scheme.
        self.assertIn('color-scheme: light;', print_rules)
        self.assertIn(".map-bands { display: none; }", STYLE.replace(print_rules, ""))

    # --- Korean and Japanese -----------------------------------------------

    def test_map_text_in_another_script_carries_its_own_lang(self) -> None:
        flow = sign_in_map()
        flow["states"][1]["label"] = "お支払い方法の入力"
        flow["transitions"][0]["action"] = "「お支払いへ進む」を押す"
        flow["journeys"][0]["goal"] = "장바구니 상품을 구매한다"
        korean_page = self.render_map(flow, "ko")
        self.assertIn('<h4><span lang="ja">お支払い方法の入力</span></h4>', korean_page)
        self.assertRegex(korean_page, r'<text class="card-label"[^>]* lang="ja">お支払い方法の入力</text>')
        self.assertRegex(korean_page, r'<tspan lang="ja">→ お支払い方法の入力</tspan>')
        self.assertNotIn('<span lang="ko">', korean_page, msg="text in the page language is not tagged")
        japanese_page = self.render_map(flow, "ja")
        self.assertIn('<span lang="ko">장바구니 상품을 구매한다</span>', japanese_page)
        english_page = self.render_map(flow, "en")
        self.assertEqual(english_page.count('lang="en"'), 1, msg="Latin text is never guessed to be English")
        self.assertNotIn('<span lang="ja">Cart', english_page)

    def test_each_part_breaks_by_its_own_language_rules(self) -> None:
        self.assertIn('[lang|="ko"] { word-break: keep-all; }', STYLE)
        # Japanese parts break at phrases where supported, with normal breaking as the fallback.
        self.assertIn('[lang|="ja"] { word-break: normal; word-break: auto-phrase; line-break: strict; text-autospace: normal; }', STYLE)
        self.assertIn(":is(p, li, dd):lang(ja) { word-break: auto-phrase; }", STYLE)
        self.assertIn("h1, h2, h3, h4 { line-height: 1.25; text-wrap: balance; }", STYLE)
        self.assertRegex(STYLE, r":is\(h1, h2, h3, h4,[^)]*\):lang\(ja\) \{ word-break: auto-phrase; \}")
        self.assertIn("p, li, dd { text-wrap: pretty; }", STYLE)

    def test_each_part_draws_with_the_font_stack_of_its_own_language(self) -> None:
        # Custom properties inherit, so each language sets its own stack and a tagged part
        # re-resolves font-family from it, in HTML and in the drawing's text and tspan.
        korean = re.search(r":lang\(ko\) \{\s*--font-sans: ([^;]+);", STYLE)
        japanese = re.search(r":lang\(ja\) \{\s*--font-sans: ([^;]+);", STYLE)
        self.assertIsNotNone(korean)
        self.assertIsNotNone(japanese)
        self.assertIn("Noto Sans CJK KR", korean.group(1))
        self.assertIn("Noto Sans CJK JP", japanese.group(1))
        self.assertNotIn("KR", japanese.group(1))
        self.assertIn(':is([lang|="ko"], [lang|="ja"]) { font-family: var(--font-sans); }', STYLE)

    def test_japanese_strings_use_full_width_marks_and_no_typed_spaces(self) -> None:
        for key, text in STRINGS["ja"].items():
            self.assertNotRegex(text, r"[?!]|: |\(", msg=key)
            # No typed space between Japanese and a value; text-autospace spaces Latin values.
            self.assertNotRegex(text, r"[぀-ヿ一-鿿] \{|\} [぀-ヿ一-鿿]", msg=key)
            # Chrome words join with a native ・, never a spaced middle dot.
            self.assertNotIn(" · ", text, msg=key)
        self.assertEqual(STRINGS["ja"]["row_if"], "条件：{conditions}")
        self.assertEqual(STRINGS["ja"]["label_separator"], "：")
        self.assertEqual(STRINGS["ja"]["list_separator"], "、")
        self.assertEqual(STRINGS["ja"]["separator"], "・")
        self.assertEqual(STRINGS["ja"]["or_separator"], "／")
        self.assertEqual(STRINGS["ja"]["effort"], "操作{actions}回・入力{inputs}件・画面{screens}枚")
        for language in ("en", "ko"):
            self.assertEqual(STRINGS[language]["separator"], " · ")
        page = self.pages[("before", "ja")]
        self.assertIn("ブロック・キーボード", page)
        self.assertIn("失敗・離脱のみ", page)
        self.assertIn("<title>Log a workout・ユーザーフローマップ</title>", page)
        drawing = journey_block(page, "log-workout").split('class="map-svg"', 1)[1].split("</svg>", 1)[0]
        self.assertNotIn(" · ", unescape(re.sub(r"<[^>]+>", "", drawing)))
        # Korean and English keep the spaced middle dot.
        self.assertIn("막힘 · 키보드", self.pages[("before", "ko")])
        self.assertIn("BLOCKED · KEYBOARD", self.pages[("before", "en")])

    def test_legend_words_read_as_natural_korean_and_japanese(self) -> None:
        self.assertEqual(STRINGS["ko"]["legend_measured"], "실행해서 도달을 확인함")
        self.assertEqual(STRINGS["ja"]["legend_measured"], "実行して到達を確認")
        for language in ("ko", "ja"):
            for key in ("legend_drift", "legend_partial"):
                self.assertIn("×", STRINGS[language][key])
        self.assertTrue(STRINGS["ja"]["legend_drift"].startswith("終点の×："))
        self.assertTrue(STRINGS["ja"]["legend_partial"].startswith("始点の×："))

    def test_drawn_japanese_lines_obey_line_start_rules_and_avoid_orphans(self) -> None:
        for text in (
            "メールアドレスとパスワードを入力してログインする",
            "運動の種類を選んでから「保存する」ボタンを押してください。",
            "ショッピングカートのページへ移動しょう",
            "承認されないカードで「注文を確定する」を押す",
            "条件：has-sets、offlineでない、reps-missingでない",
        ):
            for width in (120, 160, 200, 260):
                lines = RENDER.wrap_text(text, 13, width, 9, pretty=True)
                self.assertEqual("".join(lines), text)
                for line in lines[1:]:
                    self.assertNotIn(line[0], RENDER.NO_LINE_START, msg=(text, width, lines))
                for line in lines[:-1]:
                    self.assertNotIn(line[-1], RENDER.NO_LINE_END, msg=(text, width, lines))
                if len(lines) > 1:
                    self.assertGreater(len(lines[-1]), 1, msg=(text, width, lines))
        self.assertEqual(
            RENDER.wrap_text("メールアドレスとパスワードを入力してログインする", 13, 306, 3, pretty=True),
            ["メールアドレスとパスワードを", "入力してログインする"],
        )
        # Every break position is weighed: a quoted label stays whole with its particle,
        # and a Latin word inside Japanese never splits.
        self.assertEqual(
            RENDER.wrap_text("承認されないカードで「注文を確定する」を押す", 13, 260, 3, pretty=True),
            ["承認されないカードで", "「注文を確定する」を押す"],
        )
        self.assertEqual(
            RENDER.wrap_text("別のカードを選んで、もう一度「注文を確定する」を押してください", 13, 306, 3, pretty=True),
            ["別のカードを選んで、", "もう一度「注文を確定する」を押してください"],
        )
        for width in (100, 120, 160, 200):
            lines = RENDER.wrap_text("条件：has-sets、offlineでない", 13, width, 9, pretty=True)
            self.assertEqual("".join(lines), "条件：has-sets、offlineでない")
            for word in ("has-sets", "offline"):
                self.assertTrue(any(word in line for line in lines), msg=(width, lines))

    def test_rendering_does_not_change_the_comparison_or_reach_the_network(self) -> None:
        for html in self.pages.values():
            self.assertNotRegex(html, r'(?:src|href)=["\']https?://')
            self.assertNotRegex(html, r"@import|url\(https?:")
        completed = subprocess.run(
            [PYTHON, str(SCRIPTS / "compare_flows.py"), str(BEFORE), str(AFTER)],
            cwd=ROOT,
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        )
        self.assertEqual(json.loads(completed.stdout)["verdict"], "no-regression")
        self.assertEqual(self.pages[("before", "en")], render(BEFORE, "en"), msg="rendering is deterministic")

    def test_strings_stay_complete_after_the_new_keys(self) -> None:
        keys = set(STRINGS["en"])
        for language in ("ko", "ja"):
            self.assertEqual(set(STRINGS[language]), keys)
        for key in (
            "map_caption_no_route",
            "map_caption_wires",
            "map_off_route",
            "legend_partial",
            "legend_step",
            "legend_failure",
            "legend_stuck",
            "legend_goal",
            "row_to",
            "step_label",
            "list_separator",
            "label_separator",
            "separator",
            "or_separator",
            "map_drawing_label",
        ):
            self.assertIn(key, keys)
        # The drawing is not an image with a name; its scroll region says the list has the same content.
        self.assertNotIn("map_label", keys)


if __name__ == "__main__":
    unittest.main()
