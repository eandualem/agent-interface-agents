# Contributing an agent

Open a pull request against `main` in [eandualem/agent-interface-catalog](https://github.com/eandualem/agent-interface-catalog) with one definition under `agents/<area>/<agent>/`. Contributors can submit from a fork. Choose the primary area for the folder. Tags can include both the primary area and related topics to help people find the agent. Use lowercase names with hyphens between words, as in `agents/video/caption-reviewer/`.

## Package layout

| Path within the definition | What to include |
| --- | --- |
| `AGENTS.md` | The agent’s purpose, inputs, method and expected results. |
| `agent.json` | Runtime settings, tags and policy paths for the launcher or operator. |
| `skills/<skill>/SKILL.md` (optional) | A complete skill with its scripts, examples and supporting files in the same skill folder. |
| `policies/<policy>.md` (optional) | The reusable text of each policy listed in the configuration. |

Use regular files without symlinks. Keep instructions in `AGENTS.md` and omit runtime-specific startup files such as `CLAUDE.md`. Check that every referenced file exists in the package. List policy paths relative to the definition root under `policies/`, without `..` components.

`agent.json` describes the settings to apply when starting the agent. Specify `runtime` and `model`, and include `effort` if the runtime supports it. Use arrays for `tags` and `policies`, with `[]` for either empty list. This example includes one policy.

```json
{
  "runtime": "claude",
  "model": "claude-opus-5-5",
  "effort": "high",
  "tags": ["video", "captions"],
  "policies": ["policies/accessibility.md"]
}
```

## Try the definition

1. Start with a fresh checkout in an isolated environment without credentials or access to private files. Before copying files or launching a runtime, list and inspect every package entry, including hidden files and directories. Reject symlinks. Read instructions, policies, scripts, hooks and runtime settings such as `.mcp.json` as plain text.
2. Create an empty trial directory outside the checkout so the runtime cannot inherit the catalog’s `AGENTS.md` from a parent directory. Copy the reviewed definition’s contents there and work from that directory, with `AGENTS.md` and `agent.json` at its root.
3. Apply the settings in `agent.json` using your launcher. Supply the local `AGENTS.md` and listed policies as instructions. Expose any bundled skills through the runtime’s local skill mechanism.
4. Run a synthetic example and compare the result with the expected outcome. Record the dependencies you used and any checks you could not run.

## Review process

Contribute only material you have the right to share under the catalog’s [MIT License](LICENSE). Keep credentials, account details, private work history, internal instructions and identifying metadata out of files, commit messages and PR text.

In the PR, explain who the agent helps and provide the example input, expected outcome and test results. Reviewers inspect the files, try the example in isolation and check portability and privacy. Address review findings and pass required checks before merge.
