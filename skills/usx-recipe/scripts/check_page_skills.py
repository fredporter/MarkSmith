#!/usr/bin/env python3
"""Check that new-page skills, pointed docs, and copyable recipes exist.

Parses the recipe manifest, confirms skill frontmatter, and confirms every
path those skills must point at is present. Exit 0 on success.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]


def gridcore_page_skill() -> Path:
    sandbox = Path.home() / "Code/.sandboxes/uCode/cursor-skills-moves/skills/gridcore-page/SKILL.md"
    canonical = Path.home() / "Code/uCode/skills/gridcore-page/SKILL.md"
    return sandbox if sandbox.is_file() else canonical


GRIDCORE_PAGE = gridcore_page_skill()

SKILLS = [
    ROOT / "skills/usx-recipe/SKILL.md",
    ROOT / "skills/usx-typography-audit/SKILL.md",
    ROOT / "skills/ui-surface-markup-audit/SKILL.md",
    GRIDCORE_PAGE,
]

DOCS = [
    ROOT / "docs/USX-PROSE-SURFACE.md",
    ROOT / "docs/USX-DISPLAY-RULE.md",
    ROOT / "docs/USX-CLICK-FLOW.md",
    ROOT / "docs/GRIDCORE-PAGE-RULE.md",
    ROOT / "docs/UCORE-PROSE-PRESENTATION-STORY-FORM.md",
    ROOT / "docs/USX-LAYOUT.md",
]

COPY = [
    ROOT / "frontend-vue/src/recipes/copy/README.md",
    ROOT / "frontend-vue/src/recipes/copy/prose-document.md",
    ROOT / "frontend-vue/src/recipes/copy/prose-document.json",
    ROOT / "frontend-vue/src/recipes/copy/story-form.md",
    ROOT / "frontend-vue/src/recipes/copy/story-form.json",
    ROOT / "frontend-vue/src/recipes/copy/settings-form.md",
    ROOT / "frontend-vue/src/recipes/copy/settings-form.json",
    ROOT / "frontend-vue/src/recipes/copy/alerts-suite.md",
    ROOT / "frontend-vue/src/recipes/copy/alerts-suite.json",
    ROOT / "frontend-vue/src/recipes/copy/teletext-mode7.md",
    ROOT / "frontend-vue/src/recipes/copy/teletext-mode7.json",
    ROOT / "frontend-vue/src/recipes/copy/terminal-ansi.md",
    ROOT / "frontend-vue/src/recipes/copy/terminal-ansi.json",
]

SCAFFOLD_IDS = {
    "prose-document",
    "story-form",
    "settings-form",
    "alerts-suite",
    "teletext-mode7",
    "terminal-ansi",
}

NEEDLES = {
    ROOT / "skills/usx-recipe/SKILL.md": [
        "docs/USX-PROSE-SURFACE.md",
        "docs/USX-DISPLAY-RULE.md",
        "docs/USX-CLICK-FLOW.md",
        "9:16",
        "Bedstead",
    ],
    ROOT / "skills/usx-typography-audit/SKILL.md": [
        "docs/USX-DISPLAY-RULE.md",
        "Inter",
        "Merriweather",
        "JetBrains Mono",
        "Bedstead",
        "Press Start 2P",
    ],
    GRIDCORE_PAGE: [
        "GRIDCORE-PAGE-RULE.md",
        "Mode 1",
        "Mode 7",
        "Bedstead",
    ],
    ROOT / "docs/USX-PROSE-SURFACE.md": ["9:16", "4:3", "laptop", "desktop", "smart TV"],
    ROOT / "docs/USX-DISPLAY-RULE.md": ["Bedstead", "Press Start 2P", "standardised"],
    ROOT / "docs/GRIDCORE-PAGE-RULE.md": ["Bedstead", "smart-TV", "40 columns"],
    ROOT / "docs/UCORE-PROSE-PRESENTATION-STORY-FORM.md": [
        "view: presentation",
        "input: story-form",
        "Acceptance Criteria",
    ],
}


def rel(path: Path) -> str:
    try:
        return str(path.relative_to(ROOT))
    except ValueError:
        return str(path)


def fail(message: str) -> None:
    print(f"FAIL {message}")


def main() -> int:
    errors = 0

    for path in SKILLS + DOCS + COPY:
        if not path.is_file():
            fail(f"missing {rel(path)}")
            errors += 1

    for path in SKILLS:
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf-8")
        if not text.startswith("---\n") or "name:" not in text.split("---", 2)[1]:
            fail(f"frontmatter {rel(path)}")
            errors += 1
        if "description:" not in text.split("---", 2)[1]:
            fail(f"description {rel(path)}")
            errors += 1

    for path, needles in NEEDLES.items():
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf-8")
        for needle in needles:
            if needle not in text:
                fail(f"{rel(path)} missing {needle!r}")
                errors += 1
        if "Bedrock" in text:
            fail(f"{rel(path)} names Bedrock; teletext face is Bedstead")
            errors += 1

    manifest_path = ROOT / "frontend-vue/src/recipes/manifest.json"
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        fail(f"manifest parse: {exc}")
        return 1

    recipes = {row["id"]: row for row in manifest.get("recipes", [])}
    for recipe_id in SCAFFOLD_IDS:
        row = recipes.get(recipe_id)
        if row is None:
            fail(f"manifest missing {recipe_id}")
            errors += 1
            continue
        notes = row.get("notes") or ""
        if "recipes/copy/" not in notes:
            fail(f"manifest {recipe_id} notes must point at recipes/copy/")
            errors += 1
        for suffix in (".md", ".json"):
            copy_path = ROOT / f"frontend-vue/src/recipes/copy/{recipe_id}{suffix}"
            if not copy_path.is_file():
                fail(f"missing copy {copy_path.relative_to(ROOT)}")
                errors += 1
            else:
                try:
                    if suffix == ".json":
                        json.loads(copy_path.read_text(encoding="utf-8"))
                except json.JSONDecodeError as exc:
                    fail(f"{copy_path.relative_to(ROOT)} parse: {exc}")
                    errors += 1

    if errors:
        print(f"page skills check: {errors} problem(s)")
        return 1
    print("page skills check: ok")
    print(f"skills: {len(SKILLS)}  docs: {len(DOCS)}  copy files: {len(COPY)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
