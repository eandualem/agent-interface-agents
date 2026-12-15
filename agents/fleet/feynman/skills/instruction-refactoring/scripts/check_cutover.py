"""Check a policy migration against one-line directives in a static snapshot."""

import argparse
import json
import posixpath
import re
import stat
import sys
import tempfile
from pathlib import Path


def read(root, name):
    if not isinstance(name, str) or not name.strip():
        raise ValueError("expected a nonempty file name")
    relative = Path(name)
    if relative.anchor or ".." in relative.parts or not relative.parts:
        raise ValueError(f"expected a relative path within the snapshot: {name}")
    path = root
    for part in relative.parts:
        path /= part
        if path.is_symlink():
            raise ValueError(f"linked path: {name}")
    if not stat.S_ISREG(path.stat().st_mode):
        raise ValueError(f"expected a regular file: {name}")
    return path.read_text(encoding="utf-8-sig")


def directives(text):
    rules = {}
    for number, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("# "):
            continue
        match = re.fullmatch(r"(?:[-*+]|\d+\.)\s+(.+)", line)
        if not match or match[1] in rules:
            raise ValueError(f"source line {number}: expected a distinct, single-line list item")
        rules[match[1]] = number
    if not rules:
        raise ValueError("source contains no directives")
    return rules


def strings(values, label):
    if not isinstance(values, list) or not values or not all(isinstance(v, str) and v.strip() for v in values):
        raise ValueError(f"expected nonempty strings in {label}")
    return values


def verify(path):
    root = path.parent
    manifest = json.loads(read(root, path.name))
    if not isinstance(manifest, dict) or not isinstance(manifest.get("obligations"), list):
        raise ValueError("expected an object with an obligations array")
    source = manifest.get("retiring_policy")
    remaining = directives(read(root, source))
    scan = set(strings(manifest.get("check_orphan_refs_in"), "check_orphan_refs_in"))
    errors = []
    replacements = set()
    for index, item in enumerate(manifest["obligations"], 1):
        if not isinstance(item, dict) or not isinstance(item.get("source"), str):
            raise ValueError(f"entry {index}: expected an object with source text")
        number = remaining.pop(item["source"], None)
        if number is None:
            errors.append(f"entry {index}: unknown or duplicate source directive")
            continue
        location = f"{source}:{number}"
        if item.get("disposition") == "migrated":
            try:
                strings(item.get("target_scopes"), "target_scopes")
            except ValueError:
                errors.append(f"{location}: missing or invalid target scopes")
            name = item.get("target_file")
            if not isinstance(name, str) or not name.strip():
                errors.append(f"{location}: missing target file")
                continue
            text = read(root, name)
            if (root / name).samefile(root / source):
                raise ValueError("the retiring policy cannot be its own replacement")
            scan.add(name)
            replacements.add(Path(name).as_posix())
            phrase = item.get("target_line")
            if not isinstance(phrase, str) or not phrase.strip() or phrase not in text.splitlines():
                errors.append(f"{location}: missing replacement line in {name}")
        elif item.get("disposition") == "retired":
            reason = item.get("rationale")
            if not isinstance(reason, str) or not reason.strip():
                errors.append(f"{location}: missing retirement rationale")
        else:
            errors.append(f"{location}: expected migrated or retired")
    for number in remaining.values():
        errors.append(f"{source}:{number}: unmapped directive")

    retired = Path(source).name
    mention = re.compile(r"(?<![\w.-])" + re.escape(retired) + r"(?![\w-]|\.\w)", re.I)
    for name in sorted(scan):
        # The same link text can point to different policies in nested manuals.
        moved = []
        for target in sorted(replacements):
            if Path(target).name == retired:
                link = posixpath.relpath(target, Path(name).parent.as_posix())
                if "/" in link:
                    moved.append(re.compile(r"(?<![\w./-])" + re.escape(link) + r"(?![\w-]|\.\w)"))
        for number, line in enumerate(read(root, name).splitlines(), 1):
            for target in moved:
                line = target.sub(" ", line)
            if mention.search(line):
                errors.append(f"{name}:{number}: still mentions {retired}")
    return errors


def self_test():
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        path = root / "cutover.json"
        (root / "archive/current").mkdir(parents=True)
        (root / "current").mkdir()
        (root / "archive/current/old.md").write_text("- Check totals.\n- Check dates.\n- Send alerts.\n", encoding="utf-8")
        (root / "current/old.md").write_text("- Compare row totals.\n", encoding="utf-8")
        manual = root / "AGENTS.md"
        manual.write_text("Use current/old.md and very-old.md\n", encoding="utf-8")
        items = [
            dict(source="Check totals.", disposition="migrated", target_scopes=["analyst"],
                 target_file="current/old.md", target_line="- Compare row totals."),
            dict(source="Check dates.", disposition="retired", rationale="Validator checks dates."),
            dict(source="Send alerts.", disposition="retired", rationale="Alerts moved to scheduler."),
        ]
        data = dict(retiring_policy="archive/current/old.md", obligations=items, check_orphan_refs_in=["AGENTS.md"])
        path.write_text(json.dumps(data), encoding="utf-8")
        if verify(path):
            sys.exit("Clean example failed")
        items.pop()
        items[0]["target_line"] = "Compare row"
        items[1]["rationale"] = ""
        data["check_orphan_refs_in"] = ["archive/AGENTS.md"]
        (root / "archive/AGENTS.md").write_text("[Old](current/old.md) and [new](../current/old.md)\n", encoding="utf-8")
        path.write_text(json.dumps(data), encoding="utf-8")
        errors = verify(path)
        if errors != [
            "archive/current/old.md:1: missing replacement line in current/old.md",
            "archive/current/old.md:2: missing retirement rationale",
            "archive/current/old.md:3: unmapped directive",
            "archive/AGENTS.md:1: still mentions old.md",
        ]:
            sys.exit(f"Unexpected migration findings: {errors}")
    print("PASS: clean migration and four planted failures")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--manifest", type=Path)
    group.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    try:
        if args.self_test:
            self_test()
            return 0
        errors = verify(args.manifest)
    except ValueError as exc:
        parser.error(str(exc))
    except OSError as exc:
        parser.error(f"cannot read migration inputs ({type(exc).__name__})")
    if errors:
        print(*errors, sep="\n", file=sys.stderr)
        return 1
    print("PASS: directives mapped and no remaining filename matches in checked files")
    return 0


if __name__ == "__main__":
    sys.exit(main())
