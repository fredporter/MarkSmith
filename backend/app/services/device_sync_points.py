"""Device sync points + per-binder Apple collections picker.

Snackbar owns device sync; MarkSmith surfaces it. Collections live in
Snackbar's collections.toml (one [[binder]] table per binder). This module
reads/writes that file and reports, per workspace and binder, the Apple
sync points (Reminders/Contacts/Notes/Mail/Calendar/Files) with live
counts and last-sync times from the consolidated record store.
"""
from __future__ import annotations

import os
import re
import tomllib
from pathlib import Path

KINDS = ("tasks", "contacts", "notes", "mail", "calendar")
LABELS = {"tasks": "Reminders", "contacts": "Contacts", "notes": "Notes",
          "mail": "Mail", "calendar": "Calendar", "files": "Files"}
_SLUG = re.compile(r"^[a-z0-9][a-z0-9-]*$")


def collections_path() -> Path:
    override = os.environ.get("SNACKBAR_COLLECTIONS_TOML")
    if override:
        return Path(override).expanduser()
    return Path.home() / "Code" / "Snackbar" / "collections.toml"


def binder_mirror_root() -> Path:
    return Path(os.environ.get("MARKSMITH_BINDER_ROOT", "~/Documents/Binder")).expanduser()


def workspaces() -> list[dict]:
    path = Path.home() / "Code" / "Feedmachine" / "workspaces.toml"
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
        rows = [{"id": w["id"], "role": w.get("role", "user")}
                for w in data.get("workspace", []) if w.get("id")]
        if rows:
            return rows
    except (OSError, tomllib.TOMLDecodeError, KeyError):
        pass
    return [{"id": "fredporter", "role": "user"},
            {"id": "fitzroysttheatre", "role": "user"},
            {"id": "wizard", "role": "wizard"}]


def read_collections(path: Path | None = None) -> list[dict]:
    path = path or collections_path()
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError):
        return []
    out = []
    for row in data.get("binder", []):
        if isinstance(row, dict) and _SLUG.match(str(row.get("slug", ""))):
            out.append({
                "slug": row["slug"],
                "reminders_list": str(row.get("reminders_list", "")),
                "contacts_group": str(row.get("contacts_group", "")),
                "notes_folder": str(row.get("notes_folder", "")),
                "enabled": bool(row.get("enabled", False)),
            })
    return out


def _toml_str(value: str) -> str:
    return '"' + value.replace("\\", "\\\\").replace('"', '\\"') + '"'


def write_collections(rows: list[dict], path: Path | None = None) -> Path:
    path = path or collections_path()
    lines = ["# Per-binder Apple collections. Create these lists/groups/folders, then enable."]
    for row in rows:
        lines += ["[[binder]]", f"slug = {_toml_str(row['slug'])}",
                  f"reminders_list = {_toml_str(row['reminders_list'])}",
                  f"contacts_group = {_toml_str(row['contacts_group'])}",
                  f"notes_folder = {_toml_str(row['notes_folder'])}",
                  f"enabled = {'true' if row['enabled'] else 'false'}"]
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".toml.tmp")
    tmp.write_text("\n".join(lines) + "\n", encoding="utf-8")
    tmp.replace(path)
    return path


def update_collection(slug: str, patch: dict, path: Path | None = None) -> dict:
    if not _SLUG.match(slug or ""):
        raise ValueError("Invalid binder slug")
    rows = read_collections(path)
    row = next((r for r in rows if r["slug"] == slug), None)
    if row is None:
        row = {"slug": slug, "reminders_list": "", "contacts_group": "",
               "notes_folder": "", "enabled": False}
        rows.append(row)
    for key in ("reminders_list", "contacts_group", "notes_folder"):
        if key in patch:
            value = str(patch[key]).strip()
            if len(value) > 120:
                raise ValueError(f"{key} too long")
            row[key] = value
    if "enabled" in patch:
        row["enabled"] = bool(patch["enabled"])
    write_collections(rows, path)
    return row


def _binder_match(kind: str, data: dict, row: dict) -> bool:
    if kind == "contacts":
        groups = data.get("groups") or []
        return bool(row["contacts_group"]) and row["contacts_group"] in groups
    if kind == "tasks":
        return bool(row["reminders_list"]) and data.get("list") == row["reminders_list"]
    if kind == "notes":
        return bool(row["notes_folder"]) and data.get("folder") == row["notes_folder"]
    return False


def _files_count(slug: str) -> int:
    root = binder_mirror_root() / slug
    if not root.is_dir():
        return 0
    return sum(1 for p in root.rglob("*") if p.is_file())


def sync_points(profile: str, store=None) -> dict:
    if store is None:
        from snackbar.connections.store import CollectionStore
        store = CollectionStore()
    collections = read_collections()
    # Every binder mirror gets a picker row, even before collections.toml.
    known = {r["slug"] for r in collections}
    root = binder_mirror_root()
    if root.is_dir():
        for child in sorted(root.iterdir()):
            if child.is_dir() and _SLUG.match(child.name) and child.name not in known:
                collections.append({"slug": child.name, "reminders_list": "",
                                    "contacts_group": "", "notes_folder": "",
                                    "enabled": False})
    connections = store.connections(profile)
    apple = next((c for c in connections if c.get("provider") == "apple"), None)
    last_sync = (apple or {}).get("health", {}).get("last_success")
    points = []
    for kind in KINDS:
        records = [r for r in store.records(profile, kind)
                   if not r["data"].get("merged_into")]
        updated = max((r.get("updated", "") for r in records), default="")
        points.append({
            "kind": kind, "label": LABELS[kind], "count": len(records),
            "last_sync": last_sync or updated or None,
            "status": "live" if records else "setup",
            "per_binder": {row["slug"]: sum(1 for r in records
                                            if _binder_match(kind, r["data"], row))
                           for row in collections},
        })
    points.append({
        "kind": "files", "label": "Files",
        "count": sum(_files_count(r["slug"]) for r in collections),
        "last_sync": last_sync, "status": "live",
        "per_binder": {r["slug"]: _files_count(r["slug"]) for r in collections},
    })
    return {"workspaces": workspaces(), "collections": collections,
            "sync_points": points, "collections_path": str(collections_path())}


def records_page(profile: str, kind: str, binder: str = "", limit: int = 60,
                 store=None) -> dict:
    if kind == "files":
        rows = []
        slugs = [binder] if binder else [r["slug"] for r in read_collections()]
        for slug in slugs:
            root = binder_mirror_root() / slug
            if root.is_dir():
                for p in sorted(root.rglob("*")):
                    if p.is_file():
                        rows.append({"id": f"{slug}/{p.relative_to(root)}",
                                     "title": p.name, "meta": slug,
                                     "updated": ""})
        return {"kind": kind, "records": rows[:limit], "total": len(rows)}
    if kind not in KINDS:
        raise ValueError("Unknown sync point kind")
    if store is None:
        from snackbar.connections.store import CollectionStore
        store = CollectionStore()
    row = next((r for r in read_collections() if r["slug"] == binder), None)
    records = [r for r in store.records(profile, kind)
               if not r["data"].get("merged_into")]
    if binder and row:
        records = [r for r in records if _binder_match(kind, r["data"], row)]
    records.sort(key=lambda r: r.get("updated", ""), reverse=True)
    out = []
    for r in records[:limit]:
        d = r["data"]
        title = d.get("title") or " ".join(
            x for x in (d.get("firstname"), d.get("lastname")) if x) or "(untitled)"
        meta = d.get("company") or d.get("status") or d.get("due") or ""
        out.append({"id": r["id"], "title": str(title), "meta": str(meta),
                    "updated": r.get("updated", "")})
    return {"kind": kind, "records": out, "total": len(records)}


def ensure_apple_scopes(profile: str, slug: str, store=None, adapter=None) -> dict:
    """Wire an enabled binder collection into the Apple connection scopes.

    collections.toml names the Apple containers; the sync engine pulls by
    native container id. Discover those ids by exact name and merge them
    into the existing Apple connection (pull-only for the new scopes), so
    enabling a collection actually syncs its Reminders list and Notes
    folder instead of only flipping the toml flag.
    """
    row = next((r for r in read_collections() if r["slug"] == slug), None)
    if not row or not row["enabled"]:
        return {"wired": False, "reason": "collection disabled"}
    if store is None:
        from snackbar.connections.store import CollectionStore
        store = CollectionStore()
    if adapter is None:
        from snackbar.connections.apple import AppleAdapter
        adapter = AppleAdapter()
    wanted = {"tasks": row["reminders_list"], "notes": row["notes_folder"],
              "contacts": row["contacts_group"]}
    found = adapter.discover({"config": {"collections": {k: {} for k in wanted}}})
    ids = {}
    for kind, name in wanted.items():
        match = next((c for c in found.get(kind, []) if c.get("title") == name), None)
        if name and not match:
            raise ValueError(f"Apple {LABELS[kind]} container {name!r} not found")
        if match:
            ids[kind] = match["id"]
    connection = next((c for c in store.connections(profile)
                       if c["provider"] == "apple"
                       and not c["config"].get("apple_binder")), None)
    config = dict(connection["config"]) if connection else {"interval": 3600}
    scopes = {k: dict(v) for k, v in config.get("collections", {}).items()}
    for kind in ("tasks", "notes"):
        if kind not in ids:
            continue
        scope = scopes.get(kind, {"direction": "pull", "filter": "all",
                                  "selection": "all", "records": []})
        scope["lists"] = sorted(set(scope.get("lists") or []) | {ids[kind]})
        scope["binder_id"] = slug
        if kind == "tasks":
            scope["local_list"] = slug
        scopes[kind] = scope
    if "contacts" in ids and "contacts" not in scopes:
        scopes["contacts"] = {"lists": [ids["contacts"]], "direction": "pull",
                              "filter": "all", "selection": "all", "records": [],
                              "binder_id": slug}
    config.update({"enabled": True, "collections": scopes})
    saved = store.configure(profile, "apple", config,
                            connection["id"] if connection else None)
    return {"wired": True, "connection": saved["id"], "ids": ids,
            "scopes": {k: scopes[k]["lists"] for k in ("tasks", "notes")
                       if k in scopes}}
