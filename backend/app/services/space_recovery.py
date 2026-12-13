"""Mac space recovery — preview and explicit Remove Download, kept separate.

Space recovery is *not* archival, account cleanup or Depot GC. Three
separate decisions stay separate:

* archive (AV-01/AV-04): exact bytes into Vault history + verified restore;
* space recovery (here): after that verification, evict the *local download*
  of iCloud working files (macOS Remove Download) — the cloud copy remains,
  local payload is replaced by an ``.<name>.icloud`` placeholder;
* cleanup/GC: deletion that propagates or reclaims Depot artifacts is a
  different, separately authorized action and is refused here.

Every action records before/after local free space (filesystem-reported) and
the logical bytes removed. APFS sharing makes the delta an estimate;
``filesystem_delta_bytes`` is reported honestly, never rounded up to the
logical size. Restart-safe: each batch keeps a checkpoint state file and a
resumed batch skips completed items without redoing them.
"""
from __future__ import annotations

import hashlib
import json
import logging
import os
import shutil
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Callable

log = logging.getLogger("ucore.space_recovery")

PREVIEW_SCHEMA = "ucore.space_recovery.preview/1"
ACTION_SCHEMA = "ucore.space_recovery.action/1"
STATE_SCHEMA = "ucore.space_recovery.state/1"
ALLOWED_CATEGORIES = frozenset({"icloud_working", "local_cache"})
REFUSED_CATEGORIES = frozenset({"depot", "account_cleanup", "archive"})
REMOVE_DOWNLOAD = "remove_download"


class SpaceRecoveryError(ValueError):
    """A preview or action record is malformed or unsafe."""


def _iso(seconds: float) -> str:
    return datetime.fromtimestamp(seconds, tz=UTC).isoformat()


def _sha_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def free_bytes(path: Path, *, probe: Callable[[Path], int] | None = None) -> int:
    if probe is not None:
        return int(probe(Path(path)))
    return int(shutil.disk_usage(Path(path)).free)


def preview_space_recovery(root: Path | str, *, category: str = "icloud_working",
                           probe: Callable[[Path], int] | None = None,
                           now: float | None = None) -> dict[str, Any]:
    """Inventory eligible local files without touching anything.

    ``.icloud`` placeholders are reported as already evicted, never counted
    as reclaimable. Symlinks are refused. Categories aliasing archive (the
    Vault history itself) or Depot are refused outright — space recovery
    never previews them.
    """
    if category in REFUSED_CATEGORIES:
        raise SpaceRecoveryError(f"category {category!r} is not space recovery; use its own gate")
    if category not in ALLOWED_CATEGORIES:
        raise SpaceRecoveryError(f"unknown space-recovery category: {category}")
    root_path = Path(root).expanduser()
    if root_path.is_symlink() or not root_path.exists():
        raise SpaceRecoveryError(f"root is missing or a symlink: {root_path}")
    items: list[dict[str, Any]] = []
    evicted = 0
    removable_root = root_path if root_path.is_dir() else root_path.parent
    for current_root, dirs, files in os.walk(root_path, followlinks=False):
        current = Path(current_root)
        for name in list(dirs):
            if (current / name).is_symlink():
                raise SpaceRecoveryError(f"symlink in root: {current / name}")
        for name in sorted(files):
            path = current / name
            if path.is_symlink():
                raise SpaceRecoveryError(f"symlink in root: {path}")
            relative = path.relative_to(root_path).as_posix() if root_path.is_dir() else path.name
            if path.name.startswith(".") and path.name.endswith(".icloud"):
                evicted += 1
                continue
            data_size = path.stat().st_size
            items.append({
                "path": relative, "sha256": _sha_file(path), "size": data_size,
                "category": category, "state": "downloaded",
            })
    moment = datetime.now(UTC).timestamp() if now is None else float(now)
    return {
        "schema": PREVIEW_SCHEMA, "category": category, "root": str(root_path),
        "created_at": _iso(moment), "items": items,
        "already_evicted": evicted,
        "reclaimable_bytes": sum(item["size"] for item in items),
        "free_bytes_before": free_bytes(removable_root, probe=probe),
        "action": REMOVE_DOWNLOAD,
    }


def _placeholder_for(path: Path) -> Path:
    return path.with_name(f".{path.name}.icloud")


def _load_state(state_path: Path) -> dict[str, Any]:
    if not state_path.is_file():
        return {"schema": STATE_SCHEMA, "version": 1, "batches": {}}
    data = json.loads(state_path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or data.get("schema") != STATE_SCHEMA:
        raise SpaceRecoveryError("space-recovery state malformed")
    return data


def _save_state(state_path: Path, data: dict[str, Any]) -> None:
    state_path.parent.mkdir(parents=True, exist_ok=True)
    temp = state_path.with_name(f".{state_path.name}.{os.getpid()}.tmp")
    temp.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    os.replace(temp, state_path)


def remove_download(root: Path | str, preview: dict[str, Any], *, authorized: bool,
                    evidence: dict[str, Any] | None = None, state_path: Path | None = None,
                    batch_id: str = "", resume: bool = False,
                    probe: Callable[[Path], int] | None = None,
                    clock: Callable[[], float] | None = None, now: float | None = None) -> dict[str, Any]:
    """Explicit native Remove Download for one reviewed preview.

    Requires ``authorized=True`` and verified-restore evidence covering every
    previewed item with matching digests (independent of the source tree).
    Each file is re-hashed immediately before removal; a changed file stops
    the batch. Removal writes the ``.<name>.icloud`` placeholder the Finder
    path leaves behind. Before/after free space is filesystem-reported.
    """
    if not authorized:
        raise SpaceRecoveryError("remove_download requires explicit authorization")
    if preview.get("schema") != PREVIEW_SCHEMA:
        raise SpaceRecoveryError("preview schema mismatch")
    if preview.get("action") != REMOVE_DOWNLOAD:
        raise SpaceRecoveryError("preview does not authorize remove_download")
    root_path = Path(root).expanduser()
    if Path(preview.get("root") or "") != root_path:
        raise SpaceRecoveryError("preview root does not match the requested root")
    covered = {str(e.get("path")): str(e.get("sha256") or "") for e in (evidence or {}).get("covers") or [] if isinstance(e, dict)}
    verified = (evidence or {}).get("verified_restore") or {}
    if not covered or not verified.get("independent_of_source"):
        raise SpaceRecoveryError("verified independent restore evidence is required")
    items = list(preview.get("items") or [])
    for item in items:
        if covered.get(item["path"]) != item["sha256"]:
            raise SpaceRecoveryError(f"evidence does not cover preview item: {item['path']}")
    moment = float(now) if now is not None else (float(clock()) if clock is not None else datetime.now(UTC).timestamp())
    batch = batch_id or hashlib.sha256(f"{root_path}|{moment}".encode()).hexdigest()[:12]
    done: dict[str, Any] = {}
    state: dict[str, Any] | None = None
    if state_path is not None:
        state = _load_state(state_path)
        prior = (state.get("batches") or {}).get(batch) or {}
        if resume and prior.get("state") == "in_progress":
            done = dict(prior.get("completed") or {})
    free_before = free_bytes(root_path, probe=probe)
    outcomes: list[dict[str, Any]] = []
    removed_bytes = 0
    for item in items:
        rel = item["path"]
        target = root_path / rel
        placeholder = _placeholder_for(target)
        if rel in done and placeholder.is_file():
            outcomes.append({"path": rel, "outcome": "already_removed", "size": item["size"]})
            continue
        if not target.is_file() or target.is_symlink():
            outcomes.append({"path": rel, "outcome": "missing", "size": item["size"]})
            continue
        if _sha_file(target) != item["sha256"]:
            outcomes.append({"path": rel, "outcome": "changed_since_preview", "size": item["size"]})
            continue
        placeholder.parent.mkdir(parents=True, exist_ok=True)
        placeholder.write_text("", encoding="utf-8")
        removed_bytes += int(item["size"])
        target.unlink()
        outcomes.append({"path": rel, "outcome": "removed_download", "size": item["size"], "placeholder": placeholder.name})
        done[rel] = {"sha256": item["sha256"], "outcome": "removed_download"}
        if state is not None and state_path is not None:
            state.setdefault("batches", {})[batch] = {
                "schema": STATE_SCHEMA, "batch_id": batch, "state": "in_progress",
                "root": str(root_path), "completed": done, "updated_at": _iso(moment)}
            _save_state(state_path, state)
    free_after = free_bytes(root_path, probe=probe)
    if state is not None and state_path is not None:
        state.setdefault("batches", {})[batch] = {
            "schema": STATE_SCHEMA, "batch_id": batch, "state": "complete",
            "root": str(root_path), "completed": done, "updated_at": _iso(moment)}
        _save_state(state_path, state)
    return {
        "schema": ACTION_SCHEMA, "action": REMOVE_DOWNLOAD, "batch_id": batch,
        "root": str(root_path), "category": preview.get("category"),
        "created_at": _iso(moment), "outcomes": outcomes,
        "removed_bytes": removed_bytes,
        "free_bytes_before": free_before, "free_bytes_after": free_after,
        "filesystem_delta_bytes": free_after - free_before,
        "evidence_receipt_id": str((evidence or {}).get("receipt_id") or ""),
    }
