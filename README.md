<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset=".github/assets/banner-dark.svg">
  <img src=".github/assets/banner-light.svg" width="100%" alt="leeskills: scattered interface fragments pass through a review frame and become an ordered list">
</picture>

<h3>Review interface work for unsupported claims, generic copy,<br>and design that does not help the user's task.</h3>

<a href="https://github.com/fromiron/leeskills/actions/workflows/validate.yml"><img alt="Validation status" src="https://github.com/fromiron/leeskills/actions/workflows/validate.yml/badge.svg"></a>
<img alt="Version 0.10.0" src="https://img.shields.io/badge/version-0.10.0-007FA8?style=flat-square">
<img alt="Open Agent Skills format" src="https://img.shields.io/badge/format-Agent_Skills-111111?style=flat-square">
<a href="LICENSE"><img alt="MIT license" src="https://img.shields.io/badge/license-MIT-F4E9D8?style=flat-square"></a>

**English** · [한국어](README.ko.md) · [日本語](README.ja.md)

[Quick start](#quick-start) · [See it in action](#see-it-in-action) · [How it works](#how-it-works) · [Skills](#skills) · [What you get back](#what-you-get-back) · [Docs](#documentation)

</div>

<br>

leeskills gives a coding or design agent eleven review skills: one workflow
skill that plans the review, and ten focused skills for content, information
structure, user flows, components, visual systems, copy, motion,
accessibility, and final verification. They work in English, Korean, and Japanese.

> [!NOTE]
> The skills judge the artifact in front of them. They do not guess who made it
> or whether AI was involved, and they do not fill gaps with invented customers,
> metrics, quotes, or results.

## Quick start

```bash
npx skills add fromiron/leeskills
```

The open [`skills` CLI](https://skills.sh/docs/cli) fetches this GitHub
repository and installs the packages under `skills/`. Nothing is published to
npm. Then ask your agent in plain language:

```text
Review this landing page with leeskills. Point out generic copy, unsupported
claims, and design choices that do not help the main task. Keep the product's
actual voice, required actions, and accessibility. Separate observations from
inferences, make the smallest complete fix, and check the main flow again.
```

To inspect the catalog or install only the workflow skill:

```bash
npx skills add fromiron/leeskills --list
npx skills add fromiron/leeskills --skill design-workflow
```

Installed alone, `design-workflow` runs a limited review: it reports which
focused skills were missing and gives no scores, verdicts, or rendered token
pages. Install the full catalog for the complete workflow.

> [!TIP]
> Upgrading from the previous skill names, such as `anti-ai-slop`? Follow the
> [migration guide](docs/skill-name-migration.md) so local changes are kept and
> old and new packages are not both discovered.

## See it in action

Every screenshot below is a real page rendered by the bundled script from the
example data in [`examples/`](examples/README.md). Nothing is mocked up.

### Choose how tokens are proposed

Before proposing design tokens, the agent asks once: analyze the project on its
own, or ask you a few questions first. The questions come from one shared
question bank and print as plain text, so Claude Code, Codex, and any other
client ask exactly the same thing.

```text
1. How should the design token proposal be made?
   A. AI proposal: analyze the project and propose
   B. Guided: answer 4 short questions first

You › B

1. Which color family should lead the interface?
   A. Blue or navy
   B. Green or teal
   C. Warm (red or orange)
   D. Let the AI choose
   Or write your own: another hue, neutral, or an existing brand color such as
   #0f766e, rgb(15, 118, 110), or oklch(51.1% 0.086 186.4)
… screen theme, typeface style, and corner style follow …

You › 1 oklch(52% 0.17 255)  2C  3D  4B
```

### Review the proposal as one page

<img src=".github/assets/showcase/token-proposal-cover-en.png" width="100%" alt="Cover of the token proposal 'Clinic scheduling tokens (example)', set on the proposal's blue brand color with a line drawing of rounded corners and spacing arcs and the prepared, approach, and status notes">

<sub>**It opens on the brand.** The cover is painted in the proposal's first brand color. Its text uses the proposal's `primary-foreground` when that reaches 4.5:1, and white or ink otherwise. Its line drawing is built from the proposal's own radius and spacing tokens.</sub>

<img src=".github/assets/showcase/token-proposal-themes-en.png" width="100%" alt="Color roles section: a small booking card drawn in the light and dark themes side by side, with the primary buttons outlined while the 'primary' step is in view, and the role's light and dark primitives listed beside it">

<sub>**Every role, in light and dark.** As you scroll through the color roles, a small interface painted only with the proposal's roles outlines where the current role is used, in both themes. Every text pair and the focus ring are checked for contrast in each theme.</sub>

<img src=".github/assets/showcase/token-proposal-type-en.png" width="100%" alt="Typeface posters for system-ui on a primary light, a neutral light, and a primary dark surface, each with a large 'Aa', glyphs, a headline and body sample, weights, delivery, license, and a type scale from 12 to 48 px stepped through the color ramp">

<sub>**Typefaces as a poster series.** Each typeface is shown on the proposal's own surfaces with its glyphs, weights, how it is delivered, and its license. The type scale below it uses the real sizes and steps through a real color ramp.</sub>

The page ends with the tokens as CSS custom properties and design-token JSON,
light and dark included, each with a copy button. Render the same page yourself:

```bash
python skills/review-visuals/scripts/render_token_proposal.py examples/token-proposal-showcase.en.json --output token-proposal.html
```

To see how answers to the questions above are traced to the tokens they shaped,
render `examples/token-proposal-guided.en.json` instead.

### Checks that know their scope

A one-label change gets targeted checks. It can pass for the changed surface,
and it still never calls the product release-ready. This is the bundled
validator's output for that case, trimmed:

```json
{
  "verdict": "targeted-pass",
  "release_ready": false,
  "not_checked": ["deletion", "glance-hierarchy", "growth", "keyboard-focus", "primary-task", "provenance", "reduced-motion", "substitution"]
}
```

### Map a journey and see what is verified

`map-flows` keeps one map of how a person reaches a goal across screens. The
map keeps two things apart: what was designed, and what is known about the
product. A step counts as verified only when a recorded run performed it. The
pages below come from the bundled fixture app, walked with a real browser by
pointer and by keyboard.

<img src=".github/assets/showcase/flow-map-overview-en.png" width="100%" alt="Top of the flow map page for 'Log a workout': 4 recorded runs, 7 of 19 transitions verified by a run, revision flow-app-before, an evidence bar split into verified, seen, and unevidenced steps, and the first finding, 'Goal not reachable'">

<sub>**How much is known, at a glance.** The bar separates steps a run verified from steps only seen in code and steps with no evidence. A finding that another skill should judge names that skill.</sub>

<img src=".github/assets/showcase/flow-map-diagram-en.png" width="100%" alt="Flow map drawn as state cards with its key beside it. The default route comes first, with a tinted band under the wires of its numbered steps. Each row is an action with its destination, condition, and a status word such as VERIFIED, SEEN, NO EVIDENCE, or BLOCKED · KEYBOARD; a × at the start of a wire marks a step that some recorded runs could not pass">

<sub>**Each card is a state; each row is an action.** The default route comes first; its steps are numbered and their wires run on a tinted band. Wires on the right lead down the page and wires on the left lead back up. Status is written in words and line styles, not color alone. Here the pointer run reached "Add set" and the keyboard run did not, so its wire starts with a ×.</sub>

Render the same page yourself, or compare two revisions:

```bash
python skills/map-flows/scripts/render_flow.py evals/fixtures/flow-app/before/ux-flows/log-workout.flow.json --revision flow-app-before --output flow-map.html
python skills/map-flows/scripts/compare_flows.py evals/fixtures/flow-app/before/ux-flows/log-workout.flow.json evals/fixtures/flow-app/after/ux-flows/log-workout.flow.json
```

The comparison reports a regression only where something that worked stopped
working. A longer route, such as a new confirmation before discarding a
workout, is listed as a change for you to judge.

## How it works

Start with `design-workflow` for a broad review. It picks only the steps the
artifact needs; the diagram shows the full route for a new interface. Use a
single focused skill when the job is narrow.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset=".github/assets/workflow-en-dark.svg">
  <img src=".github/assets/workflow-en-light.svg" width="100%" alt="design-workflow routes a request through three stages: audit-design for an existing artifact, verify-content, plan-structure, and map-flows for a journey across screens; review-components, review-visuals, edit-copy, and review-motion; then check-accessibility, requested edits, and verify-changes.">
</picture>

Dashed steps run only when needed: `audit-design` for an existing artifact,
`map-flows` for a journey across screens, `review-components` when reusable
components are in scope, and edits when you ask for them. Review-only requests leave artifact files unchanged.

## Skills

| Skill | Output |
|---|---|
| **`design-workflow`**<br>Review an interface end to end | A scoped sequence of skills and one combined result |
| **`audit-design`**<br>Diagnose an existing artifact | Observed problems and a cleanup order, with risk scores on request |
| **`verify-content`**<br>Check which claims the sources support | A source-traced content inventory with gaps left visible |
| **`plan-structure`**<br>Choose content order and navigation | A task-based structure, with rejected options recorded |
| **`map-flows`**<br>Map a journey across screens | A flow map that separates the design from product evidence; routes, recovery, dead ends, and regressions; and, on request, a [rendered map](#see-it-in-action) |
| **`review-components`**<br>Define a reusable UI contract | Anatomy, states, behavior, accessibility, ownership, and design-code parity |
| **`review-visuals`**<br>Tighten the visual system | A visual budget; responsive, typography, and nested-radius checks; and, on request, a [token proposal page](#see-it-in-action) built by AI analysis or from your answers |
| **`edit-copy`**<br>Edit product copy | Specific, supported copy in the product's voice for each locale |
| **`review-motion`**<br>Review animation and transitions | Keep, reduce, replace, or remove decisions, with reduced-motion support |
| **`check-accessibility`**<br>Check accessibility criterion by criterion | Semantics, keyboard, focus, reflow, contrast, and status checks, with what was not checked |
| **`verify-changes`**<br>Check the finished work | Targeted checks for a narrow change, or the full deletion, growth, reflow, provenance, and primary-task set for a release decision |

`verify-content` decides what may be claimed; `edit-copy` decides how to say
it. Cards, gradients, and motion are not banned. They stay when they help the
task and there is a reason for them.

<details>
<summary><b>Typical sequences</b></summary>

<br>

| Situation | Sequence |
|---|---|
| New interface or landing page | `verify-content` → `plan-structure` → `review-visuals` → `edit-copy` → `review-motion` → `check-accessibility` → edits → `verify-changes` |
| Existing interface | `audit-design` → focused skills as needed → edits → `verify-changes` |
| Journey such as onboarding or checkout | `map-flows` → `review-components` or `check-accessibility` for its findings → edits → `map-flows` to compare → `verify-changes` |
| Design system or component | `review-components` → `review-visuals` → `check-accessibility` → edits → `verify-changes` |
| Copy only | `verify-content` → `edit-copy` → edits → targeted `verify-changes` |

The edit step runs only when you ask for changes.

</details>

## What you get back

| You ask for | You receive |
|---|---|
| **A review** | Each finding with its location, evidence, the smallest fix, and how to verify it. Artifact files stay unchanged. |
| **Edits** | The actual changes, then a final check, the checks run, items left unverified, and how to roll back. |
| **A quick look** at a small draft | The `audit-design` quick pass: up to five findings, no score or release verdict, and a list of skipped checks. |

A review finding reads like this. The content below is an illustration of the
format, not output from a real product.

```text
Observed · Hero headline · src/pages/index.html:14
  Evidence  "Supercharge your workflow" has no matching fact in the content inventory.
  Fix       Replace it with a supplied fact, such as the supported export formats.
  Verify    Re-run verify-content and confirm the headline maps to a source.
```

Every material finding carries one evidence label:

| Label | Meaning |
|---|---|
| ![Observed](https://img.shields.io/badge/Observed-2E7D32?style=flat-square) | Shown directly by the supplied copy, screenshot, markup, code, design file, or tokens |
| ![Measured](https://img.shields.io/badge/Measured-007FA8?style=flat-square) | Produced by a deterministic test or calculation |
| ![Inferred](https://img.shields.io/badge/Inferred-B26A00?style=flat-square) | Supported by the evidence, but not shown directly |
| ![Unknown](https://img.shields.io/badge/Unknown-6E7781?style=flat-square) | The supplied material cannot answer it |

When something cannot be checked, the report says so. More requests and data
examples are in [`examples/`](examples/README.md).

## Install options

<details>
<summary><b>Client adapters</b></summary>

<br>

Client-specific notes are in the [Codex](adapters/codex/README.md),
[Claude Code](adapters/claude-code/README.md), and
[generic](adapters/generic/README.md) adapters. For clients without native skill
discovery, see the [manual integration example](examples/manual-agent-integration.md).

</details>

<details>
<summary><b>Install from a clone</b></summary>

<br>

Use the bundled installer to install from a clone or into a specific folder.
Remove `--dry-run` to write files. It does not overwrite existing skills unless
you pass `--force`.

```bash
python scripts/install.py --client codex --scope repo --mode copy --dry-run
python scripts/install.py --client claude-code --scope repo --mode copy --dry-run
python scripts/install.py --client generic --target /path/to/skills --mode copy --dry-run
```

</details>

## Package layout

<details>
<summary><b>Inside each skill</b></summary>

<br>

```text
skill-name/
├── SKILL.md      # instructions
├── references/   # material loaded when needed
├── assets/       # schemas and templates
├── scripts/      # optional repeatable checks
└── evals/        # trigger and output fixtures
```

- `SKILL.md` files use only open Agent Skills frontmatter fields.
- Judgment lives in Markdown. Repeatable checks, such as required fields and
  file structure, are optional Python 3.9+ scripts that use only the standard
  library, run non-interactively, and make no network requests.
- Trigger fixtures cover English, Korean, and Japanese, including near-miss
  negatives, and [evals/](evals/README.md) holds full-catalog routing cases and
  a run-record format. They check fixture coverage, not real activation rates
  in a client; no client runs are recorded yet.

</details>

## Development

```bash
make check
```

This runs `python scripts/validate_repo.py` and
`python -m unittest discover -s tests -v`. Without `make`, run those two
commands directly; use `python3` or `py -3` if that is your Python 3.9+
launcher. CI runs the same checks on Ubuntu and Windows with Python 3.9 and
3.12. See [CONTRIBUTING.md](CONTRIBUTING.md) before adding a skill.

## Documentation

| Document | Contents |
|---|---|
| [Architecture](docs/architecture.md) | Composition, data contracts, and portability boundaries |
| [Integration](docs/integration.md) | Client setup and invocation strategy |
| [Name migration](docs/skill-name-migration.md) | Old-to-new names and safe installation updates |
| [Evaluation](docs/evaluation.md) | Trigger measurement, output comparison, and release gates |
| [Design foundations](docs/design-foundations.md) | Product and design principles used by the skills |
| [Source notes](docs/source-notes.md) | Provenance and the use of outside guidance |
| [Changelog](CHANGELOG.md) | Release history |

## License

[MIT](LICENSE)
