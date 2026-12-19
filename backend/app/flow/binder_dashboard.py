"""Binder-bundled dashboard: config and data live inside the binder folder.

A binder opts in with a ``dashboard`` object in its ``binder.json`` (and a
human-readable ``DASHBOARD.md`` beside it). MarkSmith renders the dashboard
at the top of the binder view; nothing is copied into a separate app, so the
dashboard travels with the binder and reads the binder's own operating
files (TASKS.md, CONTACTS.md, docs/, mirror _imports/) live.

Config shape (all optional except ``enabled``)::

    "dashboard": {
      "enabled": true,
      "title": "FST dashboard",
      "shows": [{"name": "Grindr The Opera", "detail": "Melbourne from 22 Jan"}],
      "widgets": ["shows", "tasks", "forecast", "documents", "contacts", "imports"]
    }

Binders without config get the default widget set when they carry operating
files, so FST / Baby Shark work before seeding and any binder can opt out
with ``{"enabled": false}``.
"""
from __future__ import annotations

import json
import re
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from app.flow import binder_engine

DEFAULT_WIDGETS = ["shows", "tasks", "forecast", "documents", "contacts", "imports"]
OPERATING_FILES = ["BINDER.md", "DASHBOARD.md", "TASKS.md", "CONTACTS.md", "DOCS.md", "RESEARCH.md"]
_TASK_RE = re.compile(r"^\s*-\s*\[( |x|X)\]\s+(.*\S)\s*$")
_LINK_RE = re.compile(r"\[([^\]]+)\]\([^)]*\)")


def _clean_markdown(text: str, limit: int = 140) -> str:
    text = _LINK_RE.sub(r"\1", text)
    text = re.sub(r"[*_`#>]", "", text).strip()
    return text if len(text) <= limit else text[: limit - 1].rstrip() + "…"


def _frontmatter_value(text: str, key: str) -> str:
    if not text.startswith("---"):
        return ""
    head = text.split("---", 2)[1] if text.count("---") >= 2 else ""
    match = re.search(rf"^{key}:\s*\"?([^\"\n]+)\"?\s*$", head, re.MULTILINE)
    return match.group(1).strip() if match else ""


def _doc_title(path: Path) -> str:
    try:
        text = path.read_text(encoding="utf-8", errors="ignore")[:4000]
    except OSError:
        return path.stem
    title = _frontmatter_value(text, "title")
    if title:
        return title
    heading = re.search(r"^#\s+(.+)$", text, re.MULTILINE)
    return heading.group(1).strip() if heading else path.stem


def _tasks(bdir: Path) -> dict[str, Any]:
    path = bdir / "TASKS.md"
    open_items: list[str] = []
    done = 0
    if path.is_file():
        for line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
            match = _TASK_RE.match(line)
            if not match:
                continue
            if match.group(1).lower() == "x":
                done += 1
            else:
                open_items.append(_clean_markdown(match.group(2)))
    return {"open": len(open_items), "done": done, "next": open_items[:5]}


def _contacts(bdir: Path) -> dict[str, Any]:
    path = bdir / "CONTACTS.md"
    count = 0
    if path.is_file():
        for line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
            stripped = line.strip()
            if not stripped.startswith("|") or "---" in stripped:
                continue
            cells = [c.strip() for c in stripped.strip("|").split("|")]
            if cells and cells[0].lower() not in {"contact", "name", ""}:
                count += 1
    return {"count": count}


def _documents(bdir: Path) -> tuple[dict[str, Any], dict[str, Any]]:
    docs_dir = bdir / "docs"
    files = []
    if docs_dir.is_dir():
        files = [p for p in docs_dir.glob("*.md") if p.is_file() and not p.is_symlink()]
    files.sort(key=lambda p: p.stat().st_mtime, reverse=True)
    recent = [
        {
            "title": _doc_title(p),
            "filename": p.name,
            "updated": datetime.fromtimestamp(p.stat().st_mtime, UTC).isoformat(),
        }
        for p in files[:5]
    ]
    forecast = next(
        (item for item in recent if "forecast" in (item["title"] + item["filename"]).lower()),
        None,
    )
    if forecast is None:
        for p in files:
            if "forecast" in p.name.lower():
                forecast = {
                    "title": _doc_title(p),
                    "filename": p.name,
                    "updated": datetime.fromtimestamp(p.stat().st_mtime, UTC).isoformat(),
                }
                break
    return {"count": len(files), "recent": recent}, {"latest": forecast}


def _imports(meta: dict[str, Any], bdir: Path) -> dict[str, Any]:
    candidates = [bdir / "_imports"]
    source = meta.get("source_path")
    if isinstance(source, str) and source:
        candidates.append(Path(source).expanduser() / "_imports")
    # Vault _imports may exist but be empty while the mirror holds the raw
    # layer; use whichever candidate actually has files.
    candidates.sort(
        key=lambda f: sum(1 for p in f.iterdir() if p.is_file()) if f.is_dir() else -1,
        reverse=True,
    )
    for folder in candidates:
        if folder.is_dir():
            files = [p for p in folder.iterdir() if p.is_file() and not p.name.startswith(".")]
            files.sort(key=lambda p: p.stat().st_mtime, reverse=True)
            return {
                "count": len(files),
                "latest": files[0].name if files else None,
                "updated": (
                    datetime.fromtimestamp(files[0].stat().st_mtime, UTC).isoformat()
                    if files else None
                ),
            }
    return {"count": 0, "latest": None, "updated": None}


def get_binder_dashboard(binder_id: str) -> dict[str, Any]:
    """Dashboard payload for one binder; raises FileNotFoundError if absent."""
    bdir = binder_engine._existing_binder_dir(binder_id)
    meta = json.loads((bdir / "binder.json").read_text(encoding="utf-8"))
    config = meta.get("dashboard") if isinstance(meta.get("dashboard"), dict) else {}
    has_operating = any((bdir / name).is_file() for name in OPERATING_FILES[2:])
    enabled = config.get("enabled", has_operating)
    widgets = config.get("widgets") if isinstance(config.get("widgets"), list) else DEFAULT_WIDGETS
    widgets = [w for w in widgets if w in DEFAULT_WIDGETS] or DEFAULT_WIDGETS
    documents, forecast = _documents(bdir)
    shows = config.get("shows") if isinstance(config.get("shows"), list) else []
    shows = [
        {"name": str(s.get("name", "")), "detail": str(s.get("detail", ""))}
        for s in shows if isinstance(s, dict) and s.get("name")
    ]
    return {
        "binder_id": binder_id,
        "title": str(config.get("title") or f"{meta.get('title', binder_id)} dashboard"),
        "enabled": bool(enabled),
        "bundled": bool(config),
        "widgets": widgets,
        "shows": shows,
        "tasks": _tasks(bdir),
        "contacts": _contacts(bdir),
        "documents": documents,
        "forecast": forecast,
        "imports": _imports(meta, bdir),
        "operating_files": [
            {
                "name": name,
                "present": (bdir / name).is_file(),
                "updated": (
                    datetime.fromtimestamp((bdir / name).stat().st_mtime, UTC).isoformat()
                    if (bdir / name).is_file() else None
                ),
            }
            for name in OPERATING_FILES
        ],
    }
