"""Secret Store metadata for the SnackMachine surface — never values.

SnackMachine owns secrets (macOS Keychain, broker ``snackbar.secrets``).
This module reports only metadata: registered namespaces, per-product
and per-client counts, presence probes (``exists`` — which never reads
a value), broker health, and the audit-log tail (ts/action/namespace/
client). It must never call ``use``/``get`` or return masked fragments.
"""
from __future__ import annotations

import json
from collections import Counter
from pathlib import Path
from typing import Any

AUDIT_FILE = Path.home() / "Code/.udos/runtime/secret-audit.log"
AUDIT_FIELDS = ("ts", "action", "namespace", "client")


def _product(namespace: str) -> str:
    parts = namespace.split("/")
    return parts[1] if len(parts) > 2 and parts[0] == "snackbar" else "other"


def _audit_tail(path: Path, limit: int) -> tuple[list[dict], int]:
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return [], 0
    events: list[dict] = []
    for line in reversed(lines):
        if len(events) >= limit:
            break
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if isinstance(event, dict):
            events.append({k: event.get(k) for k in AUDIT_FIELDS})
    return events, len(lines)


def metadata(broker: Any = None, store: Any = None,
             audit_path: Path | None = None, limit: int = 20) -> dict:
    """Namespaces, counts, audit tail and broker health. Metadata only."""
    if broker is None:
        from snackbar import secrets as broker  # type: ignore[no-redef]
    if store is None:
        from app.secret.store import get_store
        store = get_store()
    from app.secret.store import CLIENT, namespace_for

    limit = max(1, min(int(limit), 100))
    rows: dict[str, dict] = {}
    for namespace, client in getattr(broker, "REGISTRY", []):
        rows[namespace] = {"namespace": namespace, "client": client,
                           "product": _product(namespace),
                           "sources": ["registry"]}
    for name in store.names():
        namespace = namespace_for(name)
        if namespace in rows:
            rows[namespace]["sources"].append("marksmith-index")
        else:
            rows[namespace] = {"namespace": namespace, "client": CLIENT,
                               "product": _product(namespace),
                               "sources": ["marksmith-index"]}

    probe_errors: list[str] = []
    for row in rows.values():
        try:
            row["present"] = bool(broker.exists(row["namespace"], row["client"]))
        except Exception as exc:  # fail closed: unknown, never a value
            row["present"] = None
            probe_errors.append(type(exc).__name__)

    namespaces = sorted(rows.values(),
                        key=lambda r: (r["product"], r["namespace"]))
    present = sum(1 for r in namespaces if r["present"] is True)
    missing = sum(1 for r in namespaces if r["present"] is False)
    unknown = sum(1 for r in namespaces if r["present"] is None)

    def grouped(key: str) -> list[dict]:
        counts: dict[str, Counter] = {}
        for row in namespaces:
            bucket = counts.setdefault(row[key], Counter())
            bucket["total"] += 1
            bucket["present" if row["present"] is True else
                   "missing" if row["present"] is False else "unknown"] += 1
        return [{key: name, "total": c["total"], "present": c["present"],
                 "missing": c["missing"], "unknown": c["unknown"]}
                for name, c in sorted(counts.items())]

    audit, audit_total = _audit_tail(audit_path or AUDIT_FILE, limit)
    status = store.status()
    return {
        "broker": {
            "owner": "SnackMachine",
            "broker": "snackbar.secrets",
            "client": CLIENT,
            "status": "degraded" if probe_errors else "ok",
            "probe_errors": sorted(set(probe_errors)),
            "registry_count": len(getattr(broker, "REGISTRY", [])),
            "migration_pending": bool(status.get("migration_pending")),
            "legacy_present": bool(status.get("legacy_present")),
            "values_exposed": False,
        },
        "counts": {
            "total": len(namespaces),
            "present": present,
            "missing": missing,
            "unknown": unknown,
            "clients": len({r["client"] for r in namespaces}),
            "products": len({r["product"] for r in namespaces}),
        },
        "by_product": grouped("product"),
        "by_client": grouped("client"),
        "namespaces": namespaces,
        "audit": audit,
        "audit_total": audit_total,
        "audit_last_ts": audit[0]["ts"] if audit else None,
    }
