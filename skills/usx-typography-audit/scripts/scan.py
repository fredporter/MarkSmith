"""Find font declarations that merit review against the USX typography recipe."""

from __future__ import annotations

import argparse
import re
import subprocess
from pathlib import Path

FONT_DECLARATION = re.compile(r"(?<![\w-])font-family\s*:\s*([^;}\n]+)", re.IGNORECASE)
READING_STACK = re.compile(r"--usx-font-family-(?:reading|serif)\b", re.IGNORECASE)
SOURCE_TYPES = {".css", ".html", ".scss", ".vue"}


def classify(value: str) -> str | None:
    if READING_STACK.search(value):
        return "check reader scope"
    if not value.startswith("var(--usx-font-family-") and value not in {
        "inherit", "initial", "revert", "revert-layer", "unset",
    }:
        return "check literal stack"
    return None


def scan(repo: Path, roots: list[str]):
    paths = subprocess.check_output(
        ["git", "-C", str(repo), "ls-files", "-z", "--cached", "--others", "--exclude-standard", "--", *roots]
    ).decode().split("\0")
    for name in sorted(set(paths)):
        path = repo / name
        if path.suffix not in SOURCE_TYPES or not path.is_file() or not path.resolve().is_relative_to(repo):
            continue
        content = re.sub(r"/\*.*?\*/", lambda match: "\n" * match[0].count("\n"), path.read_text(encoding="utf-8"), flags=re.S)
        content = re.sub(r"@font-face\s*\{[^}]*\}", lambda match: "\n" * match[0].count("\n"), content, flags=re.I)
        for match in FONT_DECLARATION.finditer(content):
            value = re.sub(r"\s*!important\s*$", "", match[1].strip(), flags=re.I)
            if reason := classify(value):
                line = content.count("\n", 0, match.start()) + 1
                yield f"{name}:{line}: {reason}: {value}"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=Path.cwd())
    parser.add_argument("--root", action="append", default=[])
    args = parser.parse_args()
    paths = list(scan(args.repo.resolve(), args.root))
    for line in paths:
        print(line)
    print(f"{len(paths)} candidate declarations. Confirm the intended role and the computed style before repair.")


if __name__ == "__main__":
    main()
