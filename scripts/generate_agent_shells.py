#!/usr/bin/env python3
"""Generate Universal instructions for every shell + install skills.

Writes AGENTS.md / GEMINI.md / CLAUDE.md / .cursor/rules/universal.mdc /
.github/muse-instructions.md from docs/agent-shells/UNIVERSAL.md,
docs/ECOSYSTEM-MAP.md from config/agent-shells.toml, and symlinks
canonical skills/ into .agents/.claude/.cursor/.grok/.gemini skills
discovery dirs. --check reports drift and exits 1 without writing.
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
from app.api.agent_shells_api import generate, skill_install_status


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--check", action="store_true", help="drift check only")
    args = ap.parse_args()
    result = generate(ROOT, write=not args.check)
    status = skill_install_status(ROOT)
    for path in result["changed"]:
        print(("drift: " if args.check else "wrote: ") + path)
    for path in result["conflicts"]:
        print(f"conflict (not clobbered): {path}")
    print(f"skills: {status['count']} canonical, invalid={status['invalid'] or 'none'}")
    for mirror, s in status["mirrors"].items():
        print(f"  {mirror}: {len(s['installed'])} installed, "
              f"{len(s['missing'])} missing, {len(s['conflicts'])} conflicts")
    return 0 if result["ok"] and not status["invalid"] else 1

if __name__ == "__main__":
    raise SystemExit(main())
