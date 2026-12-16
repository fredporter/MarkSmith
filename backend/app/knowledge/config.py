"""Filesystem and permission policy for uKnowledge."""

from __future__ import annotations

import os
from pathlib import Path

from app.core.settings import settings


def udos_root() -> Path:
    """Return the detachable uDos source/runtime root."""
    explicit = os.environ.get("UDOS_ROOT")
    return Path(explicit).expanduser() if explicit else settings.udos_root


def udos_home() -> Path:
    """Return the canonical mutable ecosystem-state directory."""
    explicit = os.environ.get("UDOS_HOME")
    if explicit:
        return Path(explicit).expanduser()
    source_root = os.environ.get("UDOS_ROOT")
    if source_root:
        return Path(source_root).expanduser() / ".udos"
    return settings.udos_home


def public_root() -> Path:
    explicit = os.environ.get("UDOS_PUBLIC_ROOT")
    return Path(explicit).expanduser() if explicit else settings.public_vault_root


def user_vault_root() -> Path:
    explicit = os.environ.get("UDOS_VAULT_ROOT") or os.environ.get(
        "UDOS_USER_VAULT_ROOT"
    )
    return Path(explicit).expanduser() if explicit else settings.vault_root


def shared_root() -> Path:
    explicit = os.environ.get("UDOS_SHARED_ROOT")
    return Path(explicit).expanduser() if explicit else settings.shared_vault_root


def _verified_active_root(default: Path) -> Path:
    """Return ``default`` if its ``active.json`` pointer verifies (K03 S5).

    The pointer is trusted only after ``editions.status()`` re-hashes every
    recorded file. A present-but-unverified pointer fails closed with
    ``EditionVerificationFailed`` (named field path) instead of silently
    serving tampered canon; no pointer at all returns the default root, so
    an untouched Public tree resolves exactly as before. Lazy import avoids
    the ``config`` -> ``editions`` cycle (`editions.py` imports
    :func:`is_within` from this module).
    """
    from app.knowledge.editions import (
        ACTIVE_POINTER_NAME,
        EditionVerificationFailed,
        status,
    )

    root = Path(default).expanduser()
    if not (root / ACTIVE_POINTER_NAME).is_file():
        return root
    try:
        report = status(root)
    except Exception as exc:  # unreadable/malformed pointer: fail closed
        raise EditionVerificationFailed(f"{ACTIVE_POINTER_NAME}: unverifiable: {exc}") from exc
    active = report.get("active") if isinstance(report.get("active"), dict) else {}
    entries = active.get("files") if isinstance(active.get("files"), list) else []
    totals = active.get("totals") if isinstance(active.get("totals"), dict) else {}
    expected_bytes = sum(
        entry.get("bytes", 0)
        for entry in entries
        if isinstance(entry, dict) and isinstance(entry.get("bytes"), int)
    )
    shape_ok = (
        bool(entries)
        and totals.get("files") == len(entries)
        and totals.get("bytes") == expected_bytes
    )
    if not active or report.get("verified") is not True or not shape_ok:
        unverified = ", ".join(report.get("unverified_paths") or []) or "(no active edition)"
        raise EditionVerificationFailed(
            f"{ACTIVE_POINTER_NAME}: pointer does not verify ({unverified})"
        )
    return root


def global_knowledge_root() -> Path:
    explicit = os.environ.get("UKNOWLEDGE_GLOBAL_ROOT")
    if explicit:
        return Path(explicit).expanduser()
    return _verified_active_root(public_root() / "global-knowledge")


def workspace_registry_path() -> Path:
    return udos_home() / "knowledge" / "vault_workspaces.json"


def is_within(path: Path, root: Path) -> bool:
    """Return whether a resolved path is root itself or one of its descendants."""
    try:
        path.expanduser().resolve().relative_to(root.expanduser().resolve())
    except ValueError:
        return False
    return True


def workspace_permissions(path: str | Path) -> str:
    """Classify installed Public vaults as read-only; other vaults are writable."""
    candidate = Path(path).expanduser()
    return "read_only" if is_within(candidate, public_root()) else "read_write"
