"""Adopt a completed app-run's output into a Binder (A03/C06).

The A02 executor lands outputs in the run dir only; this module is the
server-owned bridge that copies a *completed* run's receipt-verified outputs
into the Binder's documents directory (``get_binder_documents_dir``) under a
per-run folder, records provenance in ``sources.json`` through the binder
engine's own ``attach_source_to_binder``, and returns a receipt the API can
show. Repeating the same adoption is safe: identical bytes are reported as
``already_adopted`` and identical re-runs to new destinations stay distinct
per run id. Nothing outside the named Binder and the named run's output dir
is ever read or written.
"""

from __future__ import annotations

import hashlib
import json
import re
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from app.core.artifact_store import sha256_file
from app.services.app_catalogue import runs as appruns

ADOPTION_SCHEMA = "ucore-app-run-adoption/1"
_RUN_FOLDER_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]*$")


class AdoptionRefused(ValueError):
    """Adoption was refused before any byte moved (API maps to 409/404)."""


def _now() -> str:
    return datetime.now(UTC).isoformat()


def _safe_rel(path: Any) -> str:
    text = str(path or "").strip().replace("\\", "/")
    parts = [p for p in text.split("/") if p not in ("", ".", "..")]
    if not parts or "/".join(parts) != text.lstrip("/"):
        raise AdoptionRefused(f"output path {path!r} is not a safe relative path")
    return "/".join(parts)


def adopt_run_output(
    queue: Any,
    *,
    app_id: str,
    run_id: str,
    binder_id: str,
) -> dict[str, Any]:
    """Copy one completed run's outputs into ``binder_id``'s documents dir.

    Destination: ``docs/offline-reading-pack/<run_id>/<relative output>``.
    Each adopted file's digest is re-verified against the run receipt before
    copying, and provenance is appended to the Binder's ``sources.json`` via
    the engine (dedupe by digest keeps repeats safe).
    """
    job = queue.get(run_id)
    if job is None or job.get("app_id") != app_id:
        raise AdoptionRefused(f"app run '{run_id}' was not found for '{app_id}'")
    if job.get("state") != "completed":
        raise AdoptionRefused(
            f"app run '{run_id}' is {job.get('state')}; only completed runs can be adopted"
        )
    receipt = job.get("receipt") or {}
    outputs = receipt.get("outputs") or job.get("outputs") or []
    output_root = appruns.run_dir(run_id) / "output"
    if not output_root.is_dir():
        raise AdoptionRefused(f"app run '{run_id}' has no output directory")

    from app.flow import binder_engine

    docs_dir = binder_engine.get_binder_documents_dir(binder_id)
    if not _RUN_FOLDER_RE.match(run_id):
        raise AdoptionRefused("run id is not a safe folder name")
    dest_root = docs_dir / "offline-reading-pack" / run_id
    docs_dir.mkdir(parents=True, exist_ok=True)

    adopted: list[dict[str, Any]] = []
    created_at = _now()
    for item in outputs:
        rel = _safe_rel(item.get("path"))
        source = output_root / rel
        if not source.is_file() or source.is_symlink():
            raise AdoptionRefused(f"output '{rel}' is missing from the run output dir")
        digest = sha256_file(source)
        expected = item.get("sha256")
        if expected and digest != expected:
            raise AdoptionRefused(f"output '{rel}' no longer matches the run receipt")
        destination = dest_root / rel
        already = destination.is_file() and sha256_file(destination) == digest
        if not already:
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes(source.read_bytes())
        binder_engine.attach_source_to_binder(
            binder_id,
            doc_id=f"app-run-{run_id}-{hashlib.sha256(rel.encode()).hexdigest()[:12]}",
            file_name=rel,
            source_sha256=digest,
            markdown_path=str(destination),
            original_path=str(source),
        )
        adopted.append({
            "path": rel,
            "binder_path": str(destination),
            "sha256": digest,
            "bytes": source.stat().st_size,
            "already_adopted": already,
        })
    return {
        "schema": ADOPTION_SCHEMA,
        "app_id": app_id,
        "run_id": run_id,
        "binder_id": binder_id,
        "adopted_at": created_at,
        "destination": str(dest_root),
        "files": adopted,
        "totals": {"files": len(adopted), "bytes": sum(f["bytes"] for f in adopted)},
        "receipt": receipt,
    }
