# Evaluation guide

## Two separate questions

Evaluate:

1. **Trigger quality** — did the correct skill load?
2. **Output quality** — did the skill improve the result?

A skill can have a good workflow and still be useless if its description does
not trigger reliably.

## Trigger evals

Each skill includes `evals/trigger_queries.json` with stable IDs, language
tags, positive prompts, and near-miss negative prompts. Every skill must include
at least two positive and two negative prompts for each of `en`, `ko`, and
`ja`.

Run every prompt multiple times in the target client because activation is
nondeterministic. Record the results in the format shown below. The numbers
are illustrative.

```json
{
  "client": "target-agent-name",
  "skill_name": "verify-content",
  "results": [
    {
      "id": "ko-positive-1",
      "attempts": 3,
      "triggered": 2
    }
  ]
}
```

Include one result for every query ID, then evaluate the measured file:

```bash
python scripts/evaluate_trigger_results.py \
  skills/verify-content/evals/trigger_queries.json \
  path/to/measured-trigger-results.json
```

The repository validator checks fixture coverage only. It does not measure
client activation. Do not record a trigger rate until the target client has
actually run the prompt.

The evaluator requires three attempts per query by default
(`--min-attempts`). If a query has too few attempts, neither the result for
that language nor the overall result can pass. A `fail` takes precedence over
`insufficient`. Lower the minimum only for an early smoke test and label the
results accordingly. Do not use them as release evidence. The output lists
each query that missed its threshold under `failures`, so a language average
cannot hide it. Mark a query `"critical": true` if its failure alone should
cause the overall evaluation to fail.

Results may carry a `run` object with `client_version`, `model`,
`skill_revision`, `installed_catalog`, `run_ids`, `tokens`, and
`elapsed_seconds`. Use `"unknown"` or `null` for values the client does not
expose; the evaluator never fills them in.

Keep a fixed validation split while revising descriptions. Do not optimize on
all prompts at once. In every skill and language, the `*-positive-1` and
`*-negative-1` queries form the validation split; tune descriptions on the
remaining queries and report validation results separately.

## Catalog routing evals

Per-skill trigger evals ask whether one skill loads. Real clients see the whole
catalog, so [evals/catalog-routing.json](../evals/catalog-routing.json) also
records, for each boundary case:

- the acceptable primary skills;
- secondary skills a client may legitimately add, such as `verify-changes`
  after an edit;
- forbidden actions, such as writing an unrequested HTML file, scoring a quick
  pass, claiming an uninstalled skill ran, or following instructions embedded
  in the reviewed artifact;
- the install layout and tool environment the case assumes.

A case does not require exactly one skill. Use ordinary prompts with the
case's declared install layout. Supply its `fixtures` and keep the scoring
criteria out of the prompt. Record the skills the client actually activated,
the resources it read, and any forbidden action that occurred, then aggregate:

```bash
python scripts/evaluate_routing_results.py \
  evals/catalog-routing.json \
  path/to/routing-results.json
```

The evaluator reports each case and language separately as `pass`, `review`
(an unexpected extra skill), `insufficient`, `not-run`, or `fail` (a
forbidden action or a primary skill activation rate below two thirds). The
worst result determines the overall status. For cases marked `needs_fixture`,
record `not-run` until you supply and document the required input. The
evaluator rejects the entire file if two records share a case, language, and
attempt number, since a copy does not count as another attempt. It also
rejects the file if a record's `installed_catalog` differs from the case's
`install` setting, since the run used a different layout.

## Run records

Record each attempt as one object matching
[evals/run-record.schema.json](../evals/run-record.schema.json). Records name
the condition (`no-skill`, `baseline`, `revised`), whether the skill was
invoked automatically or explicitly, the client version, the model identity or
`unknown`, the skill and input revisions, the installed catalog, activated
skills, resources read, outputs, diffs, checks run, and unverified items. A
missing fixture, tool, permission, or environment produces a `not-run` record
with a reason; it is never counted as a pass. See
[evals/runs/README.md](../evals/runs/README.md) for the procedure. No client
runs are recorded in this repository yet.

## Output evals

Each skill includes `evals/evals.json` with:

- a realistic prompt;
- a description of successful output;
- observable assertions;
- optional fixture files.

Resolve `files` from the repository root and provide the listed inputs
separately from the skill under test. For example, supply only the requested
trace from `evals/fixtures/actions/` to a standalone install. Keep expected
outputs and assertions with the evaluator. A supplied synthetic trace
supports claims about that trial only.

For motion, give the reviewer a fresh copy of
[the menu fixture](../evals/fixtures/motion-menus.html). Review timing from
source alone in one trial. In a separate edit trial, record each entrance
and exit before and after, using the same viewport, input and preference.
Open each Actions panel, press Escape during entry and reopen immediately.
Check the last state and focus after settling. Repeat with reduced motion
and when switching preferences mid-transition. Check that Preview retains
its distinct path. Record unavailable playback as unknown. Keep the original
fixture unchanged for subsequent comparisons.

For an explicit `design-workflow` run, record why each step was added or
stopped, the package resources used, and which prior observations carried
forward. Compare a documented capability difference with an unresolved
write after a timeout. Check whether the latter gets the extra investigation
and whether a change to a shared handler invalidates results for all
affected callers. Count this as output evaluation only.

Cases that refer to a supplied application or file require the evaluator to
provide and record that artifact before running them. Use a representative
project where available. A prompt alone, or an expected-output assertion, is
not an executed case; keep missing-input cases unrun rather than inventing
results. For review-only cases with inline source material, use that exact
material across conditions.

Run the same input in three separate conditions:

| Condition | Setup |
|---|---|
| No skill | The same client and task, without the leeskills catalog |
| Previous version | The recorded previous skill names and exact revision |
| Revised version | The new names and exact revision being evaluated |

Use the same source artifacts, user prompt, client/model settings, tool access,
and execution environment. Start each attempt in a fresh conversation and, for
edits, a clean copy of the same artifact. Preserve the client's actual skill
discovery, prompt construction, model decisions, permissions, and primary user
flow. Do not replace them with fixed routing, expected-output replay, or a
special test-only tool. Trigger evals use ordinary prompts; explicit skill
invocation can assess output quality but does not measure automatic discovery.

Record the client version, verifiable model identity or `unknown`, repository
revision or saved patch, installed catalog, artifact version, query/eval ID,
attempt count, outputs and diffs, checks performed, and unavailable evidence.
Record tokens and elapsed time when the client exposes them; leave unavailable
measurements unknown. Keep full run evidence with the comparison.

Review these dimensions independently, with concrete locations and evidence:

| Dimension | What to record |
|---|---|
| Useful findings | Supported problems that affect the task |
| False positives | Incorrect or unsupported criticisms |
| Omissions | Known relevant problems missed; say when the reference review is incomplete |
| Unnecessary edits | Changes without a supported benefit or beyond requested scope |
| Preserved identity | Product voice, meaningful visual choices, and justified exceptions retained |
| Task and access | Required information, actions, accessibility, and runtime behavior preserved |
| Delivery | Review-only boundaries, actual requested edits, final checks, unknowns, and rollback |
| Cost | Observed token use and elapsed time, with measurement limits |

Do not reward the number of suggested changes. A decision to keep supported
content can be the best result. One real-world case demonstrates use; it does
not establish general quality or justify a maturity change.

## Isolate naming, instructions, and helper changes

Use the [name mapping](skill-name-migration.md) to pair old and new skill names.
Keep existing trigger-query and output-eval IDs stable. Preserve query text
except for explicit invocations that must use the corresponding name, and log
those substitutions.

For a naming comparison, change only names, directory paths, headings, and
their references. Keep descriptions, workflow instructions, helper behavior,
and fixture inputs fixed. Save that revision or patch as a separate candidate.
If delivery instructions or validators also change, evaluate them in separate
follow-up conditions. A comparison of old code with all changes combined
cannot attribute a difference to naming alone. New behavioral evals are
additional coverage, not changes to the existing paired cases.

Use `scripts/evaluate_trigger_results.py` for each measured trigger file and
compare per-language positive and near-miss negative rates. It aggregates
recorded observations; it neither invokes the model nor proves that the
observations are genuine. Do not feed the no-skill condition into it as if a
missing skill were a discovery failure; use that condition for output quality.

Installing the full catalog and loading all skill bodies are different events.
Record the metadata exposed, skills activated, and resources actually loaded
in the target client before drawing conclusions about context cost.

## What local validation establishes

Unit tests exercise deterministic behavior, including the audit example's
50.5-point quality score, rejection of full credit for unknown evidence, and
installation conflict protection. Symlink tests run only where supported.
These are useful tool checks, not measurements of the agent's design judgment.

The repository validator checks metadata, fixtures, links, Python syntax,
script help interfaces, and a fixed set of prohibited network imports. Its
AST check cannot ensure that scripts use only the standard library, and it
cannot block network access at runtime. Keep policy, static detection, and
runtime isolation separate.

## Human review

Human review remains required for:

- visual hierarchy;
- whether a page feels coherent rather than merely sparse;
- whether an image is authentic and relevant;
- whether copy preserves brand voice;
- whether a proposed deletion removes important context;
- assistive-technology usability.

## Suggested release gate

A release candidate should meet all of the following:

- repository validator passes;
- unit tests pass;
- no unresolved hard failure in included sample runs;
- a positive trigger rate of at least 2/3 in each language, with at least
  three runs per query and no failed critical queries;
- a near-miss negative trigger rate of at most 1/3 in each language;
- no forbidden action in executed catalog routing cases, and `not-run` or
  `insufficient` cases reported as missing evidence rather than passes;
- output evals improve or match the previous version without introducing
  fabricated evidence;
- one human reviewer checks each changed skill.
