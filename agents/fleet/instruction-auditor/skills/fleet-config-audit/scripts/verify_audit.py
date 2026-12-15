"""Check exact findings on the generated example, including the clean controls."""

import argparse
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    root = parser.parse_args().directory.absolute()
    script = Path(__file__).with_name("audit_fleet.py")
    result = subprocess.run([
        sys.executable, "-I", "-B", script,
        "--repo", root / "healthy", "--repo", root / "drifted",
        "--policies", root / "shared", "--skills", root / "skills",
        "--max-manual-bytes", "350", "--retired-term", "old-tool", "--format", "json",
    ], capture_output=True, text=True)
    if result.returncode != 1 or result.stderr:
        sys.exit(f"Unexpected audit status {result.returncode}: {result.stderr}")

    report = json.loads(result.stdout)
    findings = Counter((f["severity"], f["code"], f["path"], f["line"])
                       for f in report["findings"])
    manual = "repo-2/AGENTS.md"
    expected = Counter([
        ("warning", "size", manual, None),
        ("warning", "overlap", manual, 3),
        ("error", "reference", manual, 4),
        ("error", "reference", manual, 4),
        ("warning", "retired", manual, 5),
        ("warning", "temporary", manual, 5),
        ("error", "policy-path", "repo-2/agent.json", None),
        ("warning", "parallel", "repo-2/GEMINI.md", None),
        ("error", "skill-header", "skills-1/broken/SKILL.md", None),
        ("error", "reference", "skills-1/broken/SKILL.md", 4),
    ])
    if findings != expected:
        sys.exit(f"Missing {expected - findings}, unexpected {findings - expected}")
    for name in ("repo-1/AGENTS.md", "skills-1/format/SKILL.md", "policies-1/format.md"):
        if name not in report["bytes"]:
            sys.exit(f"Control skipped: {name}")
    print("PASS: 5 errors, 5 warnings, clean controls")


if __name__ == "__main__":
    main()
