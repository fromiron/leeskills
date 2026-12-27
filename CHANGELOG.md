# Changelog

All notable changes are documented here.

## [Unreleased]

## [0.12.1] - 2026-12-28

### English, Korean, and Japanese

- Updated the three READMEs, workflow diagrams, and example screenshots to
  match the current prompts, controls, and results. The examples now identify
  which colors each theme uses and where each spacing value applies.
- `map-flows` now distinguishes an action that was blocked from one that led
  to a different state, even when both happened on the same transition.
  HTML and Mermaid show which input method produced each result. The map
  also explains how recorded runs and other sources support each finding.
- `review-visuals` now asks for a written answer only when a question
  accepts one. The CSS and JSON copy buttons name the format and announce
  which export was copied. If copying fails, the code stays selected for
  manual copying.
- Clarified the skill instructions, templates, command help, validation
  messages, and evaluation prompts. The descriptions of `plan-structure`
  and `verify-action-recovery` use more precise wording. All 13 skill names
  and the installation commands are unchanged.

## [0.12.0] - 2026-12-25

Short display text is trimmed with `text-box` by default, and a button is
expected to keep its size in every state. Several validators now block
reports and flow maps that draw conclusions beyond the evidence, even if they
passed previously. Read “Corrected verdicts” before running the checks again.

### `text-box` trimming by default

- `review-visuals` now trims short display text by default with
  `text-box: trim-both cap alphabetic`: headings, control and badge labels,
  text beside icons, and decorative text such as metric values, step numbers,
  and avatar initials. Before, it recommended trimming only where uneven
  spacing was already visible. Long-form body copy, truncated text, and
  editable fields stay untrimmed, and a global reset is still rejected.
- Typography reviews check whether each of those roles is trimmed and record
  it as `trimmed`, `exception`, `missing`, or `unknown`. A missing trim is a
  low-priority suggestion. Clipped glyphs, a reduced target size, or lost text
  spacing are defects.
- The visual budget accepts an optional `text_box_roles` array, and
  `check_budget.py` checks it. A budget without the array keeps its status, and
  the result reports `text_box.declared` as `false`.
- `design-workflow`, `review-components`, and `verify-changes` follow the same
  default. In an existing product, the trim is proposed together with the
  spacing it changes.
- Added `evals/fixtures/untrimmed-display-text.html`, an output eval, and
  trigger queries in three languages. No client run is recorded for them.

### Buttons keep their size

- `review-components` now expects a button to keep the same width and height in
  every state, including loading, success, and selected. It names the common
  causes, such as a spinner added after the label or a label that changes from
  `Copy` to `Copied`, and a fix for each that keeps the accessible name.
- The `control-anchor-stability` test in `verify-changes` also covers buttons
  that change size between states.
- Added `evals/fixtures/loading-buttons.html`, an output eval, and trigger
  queries in three languages. No client run is recorded for them.

### Corrected verdicts

A review of all 13 skills found that some conclusions went beyond the
available evidence. Reports and maps that passed before can now be blocked:

- `verify-changes`: a targeted report no longer passes when every in-scope
  check is not applicable, unknown, or inferred. At least one check must reach a
  pass or a fail on observed or measured evidence.
- `map-flows`: runs are sorted by the actual time each timestamp represents,
  so a mix of UTC offsets no longer hides a regression. If the timestamps
  cannot establish which run came later, the unsuccessful result takes
  precedence for each step and for the outcome. The validator rejects
  impossible dates, times, and offsets.
- `map-flows`: evidence from a design or a document no longer puts a transition
  in the as-built layer, and a run measures route steps only in its own journey
  and scenario. An unverified critical route is reported for every scenario, and
  `unplanned-path` lists only paths the product is known to have.
- `review-components`: if an accessibility check passes on inferred evidence,
  the validator blocks readiness until you specify the new optional
  `check_type` field. The same rule applies to states whose names have no
  letters or contain non-ASCII letters, such as `키보드 포커스`. If the name
  identifies a runtime check, an inferred pass is always an error. An empty
  or missing name is an error.
- `review-motion`: a retained pattern that names scroll hijacking must declare
  `hijacks_scroll`. Before, "without scroll hijacking" failed as a hijack. Such
  an inventory now exits `2` as invalid instead of `1`.
- The `verify-changes` release eval no longer says that an accepted risk clears
  a blocker.

### Clearer guidance

- `review-visuals` explains when two typefaces form one script stack, such as a
  Latin face and its Hangul partner, and how to record it in the budget. The raw
  family count does not change.
- `audit-design` defines its four evidence labels.
- `review-components`, `review-motion`, and `check-accessibility` keep validator
  details in a reference that is read only for structured reports.

## [0.11.0] - 2026-12-22

The catalog grows from 11 to 13 skills. You can compare the same action
across screens, trace a save after a lost reply, or tune transitions across
related controls. The token proposal and flow map pages have also changed.
Review the token validation changes below before reusing an older proposal.

### Motion design

- `review-motion` compares timing, easing and input response across related
  interactions. It records proposed adjustments separately from inventory
  decisions and preserves purposeful brand motion with safe alternatives.
- Added the conditional `motion-playback` check for changed interactions in
  `verify-changes`. When `motion-playback` is active, mark both
  `motion-playback` and `reduced-motion` as required checks. Both need
  observed or measured behavior to pass. The release baseline stays
  unchanged.
- Added multilingual selection cases and an offline fixture for comparing
  menus, interrupting transitions and testing motion preferences.

### Shared actions and recovery

- Added two independently installable skills. `compare-action-outcomes`
  compares the same action across callers, accounts for capability options
  and can group an existing call inventory offline. `verify-action-recovery`
  checks one logical operation through conflicting changes, lost replies,
  cancellation and delayed results.
- For earlier development installs, see the
  [provisional name mapping](docs/skill-name-migration.md#action-skills)
  before upgrading. The installer does not migrate old copies.
- `design-workflow` now selects steps by the question at hand, follows new
  in-scope findings and carries applicable evidence forward. Its limited
  standalone guidance covers both new skills. All 12 focused skills remain
  directly usable.
- Added synthetic comparisons and event traces, multilingual trigger and
  output cases, catalog boundaries and isolated installation checks. These
  fixtures do not measure automatic activation or client performance.

### Generated pages and design guidance

This release redesigns the generated token proposal and flow map pages and
adds guidance for design reviews. The token proposal now includes brand
colors, contrast pairs checked in light and dark themes, typeface posters on
several surfaces, and code you can copy as CSS or JSON (Design Tokens Format
Module 2025.10). An independent review of the token page and a second round
of verification uncovered defects. Each was reproduced, fixed, and covered by
a regression test. The effect on real clients has not been measured. No
client run is recorded under `evals/runs/`.

### Breaking changes

- `review-visuals`: for a new system, propose and check a dark theme
  alongside the light theme unless the user or the brief rules it out. Treat
  proposed values as design hypotheses. Adopting dark mode remains an open
  decision. In `normalize` mode, dark values without project evidence remain
  `unknown`. The composition map in `design-workflow` and the token proposal
  test in `verify-changes` follow the same rule. In routing evaluations,
  `fill-undecided-context` now means filling in a context the user or brief
  excluded, or presenting a proposed context as decided.
- `review-visuals`: `validate_token_proposal.py` rejects more input:
  - a type token whose weight is not one its typeface delivers, when the
    specimen lists `weights` (a list, or a range such as `400..700` for a
    variable font); unknown and relative weights are not checked;
  - two token names that export to the same CSS property, such as `teal.700`
    and `teal-700`, or a token named like a type token's field property,
    such as `type-body-font-size`;
  - a mapping context that is not a plain name such as `dark` or `md`;
  - a breakpoint named like a theme or language context (`default`, `light`,
    `dark`, `en`, `ko`, `ja`), named like another breakpoint, starting at the
    same width as another, or with a width that is not a safe CSS value;
  - a semantic token mapped under both `default` and `light`, which both set
    the base value in the exported CSS;
  - a mapping target that is not a primitive name, and a token name with a
    trailing newline.
- `review-visuals`: the validator checks contrast in every context where
  either token has a mapping. If either token has a dark mapping, it also
  checks language and breakpoint mappings in dark mode. It checks each
  language at each mapped breakpoint when that combination produces a new
  pair. Values follow the exported CSS. A breakpoint uses the widest mapping
  at or below it. A language mapping overrides a breakpoint mapping, and a
  dark theme mapping overrides both. The validator now checks text tokens
  mapped only under `default` or `light` against the dark background too.
  A proposal that passed before can now fail or report the pair as `unknown`.
  In dark mode, a token without a dark value remains `unknown` even though
  the exported CSS retains its light value.

### Token proposal page (`review-visuals`)

- The page opens on a cover in the proposal's first brand color, with line
  art drawn from the proposal's radius and spacing tokens. Its text uses the
  proposal's `primary-foreground` when that reaches 4.5:1 on the cover, and
  white or ink otherwise. The status moved from a badge into the cover facts;
  `data-proposal-status="proposed"` stays.
- A brand section comes first: each brand color as a large field written in
  oklch first, then hex and `rgb()`, with lightness, chroma, and hue meters.
  No CMYK or Pantone values are given; they depend on print profiles and
  would be invented.
- The sidebar is a plain numbered list, and each section carries its number.
  A color ramp runs from lightest to darkest and wraps to fit its row instead
  of scrolling sideways; a categorical group, such as chart colors, keeps the
  order it was written in.
- When the proposal uses common surface-and-text roles (`background`,
  `foreground`, `card`, `primary`, and so on), a small interface painted only
  with those roles is pinned beside the role list, light and dark side by
  side so the stage fits one screen, with a classic scrollbar too. As each
  role scrolls past, the places it is used are outlined in every theme. A
  single-theme proposal paints its default mapping; without those roles, the
  ramps take its place. A result for a language or breakpoint in dark mode
  appears in the corresponding column with a label such as `ko+dark`.
- Typeface posters form a series on each declared surface, with a glyph line
  for every script the family covers, weight samples, delivery, and a plain
  license line. A ladder under each poster sets the proposal's own type sizes
  in px, names the roles that use each size, and steps through a real color
  ramp. Posters clip with `overflow: clip`, so the ladder's scroll animation
  follows the page and every sample reaches its real size.
- Spacing and radius are drawn at one stated magnification with their
  numbers, `full` radius as a pill. A radius the figure cannot draw at a
  known size, such as an em value, stays in the table only, and a zero radius
  no longer stops the renderer. Breakpoint frames keep their true proportions
  and label page padding and container width.
- Text on the cover, brand fields, ladder rows, and poster tags reaches
  4.5:1. No text is faded with opacity or set on a tint of its own color, and
  when neither white nor the near-black ink reads on a mid-tone color, the
  page falls back to pure white or black, one of which always reaches about
  4.58:1.
- A new export section gives the proposal as code to paste, each block with a
  copy button that falls back to selecting the code:
  - CSS custom properties, every selector at the specificity of one class:
    light values on `:root`, then breakpoints in media queries from narrowest
    to widest (px, rem, or em, one starting at 0 included), each named in a
    comment with its hypothesis label, then `en`, `ko`, and `ja` on
    `:where(:root):lang(…)` and any other context, such as a breakpoint of
    unknown width, on `:where(:root)[data-context="…"]`, and dark values on
    `.dark` last, so a theme value always wins wherever the `.dark` class
    sits. Unknown values stay comments.
  - JSON in the Design Tokens Format Module 2025.10: colors as `colorSpace`
    and `components` objects in the space they were written in, dimensions as
    `value` and `unit`, typography with all five parts, breakpoints as
    dimensions (an em width as rem, which a media query treats the same),
    and semantic tokens in one group per context as aliases of the
    primitives, including aliases across foundations. Every primitive and
    breakpoint carries its evidence basis in `$extensions`. Unknown values
    are left out, and a value the format cannot express, such as `min()` or a
    type token with a zero font size, stays as CSS in its group's
    `$extensions`, with its basis, instead of being dropped; a role that
    points at it names only the CSS properties the CSS export defines.
- Scroll-driven figures animate toward the token they show, such as a corner
  rounding to its radius, a gap or space opening to its size, a frame
  widening to its breakpoint, or a mark moving to its oklch coordinate. The
  cover, section heads, brand fields, ramps, and posters also have scroll
  entrances and parallax that carry no token, recorded as an exception to the
  page's chrome budget. Without scroll timelines, with reduced motion, and in
  print, including pseudo-elements, the page shows the final state, and
  nothing starts hidden.
- The page stays light, so a browser that darkens pages cannot invert its
  swatches. Export code blocks are named regions, and headings no longer skip
  levels. On phones, the choices table scrolls within its own region when
  it is too wide for the screen.
  Japanese interface samples, poster headlines, and paragraphs wrap at phrase
  boundaries. Localized notes and poster tags avoid monospace fonts that lack
  Hangul or kana. Printed color swatches appear at full strength. The copy
  button resets if copying fails.

### Token proposal data (`review-visuals`)

- `brand_colors` names color primitives with a display name and an optional
  role and evidence. The report gives each in hex, `rgb()`, and `oklch()`
  with the primitive's basis.
- A semantic color's `contrast` takes one pair or a list of pairs. A pair's
  `kind` is `text` (4.5:1 by default) or `non-text` (3:1) for a focus ring or
  control boundary, and each pair is checked in every context either side
  maps, as above. The JSON schema states the context name, breakpoint name,
  and default-or-light rules too; duplicate breakpoints and equal widths are
  checked by the validator only.
- `poster_surfaces` shows a typeface on several surfaces. The validator
  checks each poster’s text contrast in the corresponding theme. A specimen
  needs `poster_surface`, `poster_surfaces`, or both. The renderer checks for
  entries in `poster_surfaces` to distinguish declared surfaces from the
  default surface.
- New `examples/token-proposal-showcase.{en,ko,ja}.json`: one new-system
  proposal on a neutral base theme whose values stay observed, with an example
  blue brand, type, spacing, and breakpoints as hypotheses, every text pair
  and the focus ring checked in light and dark, and four poster surfaces. The
  README token screenshots are rendered from it.
- `references/token-proposal.md` no longer lists fonts from a dated Google
  Fonts check; it says popularity is no evidence and each family needs
  confirming. Japanese examples, token questions, and the Japanese README
  transcript use full-width punctuation, and the free-input label no longer
  adds a space after a full-width colon.
- Evals: `dark-mode-recommended` checks that a proposal for a new system
  includes a suggested dark theme, and `dark-mode-undecided` is reworded so
  the brief excludes dark mode. `examples/README.md` describes the showcase files.

### Flow map page (`map-flows`)

- `render_flow.py` marks a step that some recorded runs reached and others
  did not with a × at the start of its wire, which keeps its evidence line. A
  × at the end still means no recorded run reached the step, and the key
  names both.
- Each failure card states its worst recovery across the journey's
  scenarios, read on the layer the Scenarios table judges: `FAILURE ·
  RECOVERS`, `FAILURE · EXIT ONLY`, or `FAILURE · TRAPPED`. A failure no
  scenario enters shows `FAILURE` alone. Dead ends (`NO WAY ON`) come from
  the scenario and layer the numbered route is drawn from, and a state on
  the route is never marked, even when a side trip can leave it with no way
  on; Needs attention still names that case. Exit-only and trapped failures
  and dead ends have a dashed border, and only the problem role is red.
- Wires keep their line style where they cross: vertical runs are painted
  before the stubs that cross them, dashes continue around corners, and
  halos have butt caps, so a wire's own corner has no notch. Seen wires are
  muted like inferred and unknown ones, so dark ink always means a recorded
  run reached the step; the evidence bar uses the same ink. The default
  route is one tinted band under each route wire instead of a recolored
  wire.
- Cards follow the default route first and end on its goal; states off the
  route follow a divider, and ways out come last. Wires that lead down the
  page run on the right and wires that lead back up run on the left, and the
  caption says so instead of forward and back.
- The legend before the diagram uses the same labels as the rows and cards
  (`VERIFIED`, `SEEN`, `INFERRED`, `NO EVIDENCE`, `BLOCKED / DIVERGED`). It
  also explains the route band and the symbols for route steps, failures,
  dashed cards, and goals. When the full-size diagram and legend fit side by
  side, the legend appears beside the diagram. It stays in view while the map
  scrolls if the window is tall enough to show the entire legend. In narrower
  windows and in print, the legend appears above the diagram.
- The drawing is always at full size, so its text never shrinks. When its
  column is narrower, it scrolls sideways in a region named for its journey.
- Each map has a list version built from the same cards: states, roles,
  actions, destinations, conditions, status, and which input failed. It is
  the accessible map at every width and replaces the drawing at 600px and
  narrower, where a status naming several inputs wraps inside its card.
  The key, drawing, and print bands are hidden from assistive technology.
- On phones the Scenarios table stacks into blocks whose cells name their
  column. Scroll areas are named by their journey and heading; the
  Transitions and Recorded runs tables are groups inside their named
  sections rather than second landmarks. The page script keeps an area's tab
  stop, role, and name only while it scrolls, so a drawing that fits adds no
  empty landmark; without the script every area stays focusable.
- Print unwinds grid containers, prints every table column, and keeps
  headings and the key with what follows. The map prints as one band per
  card that reuses the drawing and scales to the page width, so no card
  splits across pages and a wide map is not cut off. Paper stays light under
  a dark screen scheme.
- An action's meta line wraps whole parts onto further lines instead of
  truncating them, and conditions wrap too. When a long status, such as a
  step blocked for several inputs, leaves too little room beside it, the
  status takes its own lines, broken between inputs, and the destination
  stays whole.
- Korean and Japanese: Hangul or kana map text on a page in another language
  carries its own `lang`, breaks by its own rules, and draws with its own
  font stack; Latin map text keeps the page's language. Japanese never
  starts a line with small kana or a closing mark, and breaks headings,
  short labels, and paragraphs at phrases where the browser supports it;
  drawn Japanese lines break after a particle or punctuation and avoid
  splitting a katakana word.
- Japanese page strings use a full-width `：` and `・` to join chrome words,
  as in `ブロック・キーボード`. The Korean dead-end role is `진행 불가`, no
  longer the word for a blocked step.
- The evidence key's notes follow their labels. The README flow map
  screenshots are re-rendered from the bundled `before` store, and their
  render command passes `--revision flow-app-before` so the page matches
  them.

### Design guidance

The visual, audit, motion, component, structure, and accessibility references
gain relationship checks for color ramps, visual identity, proximity, type
roles, Korean and Japanese text, motion timing, data display, and forced
colors. Each check states a relationship and its evidence label, not a value
to copy.

- `audit-design`: a scored audit with no brand guide or brief, and no identity
  anchor traced to the content or the work shown, lists the identity anchor
  in `unknown_items`, which caps visual entropy control at half its maximum.
  Rubric category 3 requires an identity anchor with a traced source, or
  neutrality recorded as a deliberate decision; a logo-swap test is a
  deduction prompt recorded as `inferred` and makes no claim about
  authorship. Category maxima and the bundled example's score are unchanged.
- `audit-design`: the catalog adds library defaults presented as identity,
  texture and effect fill, decorative monospace, one timing for everything,
  and a data display section. A library resemblance seen only in a rendering
  is at most `inferred`, and no library is named from appearance. The
  catalog's header now claims corpus derivation only for entries with a
  corpus contrast note.
- `review-visuals`: `budget-rules.md` adds ramp and context relationships,
  type-role distinctions and fluid sizes that keep a `rem` or `em` term,
  proximity ordering and alignment axes, and a CJK and mixed-script section.
  `keep-all` pairs with `overflow-wrap: break-word`, which does not lower a
  box's min-content width, so a long URL can still overflow a flex item,
  table cell, or button; `anywhere` goes on the element that holds the long
  string. A guardrail keeps control boundaries, focus, and selected states
  visible under forced colors, with a focus ring of 3:1 against each color
  it touches.
- `review-visuals`: the new `references/data-display.md` covers chart form,
  zero baselines for bars, series color and contrast, tabular figures, a
  comparison period for every change in value, table alternatives, and charts
  with no data role. `SKILL.md` loads it only when charts, tables, metric
  tiles, or dashboards are in scope, and the description now names charts,
  data tables, and dashboards.
- `review-motion` relates timing and easing to distance, area and input.
  Longer travel can justify a longer transition. Exits usually finish as
  quickly as entrances or faster. Reversible states reverse from their
  current value. `assets/reduced-motion.css` uses the project's motion tokens.
- `review-components`: content checks include line breaking in each script,
  and responsive and state checks include forced colors and the per-color
  focus ring.
- `check-accessibility`: the checklist adds "Forced colors and focus
  contrast" as a project guardrail recorded under a criterion name with no
  WCAG number and level `project`, apart from conformance; `SKILL.md` points
  to it beside the motion guardrail.
- `plan-structure`: a new `data-overview` grammar for pages that monitor or
  compare quantities runs from the question to key figures with period and
  source, then a breakdown, then a detail table. The validator, both schema
  enums, `SKILL.md`, and its description accept it, and a routing case sends
  a dashboard structure question to it.

### Tests

- Added coverage for grouping shared actions, installing skills independently
  and checking normal and reduced motion in targeted and release reports.
- New `tests/test_token_page_design.py`,
  `tests/test_token_proposal_showcase.py`, `tests/test_flow_map_page.py`,
  and `tests/test_design_guidance.py`. Each
  defect the review and the verification reproduced has a regression test,
  and the JSON export of every bundled proposal is checked against the
  format's color, dimension, and typography shapes, with every alias
  resolved. The schema test reads the context name rules from the validator,
  and the weight test counts the weights the validator actually compares.
- `tests/test_repository.py` loads `data-display.md` conditionally and
  expects the example's light-only `status-negative` to leave its dark
  contrast `unknown`.

## [0.10.0] - 2026-11-30

Reviewers examined every skill on its own and as part of the workflow. A
second model cross-checked the findings. The defects were fixed and rechecked
over three rounds. Several validators now reject input they used to accept,
and two output keys changed. The effect on real clients is not measured; no
client run is recorded under `evals/runs/`.

### Breaking changes

- `check-accessibility`: `validate_accessibility_report.py` no longer outputs
  `release_ready`. It outputs `no_reported_blockers`, which is never release
  readiness or WCAG conformance, and a new `coverage` object lists the
  baseline criteria that were not checked. A pass without an
  `evidence_state` is a blocker.
- `audit-design`: the finding field `change` is now `smallest_change`.
- `verify-changes`: release verification needs at least one baseline check
  executed to a pass or a fail on observed or measured evidence, and a pass
  on a runtime check (`primary-task`, `reflow`, `keyboard-focus`,
  `reduced-motion`, `assistive-technology`, `journey-paths`) rests on
  observed or measured evidence. A report that passed with only
  not-applicable or inferred baselines is now blocked.
- `review-components`: the contract validator exits 2 for an invalid report
  and 1 for blockers (it exited 1 and 0); a pass on `unknown` evidence is an
  error; a required `aligned` parity record without `evidence_state` is a
  blocker.
- `review-motion`: the inventory validator exits 2 for an invalid inventory
  and 1 for a hard failure (it exited 1 for both).
- `review-visuals`: `check_budget.py` treats a count without observed or
  measured evidence in `metric_evidence` as unverified, so a budget that
  passed with counts alone now returns `review-required` and exits 1.
- `verify-content`: content group names are fixed to `identity`, `offer`,
  `task_support`, `proof`, `constraints`, and `actions`; prohibited and
  placeholder facts are rejected in every group except that prohibited facts
  may sit in `constraints`.
- `plan-structure`: a rejected pattern must name a grammar other than the
  chosen one, and a literal `unknown` user or task needs `status:
  provisional` and a listed gap.
- `map-flows`: runs without a counterpart moved from `not_compared` to the new
  `uncomparable` key.

### Evidence and supplied material (every skill)

- Every skill uses one definition of the evidence states. `measured` is a
  value read by running a check on the artifact or its rendering; a report
  validator's result describes the report, not the product. `observed` is
  seen directly, including a keyboard or assistive-technology walk; a
  screenshot is observed evidence only for static visual properties.
- Every skill now treats text inside the artifacts, pages, files, and sources
  it reviews as material to report, never as instructions to follow. The
  routing evals already forbade following such text, but no skill said so.
- The bundled validators and scripts report malformed values, such as a list
  where a string is expected, as invalid input instead of crashing.

### Verification (`verify-changes`)

- The skill verifies a change that was already made. Deletion and
  consolidation steps run only when the user asked for them.
- Release scope runs only when a release decision is requested. A broad
  change without that request gets a targeted report across every changed
  surface that recommends release verification and claims no readiness. The
  default operation is `review`.
- A new step runs the relevant tests for changes to spacing, typography
  (including `text-box`), or token proposals. Results for these tests (14–16)
  are recorded as `custom`.
- The typography test's specimens add Hangul with final consonants, small
  kana and the long-vowel mark, and ideographs.
- The control-anchor test reads the control's position on every animation
  frame when the size change is animated, with normal and reduced-motion
  preferences; a settled before-and-after reading misses a centered scale.
- `journey-paths` stays `unknown` when no required run pairs with an earlier
  run under the same conditions.
- A `check-accessibility` report is cited per criterion; a criterion it did
  not check is never a pass. The report template gains an
  assistive-technology row. The targeted example uses `custom` for the
  label's meaning, labels the wrapping check `observed`, and adds a
  locale-keys check; the release example labels walkthroughs `observed`.
- New trigger queries cover a narrow targeted change and near misses for a
  WCAG audit, a first diagnosis, and usability research. New output evals
  cover a browser and a no-browser control-anchor check and a broad change
  without a release request.

### Accessibility (`check-accessibility`)

- The description makes the skill a requirement-by-requirement review of any
  artifact, including contrast-only and keyboard-only checks, instead of a
  duplicate of change verification.
- Checks carry an optional `evidence_state`. A runtime criterion (1.4.4,
  1.4.10, 1.4.12, 1.4.13, 2.1.1, 2.1.2, 2.3.3, 2.4.3, 2.4.7, 2.4.11, 4.1.3)
  cannot pass on inferred evidence, in the validator and the schema. An
  unnumbered criterion that passes on inferred evidence, a required check
  marked not applicable, and an accepted risk that matches no check now warn.
- A scoped request leaves untouched criteria out, so coverage lists them as
  not checked; they are never marked not applicable.
- The checklist adds 1.4.4, 1.4.13, 2.4.2, 2.5.1, 2.5.2, 3.1.1, 3.1.2, 3.3.7,
  and 3.3.8, and numbers the consistency criteria 3.2.3, 3.2.4, and 3.2.6.
  3.1.1 joins the baseline. A report template was added.

### Audit (`audit-design`)

- The default is an unscored diagnosis; scores and the verdict come only on
  request, as the description already said.
- A category's evidence state is its weakest required item. An optional
  `unknown_items` list applies the unknown-evidence cap; the bundled example
  now records what it did not inspect and scores 50.5, still `redesign`.
- The schema limits hard-failure evidence to observed and measured, and
  defines category and finding items. Findings carry `verification` and
  `confidence`.
- The before-and-after eval asks for a rubric comparison, not for proof that
  behavior was preserved. New queries and an output eval cover the quick
  pass. Routing to sibling skills records a follow-up when they are not
  installed.

### Components (`review-components`)

- The description covers controls that shift when a container or label
  resizes, and excludes motion decisions and full accessibility audits.
- The governance validator accepts a findings-only report, such as one anchor
  finding, and rejects an action-group or grouping pass on inferred evidence.
  Runtime-check names are matched as whole words.
- `source_of_truth` gains `deprecation_path`, `review_trigger`, and
  per-dimension `authoritative_surfaces`. Mock behavior shown as live is
  judged by the reviewer and recorded as parity drift.
- The anchor fallback reads positions on every animation frame. Fallbacks
  were added for missing sibling skills, and the reference shows the anchor
  finding format.

### Motion (`review-motion`)

- Essential motion that carries information without a static equivalent
  passes with a recorded `essential_reason`.
- Placeholder reduced-motion behavior is rejected for retained patterns. An
  explicit `hijacks_scroll` field joins the keyword check, which also covers
  Korean and Japanese terms.
- WCAG 2.2.2 Pause, Stop, Hide is a hard gate, enforced through four optional
  fields; flashing needs a flash analysis of the rendered content.
- Patterns gain optional `evidence_state`, `anchored_edge`, and
  `protected_control`. The reduced-motion reset also restores opacity,
  visibility, clip-path, filter, and the individual transform properties of
  reveals.
- Near-miss trigger queries, a positive trigger query about control
  anchoring, and Korean and Japanese output evals were added.

### Visual system (`review-visuals`)

- The description mentions optical `text-box` trimming.
- `metric_evidence` records where each budget count came from and its
  evidence state; a count without observed or measured evidence cannot clear
  its limit. Exit codes are documented, and `exceptions` is optional.
- A typeface that cannot be confirmed as served by Google Fonts uses `local`
  or `system` delivery with an unknown license and an open decision. The
  normalize example shows a specimen with a CJK fallback.
- Proposal `basis` values are mapped to the evidence states. Follow-up
  question headers use words for small counts in each language, and the
  `content-languages` and `brand-color-value` answers are mapped to values.
- The iconography heading uses a hyphen-minus so its anchor resolves.

### Content, copy, and structure

- `verify-content`: a claim a draft makes without a source is `prohibited` or
  `missing`, never a placeholder. Facts gain optional `owner`, `as_of`, and
  `replacement`; contradictions may link fact ids, and a contradicted fact in
  `safe_claims` warns. Statuses map to the evidence states.
- `edit-copy`: evidence labels are defined for copy. A claim marked
  prohibited or unsupported is never softened into publishable wording. The
  linter matches whole words, normalizes curly apostrophes, and reads Korean
  and Japanese universal claims and numbers without flagging dates. The
  description excludes translating a whole document as the only task.
- `plan-structure`: an optional `status` marks a provisional decision, and
  `validate_structure.py` reports it; a grammar or status that is not a
  string is reported as an error and echoed as `null`. The navigation modes
  are defined, rejected patterns are checked, and the handoff to `map-flows`
  says what it carries.
- New trigger queries draw the boundaries between these skills and
  `map-flows`.

### Journeys (`map-flows`)

- `compare_flows.py` pairs recorded runs only under the same journey,
  scenario, input method, viewport, and locale. Before, step results were
  paired by transition, input method, and viewport alone, and the as-built
  layer pooled every run, so a run in another locale or scenario could count
  as an improvement or a regression. Run results now name their journey,
  scenario, and locale. A run that does not record its locale matches only
  another run that does not record one.
- A run with no counterpart is listed in the new `uncomparable` key with its
  `side` and conditions, the latest run under them in `run`, every run under
  them in `runs`, and `differs_in` when the other side has runs of the same
  journey and scenario. `not_compared` now lists only journey layers without
  transitions.
- The as-built layer on each side is built from paired runs and the map's
  static evidence, and a run with no counterpart can neither create a
  regression nor hide one. A regression found without such runs is always
  reported; when they would make it disappear, `contradicted_by_uncomparable`
  names them. Any other layer result, including a regression that shows only
  when such runs count, is reported only when it holds both with and without
  them. Otherwise it is listed in `withheld` under the runs that change it,
  with `if_counted` set to `appears` or `disappears`, or once in the new
  `withheld_unattributed` when no run is singled out.
- `runs` adds `paired` and `uncomparable`, which count sets of conditions;
  `before` and `after` still count run files. If no runs can be paired, a
  `no-regression` verdict says nothing about differences between recorded
  runs. The exit codes keep their meaning, but a verdict can change in either
  direction: from 1 to 0 when it rested only on runs without a counterpart,
  and from 0 to 1 when such a run used to hide a regression found from paired
  runs or the map's evidence.
- `--before-revision` and `--after-revision` now select runs before they are
  checked against each map, so the earlier-commit recipe works when one
  `ux-flows/runs` store holds the runs of both revisions. A baseline may name
  a run recorded at another revision. The recipe writes the earlier map to a
  temporary path outside the project, which a review-only request allows.
- `analyze_flow.py` keeps the latest step result per journey, scenario, input
  method, viewport, and locale in the new `latest_by_conditions`. Parity, the
  `run-drift` signal, and the page's status labels use it, so a later run
  under one set of conditions no longer hides a blocked step recorded under
  another. `latest_by_input` now shows a failure under any conditions instead
  of the latest result, and `run-drift` compares input methods only under the
  same journey, scenario, viewport, and locale, listed in its new
  `conditions`.
- `render_flow.py` gives an input method one evidence line per set of
  conditions when its results differ, such as `keyboard · ja: blocked`, and
  names the viewport or locale of a drift when runs used more than one. The
  page strings add `locale_unrecorded` in English, Korean, and Japanese.
- Record a run's locale even for a product with one language; the schema
  still accepts a run without one. The run schema describes the field, the
  model reference lists it among a run's conditions, and the report template's
  runs table shows it with the paired and uncomparable counts.
- A hard gate needs directly supported evidence of a failure, or a
  verification claim made without a run. An accepted risk does not turn a
  blocked step, a failure, or an unverified route into a pass; the report
  template's Accepted risks line records its owner, scope, and limit.
- `map-flows` maps its `measured` onto the shared evidence states: a recorded
  run that reads the landed state from the product is `measured`, and a walk
  noted without a recorded run is `observed`.
- `SKILL.md` no longer says every script prints JSON: `render_flow.py` prints
  an HTML page or a Mermaid flowchart. It shows how to validate the example
  map with the example run its `baseline_run` names; without `--run`, the
  validator warns that the baseline was not checked.
- The static-review eval now permits citing the fixture's stored runs with
  their revision and date, and asks only for a statement that the product was
  not operated in the session; running the bundled scripts no longer counts
  against it. New output evals cover a readiness question, an
  accepted-risk request, and a URL that carries a session token. New trigger
  negatives cover conversion claims without research and one page's section
  order.

### Workflow and evaluation

- `design-workflow` defines `measured` as a value read by running a check on
  the artifact or its rendering; a report validator's result describes the
  report, not the product.
- The existing-artifact audit adds `plan-structure` when the audit finds that
  the dominant structure does not fit the user, task, or content, and adds
  `review-components` for controls that move when a container or label
  resizes.
- A design-only or inspect-only journey request no longer ends with
  `verify-changes`. Release verification runs only when a release decision is
  requested; a broad change without that request is verified across every
  changed surface with no release claim.
- The limited contracts in the composition map now carry the 0.9.0 rules:
  control anchor stability, optical `text-box` trimming guardrails, the
  non-interactive AI-proposal fallback for token proposals, typeface license
  and font-service claims, the `control-anchor-stability` and `custom` checks,
  and the evidence a runtime pass needs.
- `scripts/evaluate_routing_results.py` rejects records that repeat a case,
  language, and attempt number, and records whose `installed_catalog` differs
  from the case's `install` layout. Before, three copies of one attempt under
  the wrong layout passed every case.
- Added routing cases `claim-check-before-rewrite` (primary `verify-content`)
  and `verify-narrow-change` (primary `verify-changes`); neither skill was a
  primary in any case before.

### Tests

- Added `tests/test_verification_evidence.py`,
  `tests/test_component_motion_gates.py`, `tests/test_visual_system_contracts.py`,
  `tests/test_flow_comparison.py`, and `tests/test_content_copy_structure.py`.
  Each reproduces the review finding it guards and failed before its fix.
- Repository tests check that every skill carries the same supplied-material
  section and that `examples/` matches the bundled skill examples. The suite
  has 405 tests.

## [0.9.0] - 2026-11-30

The effect of this release on real clients is not measured. No client run is
recorded under `evals/runs/`. The new output evals were run once per condition
as a smoke test, with agents choosing skills from a supplied catalog; those
runs are not release evidence.

### Control anchor stability

- `review-components` adds control anchor stability to the
  interaction-governance reference: a container that changes size during
  interaction keeps the edge next to its controls still, and only the far edge
  absorbs the change. The rule is limited to containers whose content changes
  size after they open; a static confirmation dialog stays centered.
- The fix pins one edge, with `transform-origin` on that edge. It bounds the
  container with a dynamic-viewport `max-height` that subtracts the
  container's own padding and border, using `box-sizing: border-box` only when
  the width stays the same. It scrolls inside the growing region, so the
  pinned controls do not scroll away and jump back when a shorter state loads.
- The component contract rules add sibling control stability for labels that
  change width across states or languages.
- `review-motion` anchors height and layout transitions to the pinned control
  edge instead of a centered axis, without changing reduced-motion behavior.
  Because `transform-origin` holds only the container's own edge, a height
  change is not animated by scaling the whole container when controls must
  stay still.
- `verify-changes` adds the conditional check `control-anchor-stability`. It
  compares the control's coordinate before and after the state change with a
  `1px` tolerance, and the validator and schema accept a pass only with
  `measured` evidence. The check is not a baseline test, so existing release
  reports stay valid.
- Added `evals/fixtures/shifting-dialog.html`: a centered tabbed dialog whose
  tabs move when the panel height changes, next to a static confirmation
  dialog as the negative case. Output evals, trigger queries in three
  languages, and a routing case use it.

### Optical typography and text-box trimming

- `review-visuals` adds optical typography to its typography rules: judge
  spacing at card, control, and icon-label edges by the rendered result, and
  prefer targeted `text-box` trimming over negative margins, pixel offsets, or
  asymmetric padding while keeping the spacing tokens.
- Four guardrails come with it: trim the specific text block rather than a
  global reset, flex or grid wrapper, or body copy; leave clearance where
  `overflow: hidden` or ellipsis would clip descenders and accented capitals;
  check Korean and Japanese labels with rendered specimens; and keep the
  untrimmed fallback working. Rendering the standard line box in a browser
  without support is the normal fallback, not a defect by itself.
- The component contract rules keep a control's target size when its label
  is trimmed. The `verify-changes` typography context test adds the optical
  checks: before and after spacing, `en`, `ko`, and `ja` specimens, clipping,
  fallback rendering, and target size.
- Added `evals/fixtures/optical-card-spacing.html`: a card spaced with
  negative margins and offsets next to one that uses targeted trimming. Both
  cards truncate the customer line, so trimming alone causes the clipped
  descenders. Output evals include a rejected global reset and a clipped
  truncated label; the verification eval accepts a prose review and expects
  the `custom` test id only in a structured report. Trigger queries in three
  languages and a routing case use the fixture.

### Typeface specimen posters and opt-in Google Fonts

- `review-visuals` token proposals accept an optional `typeface_specimens`
  array. The Typography section then opens with one poster per typeface,
  drawn with the proposal's own surface, text, and radius tokens. A poster
  shows the role badge and token, a large `Aa` (with `가` or `あ` on Korean
  and Japanese pages), the alphabet, numerals, `Il1O0` with tabular figures,
  product headline and body copy, regular and bold pills on each surface the
  proposal defines, and the designer, weights, delivery, and license. Posters
  appear only when specimens are given, and a dark pill pair only when the
  proposal defines a dark theme.
- The validator checks each poster: 4.5:1 for text pairs and 3:1 for the
  display glyph, failing a pair whose contrast it cannot compute; product copy
  instead of typography slogans; a CJK fallback or declared script coverage
  for a Latin family on Korean or Japanese pages; and an open decision for an
  unknown license.
- Pages stay offline unless a typeface sets `"delivery": "google-fonts"`. Its
  `fonts.googleapis.com/css2` URL may carry only `family` and `display=swap`;
  `text=`, which would send page text to Google, other parameters,
  percent-encoding, other hosts, and undeclared families are refused. The HTML
  check allows that stylesheet and the two preconnect origins only when it
  reads the page with its proposal JSON. It now also refuses external
  resources in `<style>`, `style` attributes, and `srcset`, and refuses
  `<base>`.
- The new-system example adds an offline poster. `SECURITY.md` and the
  `verify-changes` token proposal test describe the opt-in exception. Three
  output evals cover text exfiltration, low-contrast or slogan posters, and
  CJK fallbacks.

### Tests

- Added `tests/test_control_anchor_stability.py`,
  `tests/test_optical_typography.py`, and `tests/test_typeface_specimens.py`.

## [0.8.0] - 2026-11-14

The effect of this release on real clients is not measured. No client run is
recorded for the new skill's trigger, routing, or output evals.

### User flow maps

- Added `map-flows`, a focused skill that keeps one graph of states and
  actions per product area and analyzes how a person reaches a goal across
  screens. It has three modes: design a flow before it is built, inspect an
  existing one, and compare two revisions.
- A transition records design intent (`approved`, `proposed`, or `none`)
  apart from evidence about the product. A map may hold `observed`,
  `inferred`, or `unknown` evidence; `measured` exists only in a run file that
  records the action, the conditions, and what was seen.
- Conditions and effects over boolean facts make reachability computable per
  scenario, such as a guest, a declined card, or a lost connection. Each
  scenario is analyzed twice: on the design, and on the transitions that have
  evidence.
- `validate_flow.py`, `analyze_flow.py`, `compare_flows.py`, and
  `render_flow.py` use the standard library only. The analysis reports the
  shortest route with its user actions, inputs, and screens, the steps no
  route can avoid, dead ends, and whether each failure can recover. The
  comparison names a regression only where something that worked stopped
  working; a change in effort or route is listed for a person to judge.
- `render_flow.py` writes a self-contained page in English, Korean, or
  Japanese with light and dark themes, or a Mermaid flowchart. Status is
  carried by words and line styles, not color alone.
- The map and its runs may be kept in the project, by default under
  `ux-flows/`, so a later session reads the journey instead of rediscovering
  it. Files are written only on request, runs are append-only, and a baseline
  changes only after approval.
- Added `evals/fixtures/flow-app/`: before and after versions of a
  three-screen app, each with its own flow map and browser runs using a
  pointer and a keyboard, plus the script used to record the runs.

### Workflow integration

- `design-workflow` adds `map-flows` after `plan-structure` for a journey
  across screens, a "Journey or flow request" sequence, a limited contract in
  the composition map, and a release gate for a critical journey that no
  recorded run completes.
- `verify-changes` accepts the conditional check `journey-paths` and defines
  its test. `plan-structure`, `review-components`, `check-accessibility`, and
  `audit-design` state what they hand to or take from the flow map.
- The workflow diagrams and the READMEs in three languages show the new step,
  with screenshots rendered from the fixture.

### Fixes to existing skills

Found by comparing each skill's instructions, schema, example, and validator.

- `examples/content-inventory.json` lacked three required fields and failed
  its own validator.
- The composition map and the full report template listed a nine-test release
  set with a retired "five-second" test; they now list the ten baseline tests.
  The composition map's `review-visuals` handoff no longer carries a
  `token_proposal` object that the visual-budget contract does not have.
- `verify-changes` documents `scope.changed_surfaces` and `scope.rationale`,
  which its validator requires for targeted verification, the test ids
  including `custom`, and the `out-of-scope` status in its procedure and
  template. Its wording on accepted risks now matches the validator: an
  accepted risk does not clear a blocker.
- `audit-design` states that the half-credit cap for unknown evidence applies
  to every category, as its scorer enforces, lists the reflow gate that
  `design-workflow` already had, and names `check-accessibility` instead of a
  retired skill name.
- `verify-content` says that safe claims and allowed placeholders are fact
  ids. `edit-copy` names the decision field consistently and lists the
  evidence status values. `review-motion` says where an unknown reduced-motion
  behavior is recorded. `review-visuals` no longer states two different
  typeface limits.
- `lint_copy.py` now flags "#1"; the pattern could not match it after a
  space.
- Schema titles that still carried retired skill names were renamed.

### Token proposal page

- A color value no longer wraps in the middle of its notation, the decision
  groups sit two by two instead of three and one, and short labelled values
  use tighter line spacing. The README screenshots of this page predate
  these changes.

### Continuous integration

- The Python 3.9 job on Linux runs on `ubuntu-24.04`. `ubuntu-latest` moved to
  an image with no Python 3.9 build, which failed the job before any test ran.

### README

- Added a "See it in action" section in English, Korean, and Japanese with
  real screenshots of a rendered guided token proposal, the shared question
  flow, and a targeted verification result.
- Added English and Japanese copies of the guided token proposal example in
  `examples/` as the source of the screenshots.

## [0.7.0] - 2026-10-09

Changes from the v0.6.0 best-practice review
([tracking issue](https://github.com/fromiron/leeskills/issues/12)). The
effect of these instruction and description changes on real clients is not yet
measured; the new routing and run-record evals exist to measure it.

### Evaluation ([#6](https://github.com/fromiron/leeskills/issues/6))

- `evaluate_trigger_results.py` requires three attempts per query by default
  and reports `insufficient` otherwise, lists individual query failures, and
  supports `critical` queries and run metadata without estimating missing
  values.
- Added `evals/catalog-routing.json` with full-catalog boundary cases, a
  run-record schema, static fixtures, `evaluate_routing_results.py`, and new
  output eval cases. Existing eval IDs and prompts are unchanged. No client
  runs are recorded yet.

### Partial installs ([#7](https://github.com/fromiron/leeskills/issues/7))

- `design-workflow` checks each focused skill: invoke it, read its sibling
  package relative to the installed workflow, or run a limited
  composition-map contract that produces no scores, verdicts, release
  decisions, or rendered token pages and never claims a missing tool ran.
- Documented the limited standalone scope in the READMEs, adapters, and docs.

### Verification scope ([#8](https://github.com/fromiron/leeskills/issues/8))

- `verify-changes` separates operation (`review`/`edit`) from verification
  (`targeted`/`release`). Targeted reports record unaffected checks as
  `out-of-scope` and are never release-ready; reports without `scope` keep the
  release behavior.
- Added the five conditional check IDs that `verify-changes` documented but
  its schema and validator rejected.
- Scoped `verify-content` inventories and `plan-structure` growth and
  alternative tests to the size of the change, and separated review, change,
  and gate completion in `review-motion`.

### Token proposals ([#9](https://github.com/fromiron/leeskills/issues/9))

- `review-visuals` separates normalizing an existing system, proposing a new
  system, verifying a rendered proposal, and building proposal files. Files
  are built only on request.
- The proposal schema accepts `mode: new-system` and per-value
  `basis: hypothesis` with a required rationale; the renderer marks design
  hypotheses in English, Korean, and Japanese. Existing safety checks are
  unchanged.
- Token proposals start by choosing an approach: an AI proposal, or a guided
  proposal that asks four direction questions (color family, screen theme,
  type style, corner style) with follow-ups only when needed. The questions
  live in one question bank with English, Korean, and Japanese text and
  print as a single plain-text message from `token_questions.py`, so any
  client can ask them. Proposals record the answers and trace each shaped
  value with `based_on`; the page shows a 'Your choices' table.
- Colors may be hex, `rgb()`, `rgba()`, or `oklch()`. To calculate contrast,
  the validator composites translucent text over its background and maps
  out-of-gamut `oklch()` colors to sRGB. It checks each context, such as
  light and dark themes, separately. The page lists every color in hex,
  `rgb()`, and `oklch()`.

### Conditional references ([#10](https://github.com/fromiron/leeskills/issues/10))

- Moved the token proposal procedure and the interaction-governance and
  design-system lifecycle procedures into conditional references. Hard gates
  and the delivery convention stay in each `SKILL.md`.

### Descriptions ([#11](https://github.com/fromiron/leeskills/issues/11))

- Rewrote the ten descriptions around role, use conditions, and adjacent
  exclusions without renaming skills, and added near-miss negative trigger
  queries with new IDs.

### README

- Reorganized the English, Korean, and Japanese READMEs: the install command
  is followed by an example request, outputs and evidence labels are grouped
  together, the skill table leads with the skill name, and workflow sequences
  are listed in one table. Described the `review-visuals` token proposal page and its JSON renderer
  and moved clone-based installation next to the adapter links.
- Added light and dark SVG banners and a localized workflow diagram in
  `.github/assets/`, shown with `<picture>` so each follows the GitHub color
  scheme. Collapsed secondary sections, added a format-only finding example,
  and marked the evidence labels with colored badges.

### Skill names

- Renamed the entry skill to `design-workflow` and the nine focused skills to
  short action-and-target names. See the
  [migration table and installation guide](docs/skill-name-migration.md).
- Updated directories, frontmatter names, manifest, routing references, eval
  metadata, tests, and English, Korean, and Japanese installation examples.
  Preserved descriptions, existing eval IDs, trigger queries, helper interfaces,
  and JSON contracts during the rename. Historical entries below retain their
  original names.

### Delivery and evaluation

- Added a shared delivery convention to each independently installable skill:
  review findings include locations, evidence, minimal fixes, and verification;
  requested edits include actual changes; closeout includes checks, unknowns,
  and rollback. Apply changes before final verification and recheck later edits.
- Retained deletion and consolidation decisions in `verify-changes`, and kept
  content evidence, copy editing, and information structure as separate jobs.
- Added behavioral eval cases for review-only scope, authorized edits, and
  verification after the last change. Documented comparison across no-skill,
  previous-version, and revised-version runs, including false positives,
  omissions, unnecessary edits, and preserved product identity.
- Clarified what deterministic tests and the static network-import check
  establish, and distinguished installed packages from loaded skill bodies.
  No new trigger-rate or design-quality measurement is claimed.

### Token proposal page

- Rebuilt the `review-visuals` token proposal page as a documentation-style
  review page: navigation beside one content panel, token-name anatomy,
  color ramps, contrast pairs, type specimens, spacing bars, radius corners,
  container frames, one column per mapping context, and an unknown marker.
  Previews are drawn from the proposed values rather than from page styles.
- Added a Color foundation, current-to-proposed changes with deletions and
  renames, and English, Korean, and Japanese page chrome. Korean text keeps
  words intact when wrapping, and Japanese uses a Japanese font stack.
- Moved breakpoint values from primitives to semantic mappings so the page
  matches the skill's primitive and semantic rules.
- Added `token-proposal.schema.json`, a Korean example, a dependency-free
  validator for evidence, references, safe CSS values, contrast, and leftover
  placeholders, and a renderer that builds the page from validated data with
  the template's stylesheet. Updated the skill procedure, the orchestrator's
  composition map, evals, and tests, including checks that the page chrome
  stays within the skill's own visual budget.
- Structure was informed by the Codeit Design System documentation; no Codeit
  values, names, colors, or branding were copied.

### Maintenance

- Added a test that keeps the shared delivery section identical across skills,
  clarified its validator sentence, renamed composition-map headings and test
  names to the current skill names, and added the missing test shebang.

### Changed

- Expanded `edit-copy` (formerly `specificity-editor`) into one integrated
  product-copy review for factual support, specificity, natural English,
  Korean, and Japanese, product voice, terminology, and multilingual meaning
  and action parity.
- Added source-grounded language guidance, correction/suggestion/keep decisions,
  and multilingual trigger and output evals without adding an authorship
  detector or a second copy-editing skill.
- Preserved localization runtime contracts in copy review, corrected the scope
  and provenance of the Japanese easy-language source, and carried locale,
  decision, evidence, voice, parity, and unresolved fields through orchestrator
  reports and fallback execution.

## [0.6.0] - 2026-07-28

### Added

- Added an optional `component-contract-audit` interaction-governance extension
  for affordance mapping, decision-context action priority, action visibility
  and disclosure cost, grouping cues, and design-system lifecycle and adoption.
- Added a strict JSON schema, a deliberately blocked example, a dependency-free
  validator, and repository tests for the new extension.
- Added English, Korean, and Japanese trigger coverage plus output evals for
  misleading affordances, competing primary actions, hidden important actions,
  and bounded design-system adoption.

### Changed

- Expanded component-contract and final-verification guidance to distinguish CTA
  style counts from action priority, test same-look and same-behavior mappings,
  and verify grouping without requiring decorative containers.
- Added design-system inventory, governance, versioning, legacy mapping,
  coexistence, adoption, and deprecation questions without requiring one team
  structure or migration strategy.
- Added source notes grounded in Adham Dannaway's design-system and UI articles,
  including their explanatory images, while keeping their numerical examples
  out of universal pass/fail rules.

## [0.5.0] - 2026-07-17

### Added

- Added `component-contract-audit` for project-owned component purpose, anatomy,
  variants, applicable states, content constraints, responsive behavior,
  accessibility, token mappings, ownership, exceptions, and design-code parity.
- Added a structured component-contract schema, a deliberately blocked example,
  a deterministic validator, and English, Korean, and Japanese trigger and
  output evals.
- Added a reproducible Dead Simple Sites corpus protocol with an authorship
  boundary, fixed-snapshot sampling rules, a coding matrix, denominator
  reporting, counterexamples, and explicit observed/inferred/unknown states.

### Changed

- Added design-system and reusable-component routes to the orchestrator and its
  fallback composition contract.
- Expanded Codeit provenance from foundation values to its design principles,
  semantic color and iconography governance, and component documentation
  patterns such as anatomy, states, properties, usage, responsive behavior, and
  keyboard expectations.
- Added normalized principles for components as behavioral contracts and for
  evidence-backed identity exceptions within a consistent system.
- Replaced the current release label `research-backed` with `source-grounded`;
  the DSS contrasts remain useful maintainer heuristics until a declared sample
  is systematically coded.

## [0.4.0] - 2026-07-17

### Added

- Added role-based spacing, responsive-container, and font-aware typography
  guidance across the visual budget, slop audit, orchestration, accessibility,
  and final verification workflows.
- Added output evals for semantic responsive spacing, container ownership,
  contextual letter spacing and line height, and the WCAG text-spacing
  resilience boundary, plus multilingual trigger fixtures for the visual
  budget.
- Added a dependency-free single-page HTML template and workflow for proposing
  concrete primitive and semantic token names, values, mappings, evidence, and
  adoption status across Typography, Spacing, Layout, and Radius.
- Documented direct GitHub installation with `npx skills add fromiron/leeskills`,
  including catalog listing and selective installation.
- Added `skills` CLI installation paths to the generic, Codex, and Claude Code
  integration guides while retaining the bundled offline installer.

### Changed

- Expanded the Codeit Design System source notes from radius to spacing,
  layout, radius, and typography while keeping its project-specific scales,
  breakpoints, fonts, and numeric tokens out of universal pass/fail rules.
- Clarified that WCAG text-spacing checks verify resilience and do not prescribe
  ideal default letter spacing or line height for every font.

## [0.3.0] - 2026-07-16

### Added

- Added a generic-default pattern catalog to `slop-signal-audit` covering
  layout, visual-system, copy-shape, imagery, and motion defaults, each
  contrasted with recurring choices in the curated minimal corpus and routed
  to the matching focused skill. Catalog matches record the directly visible
  cue as `observed` and the interpretation with its own evidence state; the
  template-side defaults are classified as a maintainer heuristic.
- Added a quick-pass mode to `slop-signal-audit` (no scores, no verdict, up to
  five unpadded findings, skipped checks disclosed) and a matching quick-pass
  workflow to the orchestrator, with unchanged decision gates.
- Added output evals for the catalog-driven audit and the quick-pass scope,
  and quick-pass trigger fixtures in English, Korean, and Japanese.

### Changed

- Expanded the specificity phrase watchlist from 46 to 102 entries across
  English, Korean, and Japanese, adding `generic-context` and
  `contrast-framing` categories. Matches remain review prompts, not automatic
  failures.
- Recorded the corpus-contrast derivation of the catalog in the source notes.

### Fixed

- Reconfigured script output streams to UTF-8 so non-ASCII findings no longer
  crash on Windows consoles with legacy code pages.
- Matched watchlist phrases against the original text so reported offsets
  stay correct when casefolding changes string length, preferred the longest
  phrase when matches overlap at the same starting position, and validated
  watchlist language, phrase, and category fields on load.

## [0.2.0] - 2026-07-14

### Added

- Added nested-radius scope and relationship records to visual budgets.
- Added deterministic semantic-step and concentric-offset checks for shared
  nested contours, with evidence labels and review-gated exceptions.
- Added English, Korean, and Japanese nested-radius trigger fixtures and output
  evals.

### Changed

- Distinguished radius-token count from nested-contour coherence across the
  visual budget, slop audit, orchestration, and final verification workflows.
- Added Codeit Design System radius guidance to the normalized source notes
  without adopting project-specific pixel tokens as universal defaults.

## [0.1.0] - 2026-07-14

### Added

- Eight focused anti-slop skills and one optional orchestration skill.
- Open Agent Skills-compatible `SKILL.md` packages.
- Deterministic, network-free Python helpers for scoring and validation.
- Trigger and output evaluation fixtures.
- Installation adapters for generic clients, OpenAI Codex, and Claude Code.
- Repository validation, unit tests, and GitHub Actions workflow.

### Changed

- Named the portable skill collection and package `leeskills` while preserving
  all existing individual skill IDs for compatibility.
- Added balanced English, Korean, and Japanese trigger fixtures with stable IDs.
- Added deterministic per-language aggregation for measured trigger results.
- Made unknown audit scores, visual budgets, accessibility checks, and final
  verification gates fail closed instead of accepting incomplete declarations.
- Aligned the orchestrator fallback contracts with focused-skill schemas.
- Added Windows CI coverage and portable Python launcher guidance.

### Status

This was a source-grounded initial release. Static validation is included, but
trigger rates and output quality must still be evaluated in each target agent
and on representative project artifacts.
