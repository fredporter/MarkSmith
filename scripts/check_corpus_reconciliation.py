#!/usr/bin/env python3
"""Gate the K12 archive/corpus reconciliation crosswalk (``90aa6``).

Rebuilds ``config/corpus_reconciliation.json`` from the committed plates and
the K13 Advanced-tools catalogue through the read-only crosswalk builder and
requires the committed file to digest-match. Hashes, plate IDs, catalogue
row IDs and links must survive verbatim; canon stays ``approved: False``
(the separate K03 release owns installation).

    python3 scripts/check_corpus_reconciliation.py          # verify (CI gate)
    python3 scripts/check_corpus_reconciliation.py --write  # regenerate
    python3 scripts/check_corpus_reconciliation.py --json
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for _entry in (str(ROOT / "backend"), str(ROOT / "scripts")):
    if _entry not in sys.path:
        sys.path.insert(0, _entry)

from app.services.corpus_reconciliation import (
    INVENTORY_PATH,
    ReconciliationRefused,
    build_crosswalk,
    load_inventory,
    validate_crosswalk,
)


def check() -> list[str]:
    """Return every problem with the committed crosswalk; empty means honest."""
    try:
        document = load_inventory()
    except ReconciliationRefused as exc:
        # A missing/tampered committed file is still reported by name; a
        # structurally valid but stale file falls through to the rebuild pin.
        text = str(exc)
        if "Crosswalk not found" in text or "Crosswalk unreadable" in text:
            return [text]
        fresh = build_crosswalk()
        if json.loads(INVENTORY_PATH.read_text(encoding="utf-8")) != fresh:
            return [text]
        return []
    problems = validate_crosswalk(document)
    fresh = build_crosswalk()
    if document != fresh:
        problems.append(
            "crosswalk: committed inventory differs from a fresh rebuild; "
            "run `python3 scripts/check_corpus_reconciliation.py --write`"
        )
    return problems


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="regenerate the committed crosswalk")
    parser.add_argument("--json", action="store_true", help="print the result as JSON")
    args = parser.parse_args(argv)

    if args.write:
        document = build_crosswalk()
        INVENTORY_PATH.write_text(
            json.dumps(document, indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )
        print(f"Corpus reconciliation: wrote {INVENTORY_PATH} (digest {document['digest'][:12]}...)")
        return 0

    problems = check()
    if args.json:
        print(json.dumps({"ok": not problems, "problems": problems}, indent=2))
    elif problems:
        print("Corpus reconciliation: refused")
        for problem in problems:
            print(f"- {problem}")
    else:
        print(f"Corpus reconciliation: {INVENTORY_PATH} digests match the sources")
    return 1 if problems else 0


if __name__ == "__main__":  # pragma: no cover - exercised as a script
    raise SystemExit(main())
