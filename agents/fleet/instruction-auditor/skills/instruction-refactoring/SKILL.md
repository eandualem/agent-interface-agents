---
name: instruction-refactoring
description: Move procedures out of startup instructions and check a policy migration. Use before consolidating manuals, replacing policies or retiring an instruction.
---

# Instruction refactoring

## Preserve the decision behind each rule

1. List each affected role, the event that triggers the rule, its action, exceptions and a task that would fail if it disappeared. Capture a baseline outcome for that task.
2. Choose the narrowest layer that reaches everyone who needs the rule. Split a long workflow into a short trigger in the manual and steps in a skill. Keep a mandatory stop condition visible before the trigger. Give a runtime workaround a version, an observed symptom and a retest condition.
3. Draft the change in a candidate snapshot. Map every old obligation to its new text and scope or give a concrete reason for retirement. Keep intentional local differences visible.
4. Run the [migration checker](scripts/check_cutover.py). Inspect the remaining references, including aliases, and compare meaning by hand. A matching line can occur in an example or apply to the wrong audience.
5. Test each affected role in a fresh session with the candidate. Compare a normal task and an exception with the baseline. If either fails, keep the old rule and record the gap. Retire it only after the maintainer approves and a rollback revision is available.

For example, replace a repeated export checklist with “Before sending any report, use the reconciliation skill. Stop if totals differ.” Put the row-count procedure and sample calculations in the skill. Test both matching and mismatched totals. Verify that the second case still stops delivery.

## Manifest format

Use Python 3.9 or newer with the standard library. Keep all inputs in one stable snapshot. Paths are relative to the manifest directory. Use regular files without symlinks or parent traversal.

The source format is deliberately narrow. Use one distinct directive per line, introduced by a bullet or a number followed by a period. Blank lines and level-one headings are allowed. For longer policies, first prepare and review a complete list that preserves every condition, exception and scope. Include short rules too.

Given `old.md` with these two lines,

```text
- Check totals.
- Send a daily copy.
```

an updated `new.md` containing `- Compare row totals.` and a project `AGENTS.md` that points to `new.md`, save this as `cutover.json` beside those three files. Include the manuals and policies that could still point to the old file in `check_orphan_refs_in`. Replacement files are also scanned.

```json
{
  "retiring_policy": "old.md",
  "obligations": [
    {
      "source": "Check totals.",
      "disposition": "migrated",
      "target_file": "new.md",
      "target_line": "- Compare row totals.",
      "target_scopes": ["analyst"]
    },
    {
      "source": "Send a daily copy.",
      "disposition": "retired",
      "rationale": "The scheduler now sends a daily copy to the same recipients."
    }
  ],
  "check_orphan_refs_in": ["AGENTS.md"]
}
```

Run from the definition root with the manifest path adjusted to the snapshot.

```sh
python3 -I -B skills/instruction-refactoring/scripts/check_cutover.py --manifest snapshot/cutover.json
```

Each source item must match exactly once without its list marker. The replacement must contain the complete target line, including its marker. A pass checks the recorded mapping, presence of scopes or reasons and old filename mentions in selected files. When moving a file without renaming it, link to the replacement relative to each document that mentions it. Review ambiguous bare names and aliases by hand. It leaves equivalent meaning, actual scope and approval to the reviewer. Exit status 0 means the checks passed, 1 means gaps and 2 means invalid or unreadable input.

## Synthetic example

```sh
python3 -I -B skills/instruction-refactoring/scripts/check_cutover.py --self-test
```

Expect `PASS: clean migration and four planted failures` and exit 0. The negative case drops a directive, truncates a target line, omits a rationale and leaves a reference to the old file.
