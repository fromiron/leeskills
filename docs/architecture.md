# Architecture

## Goals

The repository is organized around small, composable skills rather than one
large style guide. Each focused skill answers one kind of question and passes
structured results to the next skill when needed.

Users can enter through `design-workflow` for any scope or call one of the
twelve focused skills directly. The workflow selects the smallest useful set
as evidence arrives. It can invoke an installed skill, read its package or
use a limited summary if neither is available. When installed on its own,
`design-workflow` cannot provide the other packages’ full procedures,
scoring, validators or renderers. It reports which steps ran at each level.

## Composition

Identify the requested outcome and the first unanswered question. Load the
relevant package only when needed. After each result, stop that branch if
the question is settled or the evidence is unavailable. Otherwise select
the owner of the remaining in-scope question. Do not route back to the same
question without new evidence. This is guidance for the agent, with no
additional runner, intermediate skill or mandatory sequence.

For example, `review-components` defines the Save contract. If the problem
is different results from the header and sidebar, start directly with
`compare-action-outcomes`. An explicit option may fully explain the difference.
If a lost receipt leaves the number of saved records in doubt, carry the
operation ID and existing trace to `verify-action-recovery`. Keep the
journey graph in `map-flows`. After requested changes, `verify-changes`
can reuse valid post-edit observations for the same conditions.

Keep evidence with its claim, target, revision, inputs, environment, method
and limits. Reuse an observation only where it applies. A change to a shared
handler can invalidate results from several screens at once. Retain
unaffected observations and run independent mandatory checks. A broad
audit can start with `audit-design` and return for a requested comparison.

Review-only requests leave artifact files unchanged. If verification or a
comparison leads to another requested edit, repeat affected checks against the
updated artifact before concluding.

## Delivery contract

Each skill carries this convention in its own `SKILL.md` so selective installs
remain self-contained:

| Request | Deliverable |
|---|---|
| Review only | Issue location, evidence, smallest fix, and verification method |
| Edits requested | Those findings plus the actual diff or changed-file paths |
| Changes applied | Checks actually run and outcomes, unverified items, and rollback |

The order is diagnosis, change plan, authorized patch, then final
verification. No additional implementation skill or browser/model
orchestration CLI is required. Use the client's existing editing and
execution capabilities within the requested scope. Mark product behavior as
`unknown` when evidence is missing, even if the report passes validation.

## Data contracts

The skills exchange small JSON artifacts where deterministic structure helps:

- `content-inventory.json`
- `structure-decision.json`
- `<name>.flow.json` and `runs/<name>.run.json`
- `component-contract.json` and `interaction-governance.json`
- `visual-budget.json` and `token-proposal.json`
- `motion-inventory.json`
- `accessibility-report.json`
- `verification.json`
- `audit.json`

A shared-action comparison and an action timeline can be concise text.
For large supplied inventories, `compare-action-outcomes` optionally groups
resolved call sites by definition and action. Its output counts known IDs
and separates unresolved rows. It cannot establish runtime equivalence.

JSON schemas are bundled as assets. For timing work, a compact table can
link proposed tokens and applied changes to existing motion pattern IDs.
Inventory decisions describe the patterns. Verify changes to normal playback
with `motion-playback` and the reduced alternative with `reduced-motion`.
Each needs its own runtime evidence.

## Project knowledge

Most handoffs live for one session. The flow map is the exception: it may be
kept in the project so the next session reads how a journey works instead of
rediscovering it. Three rules keep that knowledge trustworthy:

- **Design and product stay separate.** Each transition records an intent
  (`approved`, `proposed`, or `none`) apart from its evidence, and the
  analysis runs once on the design and once on the transitions that have
  evidence.
- **Verification is earned, not written.** A map may say `observed`,
  `inferred`, or `unknown`. `measured` exists only in a run file that records
  the action, the conditions, and what was seen, so a path is verified by
  executing it.
- **Evidence carries its revision.** Runs are append-only and name the
  product revision, input method, and viewport, so a later session can tell
  what is stale and compare like with like.

Files are written only on request; a review leaves the project unchanged.

## Progressive disclosure

Every `SKILL.md` contains only the core workflow and tells the agent when to
load a reference or template. This reduces context use and avoids forcing
irrelevant details into every run.

For each optional procedure, `SKILL.md` links to a reference and states when
to read it. Examples include building a token proposal in `review-visuals`
and reviewing interaction governance and the design system lifecycle in
`review-components`. Each `SKILL.md` retains the safety rules, hard gates and
delivery contract so they apply even in a standalone installation. Measure
the resources a client actually loads before claiming any reduction in
context use.

## Portability boundary

Core skills use only fields from the open Agent Skills specification:

- `name`
- `description`
- `license`
- `compatibility`
- `metadata`

Vendor-specific installation paths and optional metadata live under
`adapters/`. Core behavior does not depend on slash commands, subagents,
dynamic shell injection, or pre-approved tools.

## Deterministic helpers

Scripts are included only where mechanical validation is more reliable than
language-model judgment. They:

- accept all input through flags or files;
- provide `--help`;
- return structured JSON when useful;
- exit non-zero on invalid input;
- avoid interactive prompts;
- use no network;
- use no third-party packages.

The agent remains responsible for contextual judgments such as whether a
visual hierarchy is clear or a sentence is sufficiently specific.

Repository validation statically rejects a specified set of network-related
imports. It is not an allowlist of all standard-library modules, does not
detect every possible network access, and does not sandbox execution. The
standard-library and no-network requirements remain authoring rules; the
static check detects only some violations. Unit tests also exercise actual
helper behavior, including scoring, invalid-input rejection, and installation
conflicts. Neither check measures how well an agent makes design decisions.
