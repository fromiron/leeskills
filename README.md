<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset=".github/assets/banner-dark.svg">
  <img src=".github/assets/banner-light.svg" width="100%" alt="leeskills: scattered interface fragments pass through a review frame and become an ordered list">
</picture>

<h3>Review the words, design, and motion of an interface.<br>Trace what happens when someone uses it.</h3>

<a href="https://github.com/fromiron/leeskills/actions/workflows/validate.yml"><img alt="Validation status" src="https://github.com/fromiron/leeskills/actions/workflows/validate.yml/badge.svg"></a>
<a href="https://github.com/fromiron/leeskills/releases/tag/v0.11.0"><img alt="Version 0.11.0" src="https://img.shields.io/badge/version-0.11.0-007FA8?style=flat-square"></a>
<img alt="Open Agent Skills format" src="https://img.shields.io/badge/format-Agent_Skills-111111?style=flat-square">
<a href="LICENSE"><img alt="MIT license" src="https://img.shields.io/badge/license-MIT-F4E9D8?style=flat-square"></a>

**English** · [한국어](README.ko.md) · [日本語](README.ja.md)

[Quick start](#quick-start) · [See it in action](#see-it-in-action) · [How it works](#how-it-works) · [Skills](#skills) · [What you get back](#what-you-get-back) · [Install options](#install-options) · [Docs](#documentation)

</div>

<br>

leeskills gives a coding or design agent 13 review skills in English, Korean,
and Japanese. Start with **`design-workflow`** and describe the task. It picks
from 12 focused skills, each of which also works on its own.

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
Use design-workflow to review this landing page. Point out generic copy, unsupported
claims, and design choices that do not help the main task. Keep the product's
actual voice, required actions, and accessibility. Separate observations from
inferences, make the smallest complete fix, and check the main flow again.
```

For a specific task, ask for a focused skill directly. For example, “Use
`review-motion` to match the opening times of these two menus. Keep the
longer transition on the preview panel because it travels farther.”

Use `--list` to inspect the catalog or `--skill` to install a single skill.

```bash
npx skills add fromiron/leeskills --list
npx skills add fromiron/leeskills --skill design-workflow
npx skills add fromiron/leeskills --skill review-motion
npx skills add fromiron/leeskills --skill compare-action-outcomes
npx skills add fromiron/leeskills --skill verify-action-recovery
```

Install the full catalog to give `design-workflow` access to all 12 focused
skills. It can invoke a skill or read its package alongside the workflow.
With only `design-workflow` available, the review is limited. It identifies
missing skills and skipped checks and provides no scores, verdicts, or
rendered token pages.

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

`design-workflow` starts with the question you asked. It adds a step only
when a finding raises a new question within the scope of your request.
The diagram groups the available skills by topic.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset=".github/assets/workflow-en-dark.svg">
  <img src=".github/assets/workflow-en-light.svg" width="100%" alt="design-workflow selects skills by task and adds checks only for new questions in scope. It can use compare-action-outcomes to compare the same action across entry points or verify-action-recovery to trace one operation through a failure. It reuses valid evidence under the same conditions and rechecks affected behavior after edits.">
</picture>

The workflow reuses valid evidence for the same revision and conditions.
A review leaves files unchanged. After requested edits, it rechecks the
affected behavior and reports any checks it could not run.

### One note on screen. How many were saved?

In the [save example](evals/fixtures/actions/paired-save.md), the header and
the drawer open the same form. Both paths end with one new note on screen.

1. [`compare-action-outcomes`](skills/compare-action-outcomes/SKILL.md) compares the two paths. Only the drawer times out and offers a retry.
2. [`verify-action-recovery`](skills/verify-action-recovery/SKILL.md) traces the drawer's save in the service records. The first request created a note before the timeout. The retry created a second one. Here the client should look up the original request before offering to send it again.

### Which animations should share a timing token?

In the [menu example](evals/fixtures/motion-menus.html), both menus travel
8px. One opens at `160ms ease-out`, the other at `320ms linear`.
[`review-motion`](skills/review-motion/SKILL.md) suggests using the same
token for both menus and keeping the longer transition for a preview that
travels 48px. After the edit, close each menu mid-transition and reopen it.
Check the final state and keyboard focus with both normal and reduced motion.

## Skills

| Skill | Output |
|---|---|
| **`design-workflow`**<br>Describe the task once | The focused skills the task needs and one combined result |
| **`audit-design`**<br>Diagnose an existing artifact | Observed problems and a cleanup order, with risk scores on request |
| **`verify-content`**<br>Check which claims the sources support | A source-traced content inventory with gaps left visible |
| **`plan-structure`**<br>Choose content order and navigation | A task-based structure, with rejected options recorded |
| **`map-flows`**<br>Map a journey across screens | A flow map that separates the design from product evidence; routes, recovery, dead ends, and regressions; and, on request, a [rendered map](#see-it-in-action) |
| **`review-components`**<br>Define a reusable UI contract | Anatomy, states, behavior, accessibility, ownership, and design-code parity |
| **`compare-action-outcomes`**<br>Compare the same action at actual call sites | Side-by-side outcomes under matching conditions. Only an explicit difference in capabilities, such as a documented read-only mode, justifies an exception. |
| **`verify-action-recovery`**<br>Trace one operation after a lost reply or a race with cancellation | A timeline of what the user saw, what the service accepted, and what persisted. Attempts and confirmed effects are counted separately. |
| **`review-visuals`**<br>Review visual systems and tokens | A visual budget, checks for responsive layout, typography and nested radii, and an optional [token proposal page](#see-it-in-action) built from analysis or your answers |
| **`edit-copy`**<br>Edit product copy | Specific, supported copy in the product's voice for each locale |
| **`review-motion`**<br>Tune motion and timing | Timing, easing and sequencing by role, with separate checks for interrupted transitions and reduced motion |
| **`check-accessibility`**<br>Check accessibility criterion by criterion | Semantics, keyboard, focus, reflow, contrast, and status checks, with what was not checked |
| **`verify-changes`**<br>Check the finished work | Targeted checks for a narrow change, or the full deletion, growth, reflow, provenance, and primary-task set for a release decision |

`verify-content` checks what the sources support. `edit-copy` decides how to
say it. Keep cards, gradients and motion that support the task or express
product identity while preserving access and control.

<details>
<summary><b>Which skill fits the question?</b></summary>

<br>

| Example request | Start with | Add a check if needed |
|---|---|---|
| Organize this content for a new landing page. | `plan-structure` | `verify-content` if a claim needs a source |
| Find distractions on this page. | `audit-design` | `review-motion` if animation interrupts the task |
| Match the timing of the same menu across screens. | `review-motion` | After edits, check playback with and without reduced motion in `verify-changes`. |
| Find where people get stuck during onboarding. | `map-flows` | `check-accessibility` if a keyboard path is blocked |
| Define the states of this shared dialog. | `review-components` | `review-visuals` if a new state needs color tokens |
| Compare Rename in the header and sidebar. | `compare-action-outcomes` | `review-components` if the read-only option needs clarification |
| Did retrying after a lost reply create two records? | `verify-action-recovery` | Stop once the evidence answers the question. If the count is unclear, report it as unknown. |
| Shorten this button label. | `edit-copy` | After the edit, use `verify-changes` to check the changed label in context. |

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

### Install or update globally for Codex and Claude Code

Run the following commands to make all 13 skills available across projects
and list the installed skills. For one client, keep only its name after
`--agent`. To update an existing installation, [back up local edits](docs/skill-name-migration.md)
and run the same commands again.

```bash
npx skills add fromiron/leeskills --global --agent codex claude-code --skill '*'
npx skills list --global
```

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
