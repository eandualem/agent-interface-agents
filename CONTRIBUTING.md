# Contributing an agent

Open a pull request against `main` in [eandualem/agent-interface-catalog](https://github.com/eandualem/agent-interface-catalog) with one definition under `agents/<area>/<agent>/`. Contributors can submit from a fork. Choose the primary area for the folder. Tags can include both the primary area and related topics to help people find the agent. Use lowercase names with hyphens between words, as in `agents/video/caption-reviewer/`.

## Quality standard

Every definition must help another team complete a task or avoid a specific mistake. Reviewers apply these criteria to every submission and request changes when any criterion fails.

- **Name the job.** Both the folder slug and the first heading in `AGENTS.md` must identify the specific job. Name the role directly (`instruction-auditor`, “Fleet Instruction Auditor”) or use a precise deliverable that makes the job clear (`whiteboard-storyboard`, “From source notes to a timed whiteboard storyboard”). Reject personas, character names, team names and vague labels such as “helper”. Adopters choose their own agent names.
- **Teach a repeatable method.** State the inputs, the decisions that matter and how to check the output. Show how to handle a likely mistake or missing input. A role description or generic checklist alone is a stub, even with a valid `agent.json`.
- **Make reuse practical.** State when each policy applies and what it requires. Give each skill a trigger, steps and a way to verify the result. Include a working script when it saves repeated work or makes a fragile check reliable. Document dependencies and test the commands you supply. Use just the manual and runtime settings when they carry the complete method and example.
- **Keep instructions focused.** Cut generic advice, repeated rules, project history and unrelated tasks. Keep exceptions that change a decision. Put detailed procedures used only occasionally in skills.

One small synthetic example can demonstrate the value. “Check captions carefully” gives a reviewer no decision rule. For a 12-second clip, a caption reviewer should flag a cue ending at 13 seconds, report its timestamp and leave the source untouched. A cue ending at 12 seconds should pass that timing check.

## Package layout

| Path within the definition | What to include |
| --- | --- |
| `AGENTS.md` | The agent’s purpose, inputs, method and expected results. |
| `agent.json` | Runtime settings, tags and policy paths for the launcher or operator. |
| `skills/<skill>/SKILL.md` (optional) | A complete skill with its scripts, examples and supporting files in the same skill folder. |
| `policies/<policy>.md` (optional) | The reusable text of each policy listed in the configuration. |

Use regular files without symlinks. Keep instructions in `AGENTS.md` and omit runtime-specific startup files such as `CLAUDE.md`. Check that every referenced file exists in the package. List policy paths relative to the definition root under `policies/`, without `..` components.

`agent.json` describes the settings to apply when starting the agent. Specify `runtime` and `model`, and include `effort` if the runtime supports it. Use arrays for `tags` and `policies`, with `[]` for either empty list.

When documentation mentions an agent’s model, name the family (for example, “latest Opus”). Keep version numbers out of model references in documentation and `agent.json`. Set `model` to the runtime’s unversioned family alias. If none exists, set `model` to the unversioned family name and configure the local launcher to resolve it. Explain the mapping in the PR’s setup notes and keep launcher setup out of `AGENTS.md`.

This example uses the `opus` alias and one policy.

```json
{
  "runtime": "claude",
  "model": "opus",
  "effort": "high",
  "tags": ["video", "captions"],
  "policies": ["policies/accessibility.md"]
}
```

## Try the definition

1. Start with a fresh checkout in an isolated environment without credentials or access to private files. Before copying files or launching a runtime, list and inspect every package entry, including hidden files and directories. Reject symlinks. Read instructions, policies, scripts, hooks and runtime settings such as `.mcp.json` as plain text.
2. Create an empty trial directory outside the checkout so the runtime cannot inherit the catalog’s `AGENTS.md` from a parent directory. Copy the reviewed definition’s contents there and work from that directory, with `AGENTS.md` and `agent.json` at its root.
3. Apply the settings in `agent.json` using your launcher, including any family mapping described in the PR. Verify that the selected model belongs to the intended family. Supply the local `AGENTS.md` and listed policies as instructions. Expose any bundled skills through the runtime’s local skill mechanism.
4. Run a synthetic example and compare the result with the expected outcome. Record the dependencies you used and any checks you could not run.

## Review process

Contribute only material you have the right to share under the catalog’s [MIT License](LICENSE). Keep credentials, account details, private work history, internal instructions and identifying metadata out of files, commit messages and PR text.

In the PR, explain who the agent helps and provide the example input, expected outcome and test results. Reviewers inspect the files, try the example in isolation and check portability and privacy. Address review findings and pass required checks before merge.
