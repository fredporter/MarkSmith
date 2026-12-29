"""One-time legacy -> SnackMachine Keychain migration (GUI session required).

Run in Terminal on the Mac:
    cd ~/Code/MarkSmith/backend && .venv/bin/python -m app.secret.migrate

Prints metadata only. Exit 0 when no legacy store remains, 2 when
migration is still pending (Keychain GUI proof needed).
"""
from __future__ import annotations

import json
import sys

from app.secret.store import SecretStore


def main() -> int:
    store = SecretStore()
    store.load()
    status = store.status()
    print(json.dumps(status, indent=2))
    if status["migration_pending"] or status["legacy_present"]:
        print("Migration pending: run this in Terminal (GUI session), "
              "not SSH, and click Always Allow if Keychain prompts.")
        return 2
    print("All secrets live in the SnackMachine Keychain store.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
