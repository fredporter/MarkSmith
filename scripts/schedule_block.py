#!/usr/bin/env python3
"""Show, compile, or save this device's schedule text block.

    python3 scripts/schedule_block.py show
    python3 scripts/schedule_block.py compile
    python3 scripts/schedule_block.py chips
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from app.services.chip_library import list_chips
from app.services.schedule_block import compile_schedule, device_id, load_schedule


def main() -> int:
    parser = argparse.ArgumentParser(description="Device schedule text block")
    parser.add_argument("command", choices=("show", "compile", "chips"))
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    if args.command == "chips":
        chips = list_chips()
        if args.json:
            print(json.dumps({"device": device_id(), "chips": chips}, indent=2))
        else:
            for chip in chips:
                print(f"{chip['kind']}\t{chip['id']}\t{chip['title']}")
        return 0

    compiled = load_schedule(create=args.command == "show")
    if args.command == "compile":
        compiled = compile_schedule(compiled.get("source") or "", expect_device=device_id())
    if args.json:
        print(json.dumps(compiled, indent=2))
    elif args.command == "show":
        sys.stdout.write(compiled.get("source") or "")
    else:
        if compiled.get("ok"):
            print(f"{compiled['device']} schedule compiles · {len(compiled['steps'])} chips")
        else:
            for diag in compiled.get("diagnostics") or []:
                print(f"Line {diag['line']}: {diag['message']}")
            return 1
    return 0 if compiled.get("ok") or args.command == "show" else 1


if __name__ == "__main__":
    raise SystemExit(main())
