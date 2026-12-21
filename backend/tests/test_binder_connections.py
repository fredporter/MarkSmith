"""Exercise the binder contract without launching Apple applications."""

import asyncio

import pytest

from app.core.settings import settings
from app.flow import binder_engine
from app.services.binder_links import linked_records, sheet_links
from snackbar.connections.apple import AppleAdapter
from snackbar.connections.engine import SyncEngine
from snackbar.connections.reconcile import selected
from snackbar.connections.store import CollectionStore


def apple_config(binder, kinds):
    return {
        "apple_binder": binder,
        "enabled": False,
        "collections": {
            kind: {"binder_id": binder, "lists": [binder + "-list"], "direction": "pull"}
            for kind in kinds
        },
    }


@pytest.fixture
def local(tmp_path, monkeypatch):
    vault = tmp_path / "Vault"
    monkeypatch.setattr(settings, "vault_root", vault)
    monkeypatch.setattr(binder_engine, "VAULT_ROOT", vault)
    monkeypatch.setattr(binder_engine, "BINDERS_ROOT", vault / "Binders")
    for bid in ("tour", "theatre"):
        binder_engine.create_binder(bid, bid, "test")
    monkeypatch.setenv("UFLOW_TASKS_DIR", str(tmp_path / "tasks"))
    monkeypatch.setattr("snackbar.connections.engine.platform.system", lambda: "Darwin")
    monkeypatch.setattr(SyncEngine, "project_feed", lambda *args: None)
    return CollectionStore(tmp_path / "store.sqlite3")


def test_group_memberships_and_shared_note(local):
    rows = {
        "contacts": [{"id": "native-c", "data": {"title": "Shared contact"}}],
        "notes": [{"id": "native-n", "data": {"title": "Shared note", "body": "Text"}}],
    }

    class Adapter:
        def pull(self, connection, kind, scope):
            assert scope["lists"] == [connection["config"]["apple_binder"] + "-list"]
            return rows[kind]

    engine = SyncEngine(local, {"apple": Adapter()})

    def run(c):
        result = asyncio.run(engine.sync("alice", c["id"], manual=True))
        assert result["state"] == "connected", result

    a, b = [
        local.configure("alice", "apple", apple_config(key, rows)) for key in ("tour", "theatre")
    ]
    run(a)
    run(b)
    run(a)
    assert len(local.records("alice")) == 2
    links = linked_records(local, "alice", "tour")
    assert links == linked_records(local, "alice", "theatre")
    assert not local.binder_records("bob", "tour")
    assert len(links["contacts"]) == 1
    (note,) = links["notes"]
    assert (settings.vault_root / note["path"].lstrip("/")).read_text() == "# Shared note\n\nText"
    rows["contacts"] = []
    run(a)
    assert not linked_records(local, "alice", "tour")["contacts"]
    assert len(linked_records(local, "alice", "theatre")["contacts"]) == 1
    local.configure("alice", "apple", apple_config("theatre", []), b["id"])
    assert not local.binder_records("alice", "theatre")
    assert len(local.records("alice")) == 2


def test_flagged_reminders_only(local, tmp_path):
    config = apple_config("tour", ["tasks"])
    config["collections"]["tasks"]["filter"] = "flagged"
    conn = local.configure("alice", "apple", config)

    def native(script):
        assert "r.flagged()" in script and "tour-list" in script
        return [
            {"id": str(i), "data": {"title": f"Reminder {i}", "flagged": bool(i)}} for i in (0, 1)
        ]

    engine = SyncEngine(local, {"apple": AppleAdapter(native)})
    for _ in range(2):
        result = asyncio.run(engine.sync("alice", conn["id"], manual=True))
        assert result["state"] == "connected", result
    (task,) = (tmp_path / "tasks").glob("*/*.md")
    assert "binder: tour" in task.read_text()
    assert "Reminder 1" in task.read_text()
    assert "Reminder 0" not in task.read_text()
    assert not selected({"flagged": True}, {"selection": "records", "records": []}, "1")


def test_reject_cross_binder_and_unsupported_filter(local):
    cfg = apple_config("tour", ["notes"])
    cfg["collections"]["notes"]["binder_id"] = "theatre"
    with pytest.raises(ValueError):
        local.configure("alice", "apple", cfg)
    cfg["collections"]["notes"].update(binder_id="tour", filter="flagged")
    with pytest.raises(ValueError):
        local.configure("alice", "apple", cfg)


def test_sheet_shortcuts_only(tmp_path):
    docs = tmp_path / "vault" / "docs"
    docs.mkdir(parents=True)
    documents = tmp_path / "Documents"
    documents.mkdir()
    sheet = documents / "Report one.gsheet"
    outside = tmp_path / "unrelated.gsheet"
    binary = documents / "Book.xlsx"
    for item in (sheet, outside, binary):
        item.write_bytes(b"shortcut")
    alias = documents / "alias.gsheet"
    alias.symlink_to(outside)
    (docs / "Documents.md").write_text(
        "\n".join(f"- [Book]({p.as_uri()})" for p in (sheet, outside, alias, binary, sheet))
    )
    url = "https://docs.google.com/spreadsheets/d/abc/edit"

    def opener(path, data, editor, account):
        assert (path, data, editor, account) == (sheet, b"shortcut", "spreadsheets", "")
        return url

    assert sheet_links(docs, documents, opener) == [{"title": "Report one", "url": url}]
    assert sheet_links(docs, documents, lambda *args: "https://example.org/") == []


def test_dedicated_connection_does_not_run_after_binder_removal(local):
    conn = local.configure("alice", "apple", apple_config("tour", ["contacts"]))
    with pytest.raises(ValueError):
        local.configure("alice", "apple", apple_config("tour", []))
    with pytest.raises(ValueError):
        local.configure("alice", "apple", apple_config("theatre", []), conn["id"])
    binder_engine.trash_binder("tour")
    result = asyncio.run(SyncEngine(local, {}).sync("alice", conn["id"], manual=True))
    assert result["state"] == "scope_required"


def test_binder_endpoint_returns_only_current_profile_links(local, monkeypatch):
    import json
    from types import SimpleNamespace

    from app.api import connections_api as api

    monkeypatch.setattr(api, "CollectionStore", lambda: local)
    monkeypatch.setattr(api, "profile", lambda request: "alice")
    docs = binder_engine.get_binder_documents_dir("tour")
    docs.mkdir(exist_ok=True)
    (docs / "Plan.gsheet").write_bytes(b"shortcut")
    url = "https://docs.google.com/spreadsheets/d/abc/edit"
    request = SimpleNamespace(
        match_info={"binder": "tour"}, app={"google_office_open": lambda *args: url}
    )
    other = local.configure("bob", "apple", apple_config("tour", ["contacts"]))
    contact = local.save("bob", "contacts", {"title": "Bob's contact"})
    local.replace_binder_links(
        other, "contacts", other["config"]["collections"]["contacts"], {contact["id"]}
    )
    result = asyncio.run(api.binder_links(request))
    assert result.headers["Cache-Control"] == "no-store"
    assert json.loads(result.text) == {
        "sheets": [{"title": "Plan", "url": url}],
        "contacts": [],
        "notes": [],
    }


def test_apple_deletion_tombstones_note_and_reminder(local, tmp_path, monkeypatch):
    """K04: deleted note/reminder tombstone; completed reminder and contact stay."""
    import hashlib

    from app.services import device_sync_points

    rows = {
        "notes": [{"id": "n1", "version": "v1", "data": {
            "title": "K04 pilot test — delete me", "body": "Edit",
            "folder": "FST", "source_folder_id": "folder-fst"}}],
        "tasks": [{"id": "t1", "version": "v1", "data": {
            "title": "K04 pilot test — delete me", "body": "", "flagged": False,
            "status": "todo", "due": "", "source_list_id": "list-fst", "list": "FST"}}],
        "contacts": [{"id": "c1", "version": "v1", "data": {
            "title": "Pilot Contact", "groups": ["FST"]}}],
    }

    class Adapter:
        def pull(self, connection, kind, scope):
            return rows[kind]

    engine = SyncEngine(local, {"apple": Adapter()})
    conn = local.configure("alice", "apple", {
        "enabled": True, "interval": 3600,
        "collections": {
            "notes": {"lists": ["folder-fst"], "direction": "pull", "filter": "all",
                      "selection": "all", "records": [], "binder_id": "fst"},
            "tasks": {"lists": ["list-fst"], "direction": "pull", "filter": "all",
                      "selection": "all", "records": [], "binder_id": "fst",
                      "local_list": "fst"},
            "contacts": {"lists": ["all"], "direction": "pull", "filter": "all",
                         "selection": "all", "records": [], "binder_id": "fst"},
        },
    })

    def run():
        result = asyncio.run(engine.sync("alice", conn["id"], manual=True))
        assert result["state"] == "connected", result
        return result

    def by_kind():
        return {r["kind"]: r for r in local.records("alice")}

    run()
    note = by_kind()["notes"]
    note_path = (
        settings.vault_root / "Connections"
        / hashlib.sha256(b"alice").hexdigest()[:10] / (note["id"] + ".md")
    )
    assert note_path.read_text() == "# K04 pilot test — delete me\n\nEdit"

    # Fred deletes the note, completes (not deletes) the reminder, and the
    # pilot contact leaves the group pull: only the note tombstones.
    rows["notes"] = []
    rows["contacts"] = []
    rows["tasks"] = [{"id": "t1", "version": "v2", "data": {
        **rows["tasks"][0]["data"], "status": "completed"}}]
    assert run()["deleted"] == 1
    records = by_kind()
    assert records["notes"]["data"]["deleted"] is True
    assert records["notes"]["data"]["deleted_source"] == "apple-notes"
    assert not records["tasks"]["data"].get("deleted")
    assert records["tasks"]["data"]["status"] == "completed"
    assert not records["contacts"]["data"].get("deleted")
    tombstone = note_path.read_text()
    assert "Deleted in Apple Notes" in tombstone and "Edit" not in tombstone
    assert not linked_records(local, "alice", "fst")["notes"]

    # Idempotent: the tombstone file is not re-imported as a live edit.
    assert run()["deleted"] == 0
    assert local.record("alice", note["id"])["data"]["body"] == "Edit"

    # Fred then deletes the reminder: it tombstones and counts drop.
    rows["tasks"] = []
    assert run()["deleted"] == 1
    records = by_kind()
    assert records["tasks"]["data"]["deleted"] is True
    assert records["tasks"]["data"]["status"] == "completed"
    (task_file,) = (tmp_path / "tasks").glob("*/*.md")
    assert "completed" in task_file.read_text()
    monkeypatch.setattr(device_sync_points, "read_collections", lambda path=None: [{
        "slug": "fst", "reminders_list": "FST", "contacts_group": "FST",
        "notes_folder": "FST", "enabled": True,
        **{f: "" for f in device_sync_points.MESSAGE_FIELDS.values()},
    }])
    points = {
        p["kind"]: p
        for p in device_sync_points.sync_points("alice", store=local)["sync_points"]
    }
    assert points["notes"]["per_binder"]["fst"] == 0
    assert points["tasks"]["per_binder"]["fst"] == 0
    assert points["contacts"]["per_binder"]["fst"] == 1

    # Undeleting the note in Apple clears the tombstone and restores Vault.
    rows["notes"] = [{"id": "n1", "version": "v3", "data": {
        "title": "K04 pilot test — delete me", "body": "Back",
        "folder": "FST", "source_folder_id": "folder-fst"}}]
    run()
    restored = local.record("alice", note["id"])
    assert not restored["data"].get("deleted")
    assert restored["data"]["body"] == "Back"
    assert "Back" in note_path.read_text()


def test_contact_leaving_group_unlinks_but_is_retained(local, monkeypatch):
    """K04 finish: pilot contact removed from FST group counts 0, not deleted."""
    from app.services import device_sync_points

    contact = {"id": "c1", "version": "v1", "data": {
        "title": "Pilot Contact", "groups": ["FST", "Family"],
        "source_group_ids": ["group-fst"], "source_groups": ["FST"]}}
    rows = [contact]

    class Adapter:
        def pull(self, connection, kind, scope):
            return rows

        def discover(self, connection):
            return {"contacts": [{"id": "all", "title": "All contacts"},
                                 {"id": "group-fst", "title": "FST"}]}

    engine = SyncEngine(local, {"apple": Adapter()})
    conn = local.configure("alice", "apple", {
        "enabled": True, "interval": 3600,
        "collections": {"contacts": {
            "lists": ["group-fst"], "direction": "pull", "filter": "all",
            "selection": "all", "records": [], "binder_id": "fst"}},
    })
    monkeypatch.setattr(device_sync_points, "read_collections", lambda path=None: [{
        "slug": "fst", "reminders_list": "FST", "contacts_group": "FST",
        "notes_folder": "FST", "enabled": True,
        **{f: "" for f in device_sync_points.MESSAGE_FIELDS.values()},
    }])

    def run():
        result = asyncio.run(engine.sync("alice", conn["id"], manual=True))
        assert result["state"] == "connected", result
        return result

    def fst_contacts():
        points = {p["kind"]: p for p in
                  device_sync_points.sync_points("alice", store=local)["sync_points"]}
        return points["contacts"]["count"], points["contacts"]["per_binder"]["fst"]

    run()
    assert fst_contacts() == (1, 1)

    # Removed from the FST group in Apple: unlink only, contact retained.
    rows = []
    assert run()["unlinked"] == 1
    (record,) = local.records("alice", "contacts")
    assert record["data"]["groups"] == ["Family"]
    assert record["data"]["source_groups"] == []
    assert not record["data"].get("deleted")
    assert fst_contacts() == (1, 0)
    assert run()["unlinked"] == 0  # Idempotent.

    # Rejoining the group restores membership on the next pull.
    rows = [contact]
    run()
    (record,) = local.records("alice", "contacts")
    assert record["data"]["groups"] == ["FST", "Family"]
    assert fst_contacts() == (1, 1)
