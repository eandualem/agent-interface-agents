"""Read-only checks for explicitly selected instruction roots. Python standard library."""

import argparse
import json
import re
import stat
import sys
from pathlib import Path


def reachable(root, relative, allow_directory=False):
    """Reject links, special files and paths outside the selected snapshot."""
    path = Path(relative)
    if not path.parts:
        return allow_directory and relative in (".", "./")
    if path.anchor or ".." in path.parts:
        return False
    current = root
    try:
        for part in path.parts:
            current = current / part
            mode = current.lstat().st_mode
            if not (stat.S_ISDIR(mode) or stat.S_ISREG(mode)):
                return False
        return (stat.S_ISREG(mode) and not relative.endswith("/")) or (allow_directory and stat.S_ISDIR(mode))
    except (OSError, ValueError):
        return False


def children(root):
    for child in sorted(root.iterdir()):
        if child.name.startswith("."):
            continue
        if child.is_symlink():
            raise ValueError("linked entry in selected directory")
        yield child


def prose(text, path, report):
    fence = None
    for number, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if fence:
            if line.startswith(fence) and not line.strip(fence[0]):
                fence = None
        elif line.startswith(("```", "~~~")):
            fence = re.match(r"[`]+|~+", line)[0]
        elif line and not line.startswith("#"):
            yield number, re.sub(r"^(?:[-*+]|\d+\.)\s+", "", line)
    if fence:
        report("fence", path, "Unclosed code fence may hide instructions", severity="warning")


def references(line):
    for link in re.findall(r"\]\(([^)\s]+)\)", line):
        local = link.split("#")[0]
        if local and not re.match(r"[a-zA-Z]+:", local):
            yield local, True
    for code in re.findall(r"`([^`]+)`", line):
        match = re.match(r"(?:python3?|bash|sh|node)\s+(?:-[IBu]+\s+)*([\w./-]+\.(?:py|sh|m?js))(?=\s|$)", code)
        if match:
            yield match.group(1), False


def check_config(root, report):
    path = root / "agent.json"
    try:
        path.lstat()
    except FileNotFoundError:
        return
    if not reachable(root, path.name):
        report("config", path, "Expected a regular file")
        return
    try:
        cfg = json.loads(path.read_text(encoding="utf-8-sig"))
    except json.JSONDecodeError as exc:
        report("config", path, exc.msg, exc.lineno)
        return
    if not isinstance(cfg, dict):
        report("config", path, "Expected a JSON object")
        return
    for key in ("runtime", "model"):
        if not isinstance(cfg.get(key), str) or not cfg[key].strip():
            report("config", path, f"Missing or empty {key}")
    for key in ("tags", "policies"):
        items = cfg.get(key)
        if not isinstance(items, list) or not all(isinstance(x, str) and x.strip() for x in items):
            report("config", path, f"Expected {key} to be an array of nonempty strings")
        elif len(items) != len(set(items)):
            report("config", path, f"Duplicate entry in {key}")
        elif key == "policies":
            for index, item in enumerate(items):
                if not item.startswith("policies/") or not reachable(root, item):
                    report("policy-path", path, f"Missing or unsafe policy path at index {index}")


def audit(args):
    findings, sizes, policies = [], {}, {}
    skipped = ["Live instruction loading, version control state and command execution"]

    retired = [re.compile(r"(?<![\w-])" + re.escape(t) + r"(?![\w-])", re.I)
               for t in args.retired_term]
    roots = {}
    for label in ("repo", "policies", "skills"):
        for index, root in enumerate(getattr(args, label), 1):
            if root.is_absolute():
                roots[root] = f"{label}-{index}"

    def display(path):
        for parent in path.parents:
            if parent in roots:
                return (Path(roots[parent]) / path.relative_to(parent)).as_posix()
        return path.as_posix()

    def report(code, path, detail, line=None, severity="error"):
        findings.append(dict(code=code, path=display(path), line=line, severity=severity, detail=detail))

    def checked(path, action, *params):
        try:
            action(*params)
        except (UnicodeError, OSError) as exc:
            skipped.append(display(path))
            report("unreadable", path, f"Check file permissions and UTF-8 encoding ({type(exc).__name__})")

    def inspect(root, path, kind, limit):
        if not reachable(root, path.name):
            report("manual", path, "Missing, linked or non-regular instruction file")
            return
        data = path.read_bytes()
        size = len(data)
        text = data.decode("utf-8-sig").replace("\r\n", "\n")
        sizes[display(path)] = size
        if size > limit:
            report("size", path, f"{size} bytes exceeds review threshold {limit}", severity="warning")
        if not text.strip():
            report("manual", path, "Empty instruction file")
        if kind == "skill":
            header, sep, body = text.partition("\n---\n")
            name = re.search(r"^name:[ \t]+(.+)$", header, re.M)
            desc = re.search(r"^description:[ \t]+\S", header, re.M)
            if not (header.startswith("---\n") and sep and name and desc
                    and name[1].strip() == root.name and body.strip()):
                report("skill-header", path, "Check skill name, description and body")
        for number, line in prose(text, path, report):
            for ref, directory in sorted(set(references(line))):
                if not reachable(root, ref, directory):
                    label = "absolute reference" if Path(ref).anchor else ref
                    report("reference", path, f"Check local target {label}", number)
            if any(term.search(line) for term in retired):
                report("retired", path, "Retired term in prose", number, "warning")
            if re.search(r"\b(this week|currently focused on|amended on \d{4}-\d{2}-\d{2})\b", line, re.I):
                report("temporary", path, "Check for temporary status or history", number, "warning")
            rule = " ".join(line.split())
            if len(re.findall(r"[^\W_]+", rule)) < 6 or rule.lower().startswith("local variation:"):
                continue
            if kind == "policy":
                policies.setdefault(rule, (path, number))
            elif kind == "repo":
                for policy, (source, source_line) in policies.items():
                    if f" {policy} " in f" {rule} ":
                        detail = f"Repeats rule from {display(source)}:{source_line}"
                        report("overlap", path, detail, number, "warning")

    if not args.policies:
        skipped.append("Policy comparison")
    for root in dict.fromkeys(args.policies):
        sources = [p for p in children(root) if p.suffix == ".md"]
        if not sources:
            raise ValueError("no Markdown policies found")
        for path in sources:
            checked(path, inspect, root, path, "policy", 4096)
    if not args.skills:
        skipped.append("Skill review")
    for root in dict.fromkeys(args.skills):
        skills = [p for p in children(root) if p.is_dir()]
        if not skills:
            raise ValueError("no skill directories found")
        for skill in skills:
            path = skill / "SKILL.md"
            checked(path, inspect, skill, path, "skill", 12288)

    for root in dict.fromkeys(args.repo):
        manual = root / "AGENTS.md"
        checked(manual, inspect, root, manual, "repo", args.max_manual_bytes)
        checked(root / "agent.json", check_config, root, report)
        for name in ("CLAUDE.md", "GEMINI.md", ".cursorrules"):
            path = root / name
            if path.is_symlink() or path.exists():
                report("parallel", path, "Compare with AGENTS.md before consolidation", severity="warning")
    return dict(findings=findings, bytes=sizes, skipped=skipped)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", action="append", type=Path, required=True, help="Repeat for each root")
    parser.add_argument("--policies", type=Path, action="append", default=[], help="Shared Markdown policy directory")
    parser.add_argument("--skills", type=Path, action="append", default=[], help="Directory of skill folders")
    parser.add_argument("--retired-term", action="append", default=[])
    parser.add_argument("--max-manual-bytes", type=int, default=10240)
    parser.add_argument("--format", choices=["text", "json"], default="text")
    parser.add_argument("--fail-on", choices=["error", "warning"], default="error")
    args = parser.parse_args()
    if args.max_manual_bytes < 1 or any(not term.strip() for term in args.retired_term):
        parser.error("supply a positive size and nonempty terms")
    try:
        for root in [*args.repo, *args.policies, *args.skills]:
            if root.is_symlink() or not root.is_dir():
                raise ValueError("each selected root must be a real directory")
        report = audit(args)
    except ValueError as exc:
        parser.error(str(exc))
    except OSError as exc:
        parser.error(f"cannot list selected directories ({type(exc).__name__})")

    if args.format == "json":
        print(json.dumps(report, indent=2))
    else:
        for path, size in report["bytes"].items():
            print(f"{path} ({size} bytes)")
        for item in report["findings"]:
            location = item["path"] + (f":{item['line']}" if item["line"] else "")
            print(f"{item['severity']} {item['code']} {location}  {item['detail']}")
        print("Skipped:", ", ".join(report["skipped"]))
    return int(any(f["severity"] == "error" or args.fail_on == "warning" for f in report["findings"]))


if __name__ == "__main__":
    sys.exit(main())
