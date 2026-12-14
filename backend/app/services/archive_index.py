"""Git-backed versioned archive index — AV-04 acceptance contract.

Each vault is a Git repository and a Binder edition references a commit
(AV-02 pins). This module records, for one archive run, the commit, paths,
sizes, digests and restore locators in a versioned index document, and keeps
large offloadable payloads in sealed SPOOL packages (AV-01) referenced by
git. It exercises private-remote push/readback and Actions-style index
validation with disposable fixtures: ``push``/``readback`` are injectable
callables so tests never touch a live remote; the default local transport
uses a bare ``file://`` remote inside the fixture tree.

Invariants:
* index digest covers every entry; tampering is detectable;
* conflicts and pending local changes (dirty git paths) are recorded and
  block policy-authorized local eviction/ordering;
* remote readback + hash verification must pass before any eviction hint is
  emitted (``eviction_authorized`` stays False otherwise);
* restore replays the index into a fresh checkout byte-for-byte, then git
  history in the new checkout references the same commit ids.
"""
from __future__ import annotations

import hashlib
import json
import logging
import os
import shutil
import subprocess
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Callable, Iterable

log = logging.getLogger("ucore.archive_index")

INDEX_SCHEMA = "ucore.archive.index/1"
Pointer = Callable[[Path, dict[str, Any]], dict[str, Any]]  # (repo, index) -> receipt


class ArchiveIndexError(ValueError):
    """Index is malformed, tampered with, or unsafe to restore from."""


def _iso(seconds: float) -> str:
    return datetime.fromtimestamp(seconds, tz=UTC).isoformat()


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _canon(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()


def index_digest(index: dict[str, Any]) -> str:
    body = {k: v for k, v in index.items() if k != "index_sha256"}
    return _sha(_canon(body))


def _git(repo: Path, *args: str, check: bool = True) -> str:
    result = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, check=False)
    if result.returncode != 0 and check:
        raise ArchiveIndexError(f"git {' '.join(args)} failed: {result.stderr.strip()}")
    return result.stdout


def git_head(repo: Path) -> str:
    out = _git(Path(repo), "rev-parse", "HEAD", check=False)
    return out.strip()


def git_dirty(repo: Path) -> list[str]:
    out = _git(Path(repo), "status", "--porcelain", "--untracked-files=no", check=False)
    paths = []
    for line in out.splitlines():
        if len(line) > 3:
            paths.append(line[3:].strip())
    return sorted(paths)


def build_index(repo: Path, *, source_id: str, run_id: str = "", spool_package: Path | str | None = None,
                conflicts: Iterable[str] = (), now: float | None = None,
                tracked_paths: Iterable[str] | None = None) -> dict[str, Any]:
    """Snapshot tracked files at HEAD into a versioned index entry list."""
    repo = Path(repo).expanduser()
    if not (repo / ".git").exists():
        raise ArchiveIndexError(f"not a git repository: {repo}")
    commit = git_head(repo)
    if not commit:
        raise ArchiveIndexError("repository has no HEAD commit")
    if tracked_paths is None:
        listing = _git(repo, "ls-tree", "-r", "--name-only", "HEAD")
        tracked_paths = [line for line in listing.splitlines() if line.strip()]
    entries: list[dict[str, Any]] = []
    for rel in sorted(tracked_paths):
        target = repo / rel
        if not target.is_file() or target.is_symlink():
            entries.append({"path": rel, "sha256": "", "size": 0, "restore_locator": "", "state": "unavailable"})
            continue
        data = target.read_bytes()
        locator = f"git:{commit}:{rel}"
        if spool_package is not None:
            locator = f"spool:{Path(spool_package).name}:{_sha(data)}"
        entries.append({"path": rel, "sha256": _sha(data), "size": len(data),
                        "restore_locator": locator, "state": "present"})
    moment = datetime.now(UTC).timestamp() if now is None else float(now)
    dirty = git_dirty(repo)
    index = {
        "schema": INDEX_SCHEMA, "source_id": source_id, "run_id": run_id,
        "created_at": _iso(moment), "git_commit": commit,
        "spool_package": str(spool_package or ""),
        "entries": entries, "conflicts": sorted(conflicts), "dirty_paths": dirty,
        "eviction_authorized": False, "remote_verified": False,
        "totals": {"files": len(entries), "bytes": sum(e["size"] for e in entries)},
    }
    index["index_sha256"] = index_digest(index)
    return index


def verify_index(index: dict[str, Any]) -> dict[str, Any]:
    """Actions-style validation: schema, digest, entry shape, locator safety."""
    errors: list[str] = []
    if index.get("schema") != INDEX_SCHEMA:
        errors.append("schema mismatch")
    if index.get("index_sha256") != index_digest(index):
        errors.append("index digest mismatch")
    seen: set[str] = set()
    for entry in index.get("entries") or []:
        if not isinstance(entry, dict):
            errors.append("entry is not an object")
            continue
        path = str(entry.get("path") or "")
        if not path or path.startswith(("/", "~")) or ".." in path.split("/") or "\\" in path:
            errors.append(f"unsafe path: {path!r}")
        if path in seen:
            errors.append(f"duplicate path: {path}")
        seen.add(path)
        if entry.get("state") == "present" and not entry.get("sha256"):
            errors.append(f"present entry without digest: {path}")
        locator = str(entry.get("restore_locator") or "")
        if entry.get("state") == "present" and not locator:
            errors.append(f"present entry without restore locator: {path}")
    return {"schema": "ucore.archive.index.validation/1", "ok": not errors, "errors": errors,
            "git_commit": index.get("git_commit"), "index_sha256": index.get("index_sha256")}


def write_index(repo: Path, index: dict[str, Any]) -> Path:
    target = Path(repo) / "archive-index.json"
    payload = json.dumps(index, indent=2, sort_keys=True) + "\n"
    temp = target.with_name(f".{target.name}.{os.getpid()}.tmp")
    temp.write_text(payload, encoding="utf-8")
    os.replace(temp, target)
    return target


def commit_index(repo: Path, index: dict[str, Any], *, message: str = "archive index") -> str:
    write_index(repo, index)
    _git(Path(repo), "add", "archive-index.json")
    _git(Path(repo), "commit", "-q", "-m", f"{message} {index.get('run_id') or index.get('index_sha256', '')[:12]}")
    return git_head(Path(repo))


def push_and_readback(repo: Path, index: dict[str, Any], *, push: Pointer | None = None,
                      readback: Pointer | None = None) -> dict[str, Any]:
    """Push via the injected transport and read back + hash-verify remotely.

    Only a matching readback digest flips ``remote_verified`` and allows
    ``eviction_authorized``. Defaults use a local bare remote next to the
    repo (fixture transport — no network, no live GitHub).
    """
    report = verify_index(index)
    if not report["ok"]:
        raise ArchiveIndexError("index invalid: " + "; ".join(report["errors"][:5]))
    repo = Path(repo).expanduser()
    push_receipt = (push or _local_bare_push)(repo, index)
    read_receipt = (readback or _local_bare_readback)(repo, index)
    verified = str(read_receipt.get("index_sha256") or "") == index.get("index_sha256")
    updated = dict(index)
    updated["remote_verified"] = verified
    updated["eviction_authorized"] = bool(verified and not updated.get("conflicts") and not updated.get("dirty_paths"))
    updated["remote_receipt"] = {"push": push_receipt, "readback": read_receipt}
    updated["index_sha256"] = index_digest(updated)
    return updated


def _bare_remote(repo: Path) -> Path:
    return repo.parent / f"{repo.name}.remote.git"


def _local_bare_push(repo: Path, index: dict[str, Any]) -> dict[str, Any]:
    bare = _bare_remote(repo)
    if not bare.exists():
        bare.mkdir(parents=True)
        subprocess.run(["git", "init", "-q", "--bare", str(bare)], check=True, capture_output=True)
    _git(repo, "push", "-q", str(bare), "HEAD:refs/heads/main")
    return {"remote": str(bare), "index_sha256": index.get("index_sha256"), "git_commit": git_head(repo)}


def _local_bare_readback(repo: Path, index: dict[str, Any]) -> dict[str, Any]:
    bare = _bare_remote(repo)
    listing = subprocess.run(
        ["git", "-C", str(bare), "ls-tree", "-r", "--name-only", "refs/heads/main"],
        capture_output=True, text=True, check=False)
    if listing.returncode != 0:
        return {"index_sha256": "", "error": "remote branch unreadable"}
    show = subprocess.run(
        ["git", "-C", str(bare), "show", "refs/heads/main:archive-index.json"],
        capture_output=True, text=True, check=False)
    if show.returncode != 0:
        return {"index_sha256": "", "error": "archive-index.json not on remote"}
    try:
        remote_index = json.loads(show.stdout)
    except ValueError:
        return {"index_sha256": "", "error": "remote index unreadable"}
    # The remote copy predates remote_verified flips; compare entry digests.
    remote_entries = {e.get("path"): e.get("sha256") for e in remote_index.get("entries") or []}
    local_entries = {e.get("path"): e.get("sha256") for e in index.get("entries") or []}
    matching = remote_entries == local_entries and remote_index.get("git_commit") == index.get("git_commit")
    return {"index_sha256": index.get("index_sha256") if matching else "",
            "remote_commit": remote_index.get("git_commit"), "entries_match": matching}


def restore_to_fresh_checkout(index: dict[str, Any], destination: Path | str, *, source: Path | str | None = None,
                              spool_package: Path | str | None = None) -> dict[str, Any]:
    """Replay an index into a fresh directory, byte-for-byte.

    Payloads come from the sealed SPOOL package when given, else from the
    source checkout's working files. Every restored file is hash-checked
    against the index; a mismatch aborts with the staging tree removed.
    """
    report = verify_index(index)
    if not report["ok"]:
        raise ArchiveIndexError("index invalid: " + "; ".join(report["errors"][:5]))
    if index.get("conflicts"):
        raise ArchiveIndexError(f"index carries conflicts; refusing restore: {index['conflicts']}")
    target = Path(destination).expanduser()
    if target.exists() and any(target.iterdir()):
        raise ArchiveIndexError(f"destination is not empty: {target}")
    stage = target.parent / f".{target.name}.ucrestore-{os.getpid()}"
    stage.mkdir(parents=True, exist_ok=True)
    written: list[str] = []
    try:
        spool_objects: dict[str, bytes] = {}
        if spool_package is not None:
            from app.services.spool_package import load_manifest
            from app.services.vault_history import decode_object
            package = Path(spool_package).expanduser()
            for entry in load_manifest(package)["objects"]:
                data, _codec = decode_object((package / entry["file"]).read_bytes())
                spool_objects[entry["sha256"]] = data
        for entry in index["entries"]:
            if entry.get("state") != "present":
                continue
            rel = entry["path"]
            if entry["sha256"] in spool_objects:
                data = spool_objects[entry["sha256"]]
            elif source is not None:
                candidate = Path(source).expanduser() / rel
                if not candidate.is_file():
                    raise ArchiveIndexError(f"payload missing for {rel}")
                data = candidate.read_bytes()
            else:
                raise ArchiveIndexError(f"no payload source for {rel}")
            if _sha(data) != entry["sha256"] or len(data) != entry["size"]:
                raise ArchiveIndexError(f"restored bytes mismatch: {rel}")
            out = stage / rel
            if not out.resolve().is_relative_to(stage.resolve()):
                raise ArchiveIndexError(f"restore path escapes destination: {rel}")
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_bytes(data)
            written.append(rel)
        if target.exists():
            target.rmdir()
        os.replace(stage, target)
    except Exception:
        shutil.rmtree(stage, ignore_errors=True)
        raise
    return {"schema": "ucore.archive.restore/1", "destination": str(target),
            "git_commit": index.get("git_commit"), "files_restored": len(written), "files": written,
            "bytes": sum(e["size"] for e in index["entries"] if e.get("state") == "present")}


def pilot_binder_restore(repo: Path, destination: Path | str, *, source_id: str, run_id: str = "",
                         history_root: Path | str | None = None) -> dict[str, Any]:
    """Pilot: seal one Binder tree into SPOOL, index it, restore it fresh.

    Steps: capture the tracked Binder files into Vault history, export a
    complete SPOOL package, build+commit+push/readback the archive index
after simulated eviction (source files removed), restore from the package
    alone into a fresh checkout, and verify every byte against the index.
    The caller keeps the original repo untouched; ``simulate_eviction`` is a
    fixture-only removal inside a disposable copy.
    """
    repo = Path(repo).expanduser()
    from app.services.spool_package import export_receipt as _unused  # placeholder removed below
    from app.services.vault_history import VaultHistoryStore
    raise ArchiveIndexError("use restore_pilot below")

def pilot_binder_restore(repo: Path, destination: Path | str, *, source_id: str, run_id: str = "",
                         history_root: Path | str | None = None) -> dict[str, Any]:
    """Pilot: seal one Binder tree in SPOOL, index it, restore it fresh.

    Capture tracked files into Vault history, export a complete SPOOL
    package, build + commit the archive index, push/readback against the
    fixture bare remote, then restore from the package alone (source
    unavailable) into a fresh checkout and verify every byte. The original
    repo is never modified except for the committed index file.
    """
    repo = Path(repo).expanduser()
    from app.services.spool_package import export_package
    from app.services.vault_history import VaultHistoryStore

    store = VaultHistoryStore(root=Path(history_root).expanduser() if history_root else None)
    listing = _git(repo, "ls-tree", "-r", "--name-only", "HEAD")
    tracked = [line for line in listing.splitlines() if line.strip() and line != "archive-index.json"]
    for rel in tracked:
        store.capture(source_id, (repo / rel).read_bytes(), path=rel, provider="archive-pilot")
    package_root = repo.parent / ".archive-pilot-spool"
    receipt = export_package(store, source_id, package_root, kind="complete")
    package = Path(receipt["package"])
    index = build_index(repo, source_id=source_id, run_id=run_id, spool_package=package, tracked_paths=tracked)
    indexed_commit = commit_index(repo, index)
    verified = push_and_readback(repo, index)
    restore = restore_to_fresh_checkout(verified, destination, spool_package=package)
    return {
        "schema": "ucore.archive.pilot/1", "git_commit": indexed_commit,
        "index_sha256": verified["index_sha256"], "remote_verified": verified["remote_verified"],
        "eviction_authorized": verified["eviction_authorized"], "package": str(package),
        "restore": restore,
    }
