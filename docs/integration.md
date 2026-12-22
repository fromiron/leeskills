# Integration

## skills CLI

The repository is directly installable with the open `skills` CLI because its
packages live under the standard `skills/<name>/SKILL.md` layout:

```bash
npx skills add fromiron/leeskills
```

Inspect the catalog without installing, or select one skill:

```bash
npx skills add fromiron/leeskills --list
npx skills add fromiron/leeskills --skill design-workflow
```

The CLI handles agent detection, installation scope, and skill selection. The
bundled Python installer remains available for offline clones and explicit
destination control.

`design-workflow` supports three availability levels for each focused step:
invoke the installed skill, read its sibling package at
`../<skill-name>/SKILL.md` relative to the workflow package, or run the limited
contract in its composition map. A workflow-only install uses the limited level:
it reports which focused skills were missing and does not produce scores,
verdicts, release decisions, or rendered token pages. Resolve sibling packages
from the installed skill directory, not the user's working directory.

For an existing installation, use the
[skill name migration guide](skill-name-migration.md) before switching names.
The bundled installer does not remove old-name directories or merge local edits.

## Generic Agent Skills client

Register each directory under `skills/` with a client that supports the open
Agent Skills format. The client should initially expose only each skill's
`name`, `description`, and path, then load `SKILL.md` on activation.

For clients without native discovery, `manifest.json` provides an index.

Installing every package does not mean loading every instruction body.
The [Agent Skills specification](https://agentskills.io/specification) describes
progressive disclosure: names and descriptions support discovery; selected
instructions and resources are loaded as needed. Measure the actual target
client's loading and activation behavior before changing installation defaults
to reduce context cost.

## Manual system-prompt integration

A simple implementation can enumerate skills like this:

```xml
<available_skills>
  <skill>
    <name>verify-content</name>
    <description>...</description>
    <path>/absolute/path/skills/verify-content/SKILL.md</path>
  </skill>
</available_skills>
```

On a match:

1. read the selected `SKILL.md`;
2. follow the workflow;
3. read referenced files only when their trigger condition applies;
4. run optional scripts only with explicit, scoped file paths;
5. preserve evidence labels in the final output.

## OpenAI Codex

Repository-scoped skills belong under:

```text
<repo>/.agents/skills/
```

User-scoped skills belong under:

```text
~/.agents/skills/
```

Use the installer or copy the individual skill directories. See
`adapters/codex/README.md`.

## Claude Code

Repository-scoped skills belong under:

```text
<repo>/.claude/skills/
```

User-scoped skills belong under:

```text
~/.claude/skills/
```

Use the installer or copy the individual skill directories. See
`adapters/claude-code/README.md`.

## Invocation strategy

The orchestrator is useful for broad requests such as:

- audit this landing page for generic AI design;
- simplify this portfolio without losing necessary information;
- review this generated UI and remove unsupported content;
- define a minimal, accessible structure from these source materials.

A user can keep invoking `design-workflow` even for a narrow request.
Make the focused packages available alongside it for full functionality.
If the client chooses skills automatically, a focused skill can handle
that same request directly. Load each selected package on demand and
preserve the distinction between explicit and automatic invocation.

## Multilingual content

The instructions are written in English for broad client compatibility.
Outputs should preserve the language of the user's artifact unless the user
requests translation. Phrase watchlists include English, Korean, and Japanese,
but matches are warnings rather than automatic failures.
