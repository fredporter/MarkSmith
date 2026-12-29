"""Device sync points + per-binder Apple collections picker.

SnackMachine owns device sync; MarkSmith surfaces it. Collections live in
SnackMachine's collections.toml (one [[binder]] table per binder). This module
reads/writes that file and reports, per workspace and binder, the Apple
sync points (Reminders/Contacts/Notes/Mail/Calendar/Files) with live
counts and last-sync times from the consolidated record store.
"""
from __future__ import annotations

import os
import re
import tomllib
from pathlib import Path

KINDS = ("tasks", "contacts", "notes", "mail", "calendar", "messages")
LABELS = {"tasks": "Reminders", "contacts": "Contacts", "notes": "Notes",
          "mail": "Mail", "calendar": "Calendar", "files": "Files",
          "messages": "Messages"}
# Per-binder message allowlists (comma-separated chat names/ids in the toml).
# Empty syncs nothing: privacy is opt-in per chat, per binder, per source.
MESSAGE_FIELDS = {"imessage": "imessage_chats", "whatsapp": "whatsapp_chats",
                  "messenger": "messenger_threads", "instagram": "instagram_threads"}
COLLECTION_FIELDS = ("reminders_list", "contacts_group", "notes_folder",
                     *MESSAGE_FIELDS.values())
_SLUG = re.compile(r"^[a-z0-9][a-z0-9-]*$")


def collections_path() -> Path:
    """Per-host collections live in collections.local.toml (gitignored in
    SnackMachine; may hold personal chat names). Tracked collections.toml is
    the shared base, read only when no local file exists."""
    override = os.environ.get("SNACKBAR_COLLECTIONS_TOML")
    if override:
        return Path(override).expanduser()
    base = Path.home() / "Code" / "SnackMachine"
    local = base / "collections.local.toml"
    return local if local.is_file() else base / "collections.toml"


def local_collections_path() -> Path:
    return Path.home() / "Code" / "SnackMachine" / "collections.local.toml"


def binder_mirror_root() -> Path:
    return Path(os.environ.get("MARKSMITH_BINDER_ROOT", "~/Documents/Binder")).expanduser()


def workspaces() -> list[dict]:
    path = Path.home() / "Code" / "FeedMaster" / "workspaces.toml"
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
                **{f: str(row.get(f, "")) for f in MESSAGE_FIELDS.values()},
                "enabled": bool(row.get("enabled", False)),
            })
    return out


def _toml_str(value: str) -> str:
    return '"' + value.replace("\\", "\\\\").replace('"', '\\"') + '"'


def write_collections(rows: list[dict], path: Path | None = None) -> Path:
    # Saves go to the per-host local file, never the tracked base.
    if path is None:
        override = os.environ.get("SNACKBAR_COLLECTIONS_TOML")
        path = Path(override).expanduser() if override else local_collections_path()
    lines = ["# Per-binder Apple collections. Create these lists/groups/folders, then enable."]
    for row in rows:
        lines += ["[[binder]]", f"slug = {_toml_str(row['slug'])}",
                  f"reminders_list = {_toml_str(row['reminders_list'])}",
                  f"contacts_group = {_toml_str(row['contacts_group'])}",
                  f"notes_folder = {_toml_str(row['notes_folder'])}",
                  *[f"{f} = {_toml_str(row.get(f, ''))}" for f in MESSAGE_FIELDS.values()],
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
               "notes_folder": "", "enabled": False,
               **{f: "" for f in MESSAGE_FIELDS.values()}}
        rows.append(row)
    for key in COLLECTION_FIELDS:
        if key in patch:
            value = str(patch[key]).strip()
            if len(value) > 1000:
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
    if kind == "messages":
        field = MESSAGE_FIELDS.get(str(data.get("source", "")), "")
        if not field:
            return False
        allowed = [v.strip() for v in row.get(field, "").split(",") if v.strip()]
        return bool(allowed) and (data.get("chat_id") in allowed
                                  or data.get("chat_name") in allowed
                                  or data.get("binder") == row["slug"])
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
                                    "enabled": False,
                                    **{f: "" for f in MESSAGE_FIELDS.values()}})
    connections = store.connections(profile)
    apple = next((c for c in connections if c.get("provider") == "apple"), None)
    last_sync = (apple or {}).get("health", {}).get("last_success")
    points = []
    for kind in KINDS:
        records = [r for r in store.records(profile, kind)
                   if not r["data"].get("merged_into")
                   and not r["data"].get("deleted")]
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
               if not r["data"].get("merged_into")
               and not r["data"].get("deleted")]
    if binder and row:
        records = [r for r in records if _binder_match(kind, r["data"], row)]
    records.sort(key=lambda r: r.get("updated", ""), reverse=True)
    out = []
    for r in records[:limit]:
        d = r["data"]
        title = d.get("title") or " ".join(
            x for x in (d.get("firstname"), d.get("lastname")) if x) or "(untitled)"
        meta = (d.get("source") or d.get("company") or d.get("status")
                or d.get("due") or d.get("sender") or "")
        flags = d.get("flags") or []
        important = bool(flags or d.get("vip") or d.get("starred")
                         or d.get("important"))
        out.append({"id": r["id"], "title": str(title), "meta": str(meta),
                    "updated": r.get("updated", ""), "flags": flags,
                    "vip": bool(d.get("vip")), "starred": bool(d.get("starred")),
                    "important": important})
    return {"kind": kind, "records": out, "total": len(records)}


def ensure_apple_scopes(profile: str, slug: str, store=None, adapter=None) -> dict:
    """Wire an enabled binder collection into the Apple connection scopes.

    collections.toml names the Apple containers; the sync engine pulls by
    native container id. Discover those ids by exact name and merge them
    into the existing Apple connection (pull-only for the new scopes), so
    enabling a collection actually syncs its Reminders list and Notes
    folder and Contacts group instead of only flipping the toml flag.
    A legacy contacts "all" scope is narrowed to enabled binder groups,
    so sync does not re-check every contact on each run.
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
    for kind in ("tasks", "notes", "contacts"):
        if kind not in ids:
            continue
        scope = scopes.get(kind, {"direction": "pull", "filter": "all",
                                  "selection": "all", "records": []})
        existing = set(scope.get("lists") or [])
        if kind == "contacts":
            existing.discard("all")
        scope["lists"] = sorted(existing | {ids[kind]})
        scope["binder_id"] = slug
        if kind == "tasks":
            scope["local_list"] = slug
        scopes[kind] = scope
    chats = [v.strip() for v in row.get("imessage_chats", "").split(",") if v.strip()]
    if chats:
        scopes["messages"] = {"lists": chats, "direction": "pull",
                              "filter": "all", "selection": "all", "records": [],
                              "binder_id": slug}
    config.update({"enabled": True, "collections": scopes})
    saved = store.configure(profile, "apple", config,
                            connection["id"] if connection else None)
    return {"wired": True, "connection": saved["id"], "ids": ids,
            "scopes": {k: scopes[k]["lists"] for k in ("tasks", "notes", "contacts", "messages")
                       if k in scopes}}
