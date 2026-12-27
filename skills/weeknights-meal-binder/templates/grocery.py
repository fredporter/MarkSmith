#!/usr/bin/env python3
"""Aggregate a Weeknights-style grocery list from recipe markdown.

Week file lists recipe slugs (one `- slug` per dinner); each slug is
<recipes-dir>/<slug>.md with ingredient lines `- qty unit item [dept]`
(unit optional). Same item+unit merges; output sorted by department.
Stdlib only. Usage: grocery.py week.md recipes/
"""
import re, sys
from collections import defaultdict
from pathlib import Path

DEPARTMENTS = ["produce", "meat", "dairy", "pantry", "frozen", "other"]
ING = re.compile(r"^-\s+([\d.]+)\s+(\S+)\s+(.+?)\s*\[(\w+)\]\s*$")
ING_NO_UNIT = re.compile(r"^-\s+([\d.]+)\s+(.+?)\s*\[(\w+)\]\s*$")

def ingredients(path):
    in_section = False
    for line in Path(path).read_text().splitlines():
        if line.startswith("## "):
            in_section = line.strip().lower() == "## ingredients"
            continue
        if not in_section:
            continue
        if m := ING.match(line):
            qty, unit, item, dept = m.groups()
            yield float(qty), unit, item.strip().lower(), dept.lower()
        elif m := ING_NO_UNIT.match(line):
            qty, item, dept = m.groups()
            yield float(qty), "", item.strip().lower(), dept.lower()

def main(week_path, recipes_dir):
    slugs = [s.strip() for s in re.findall(r"^-\s+([\w-]+)\s*$",
             Path(week_path).read_text(), re.M)]
    if not slugs:
        sys.exit("error: no recipe slugs found in week file")
    totals = defaultdict(float)
    dept_of = {}
    for slug in slugs:
        path = Path(recipes_dir) / f"{slug}.md"
        if not path.exists():
            sys.exit(f"error: recipe not found: {path}")
        for qty, unit, item, dept in ingredients(path):
            totals[(item, unit)] += qty
            dept_of[(item, unit)] = dept if dept in DEPARTMENTS else "other"
    for dept in DEPARTMENTS:
        items = sorted((k, v) for k, v in totals.items() if dept_of[k] == dept)
        if not items:
            continue
        print(f"## {dept}")
        for (item, unit), qty in items:
            q = int(qty) if qty == int(qty) else qty
            print(f"- {q} {unit} {item}".replace("  ", " "))

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
