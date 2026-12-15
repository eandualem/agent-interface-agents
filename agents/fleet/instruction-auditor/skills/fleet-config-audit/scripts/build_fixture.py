"""Create an isolated example in a new directory. Existing paths are refused."""

import argparse
import json
from pathlib import Path


def build(root):
    root.mkdir()
    rule = "Check sample exports against the schema before delivery."
    config = dict(runtime="demo", model="sample", policies=["policies/format.md"], tags=["reports"])
    files = {
        "shared/format.md": f"# Export quality\n\n- {rule}\n",
        "healthy/policies/format.md": f"- {rule}\n",
        "healthy/agent.json": json.dumps(config),
        "healthy/AGENTS.md": (
            "# Weekly reports\n\nRun `python3 -I -B scripts/check.py`.\n"
            "Read the [guide](guide.md#format) and [scripts](scripts/).\n"
            f"- Local variation: {rule} Include the date column.\n"
            "Use `python 3.11`. Avoid old-toolkit.\n"
            "```sh\nold-tool --help\n```\n"
        ),
        "healthy/guide.md": "# Format\n",
        "healthy/scripts/check.py": "raise RuntimeError('Example only. Never run audited code.')\n",
        "drifted/agent.json": json.dumps(config),
        "drifted/AGENTS.md": (
            f"# Export\n\n- {rule}\n"
            "Run `python3 -I -B scripts/absent.py` and see the [guide](missing.md).\n"
            "Use old-tool this week.\n" + "Background detail.\n" * 20
        ),
        "drifted/GEMINI.md": "Use a separate checklist.\n",
        "skills/format/SKILL.md": "---\nname: format\ndescription: Check table exports.\n---\nCheck rows.\n",
        "skills/broken/SKILL.md": "---\nname: other\n---\nRead [rules](missing.md).\n",
    }
    for name, text in files.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    try:
        build(parser.parse_args().directory)
    except OSError as exc:
        parser.error(str(exc))
