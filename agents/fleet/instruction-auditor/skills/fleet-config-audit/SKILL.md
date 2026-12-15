---
name: fleet-config-audit
description: Check project manuals, catalog configuration, shared policies and skills for drift. Use when reviewing instruction changes or comparing several agents.
---

# Fleet configuration audit

Use Python 3.9 or newer with the standard library. Run the [auditor](scripts/audit_fleet.py) from the definition root on stable, reviewed snapshots. Supply one `--repo` per project or unpacked agent. Repeat `--skills` or `--policies` to include multiple directories. Only the supplied directories are checked. All supplied policies are compared with all selected manuals, so run separate audits for unrelated groups. Absolute roots appear as numbered aliases such as `repo-1` in argument order. Use distinct paths. The command writes its report to standard output.

```sh
python3 -I -B skills/fleet-config-audit/scripts/audit_fleet.py \
  --repo reports --repo billing --policies shared/policies --skills shared/skills \
  --retired-term old-tool --format json
```

Use `--format text` for a readable report. Exit status 0 means no finding meets the threshold, 1 means findings reached it and 2 means invalid input or a directory selection failure. An unreadable or undecodable document generates an error and a coverage gap while other documents are still checked. The default threshold is error. Use `--fail-on warning` to include review suggestions. Resolve any input failure before comparing totals.

## Interpret the evidence

| Findings | Scope and follow-up |
| --- | --- |
| `manual`, `parallel` | Inspect root manuals and the presence of CLAUDE.md, GEMINI.md or .cursorrules. Compare parallel files and test actual loading before consolidating. Review nested or archived manuals separately. |
| `config`, `policy-path` | If agent.json exists, check JSON syntax, runtime and model strings, tags and policies arrays, duplicate entries and local policy files. Confirm model availability and policy delivery separately. |
| `reference` | Check simple Markdown links to files and directories, plus inline commands starting with python, python3, bash, sh or node and a script path ending in .py, .sh, .js or .mjs. Simple -I, -B and -u flags are supported. Use paths relative to the document directory. Parent traversal and linked files are flagged. Manually review anchors, fenced commands, complex Markdown and shell syntax. |
| `skill-header` | For each visible child directory check SKILL.md for a body and simple single-line name and description fields between delimiters. Review advanced YAML manually. |
| `overlap` | Compare each manual with the immediate Markdown files in the policy directory. A policy line of six or more words matches when it appears verbatim within a manual line after removing list markers and normalizing whitespace. Check paraphrases, opposing rules and scope by hand. Lines starting with `Local variation:` skip this comparison. |
| `size`, `temporary`, `retired` | Review manuals over 10 KiB, policies over 4 KiB and skills over 12 KiB. Check for weekly plans, current focus statements, dated amendments and supplied terms at word boundaries. Prose checks skip headings and fenced code. An unclosed fence generates a warning. |

A repeated rule can be intentional. Trace one example through the project and shared instructions. If the effective requirements differ, record the decision the maintainer needs to make. Keep the finding open until the scope is clear.

## Check runtime loading

In a disposable workspace, compare a blank control with a manual that requests a unique suffix on every answer. Start fresh sessions with file tools disabled and ask the same arithmetic question. Record the client version, replies and any available startup trace. A marker is behavioral evidence. A missing marker can also mean the client loaded a rule that the model ignored. Repeat with competing manuals only when testing precedence.

## Synthetic example

Run the [fixture builder](scripts/build_fixture.py) and [verifier](scripts/verify_audit.py) from the definition root. The builder requires a new path. The verifier checks the exact findings and confirms the healthy controls were inspected.

```sh
trial=$(mktemp -d "${TMPDIR:-/tmp}/fleet.XXXXXX") || exit 1
scripts=skills/fleet-config-audit/scripts
python3 -I -B "$scripts/build_fixture.py" "$trial/fleet"
python3 -I -B "$scripts/verify_audit.py" "$trial/fleet"
```

Expect `PASS: 5 errors, 5 warnings, clean controls` and exit 0. To inspect the underlying report, run the following command. It deliberately exits 1.

```sh
python3 -I -B "$scripts/audit_fleet.py" \
  --repo "$trial/fleet/healthy" --repo "$trial/fleet/drifted" \
  --policies "$trial/fleet/shared" --skills "$trial/fleet/skills" \
  --retired-term old-tool --max-manual-bytes 350
```

The drifted project references a missing policy, a missing script and a missing guide. The broken skill has inconsistent metadata and a broken link. Review the repeated rule, oversized manual, temporary wording, retired tool and parallel manual. The healthy project and format skill should have no findings.
