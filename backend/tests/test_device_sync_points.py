from app.services.device_sync_points import (
    read_collections,
    records_page,
    sync_points,
    update_collection,
)


class FakeStore:
    def connections(self, profile):
        return [{"provider": "apple", "health": {"last_success": "2026-12-18T10:38:54+00:00"}}]

    def records(self, profile, kind):
        data = {
            "tasks": [{"id": "t1", "updated": "2026-12-18", "data": {"title": "Call venue", "list": "FST", "status": "open"}}],
            "contacts": [{"id": "c1", "updated": "2026-12-17", "data": {"firstname": "Ada", "lastname": "Lovelace", "company": "FST", "groups": ["FST"], "emails": ["a@example.com"]}}],
        }
        return data.get(kind, [])


def test_collections_picker_writes_toml(tmp_path):
    path = tmp_path / "collections.toml"
    row = update_collection("fst", {"enabled": True, "reminders_list": "FST",
                                    "contacts_group": "FST", "notes_folder": "FST"}, path)
    assert row["enabled"] is True
    assert read_collections(path) == [row]
    update_collection("fst", {"enabled": False}, path)
    assert read_collections(path)[0]["enabled"] is False
    assert read_collections(path)[0]["reminders_list"] == "FST"


def test_sync_points_counts_and_last_sync(tmp_path, monkeypatch):
    monkeypatch.setenv("SNACKBAR_COLLECTIONS_TOML", str(tmp_path / "collections.toml"))
    monkeypatch.setenv("MARKSMITH_BINDER_ROOT", str(tmp_path / "Binder"))
    update_collection("fst", {"enabled": True, "reminders_list": "FST", "contacts_group": "FST"})
    payload = sync_points("default", FakeStore())
    by_kind = {p["kind"]: p for p in payload["sync_points"]}
    assert by_kind["tasks"]["count"] == 1
    assert by_kind["tasks"]["per_binder"]["fst"] == 1
    assert by_kind["contacts"]["last_sync"].startswith("2026-12-18")
    assert {w["id"] for w in payload["workspaces"]} >= {"fredporter", "wizard"}


def test_records_page_real_records_no_contact_details(tmp_path, monkeypatch):
    monkeypatch.setenv("SNACKBAR_COLLECTIONS_TOML", str(tmp_path / "collections.toml"))
    page = records_page("default", "contacts", store=FakeStore())
    assert page["total"] == 1
    assert page["records"][0]["title"] == "Ada Lovelace"
    assert "emails" not in str(page)


def test_ensure_apple_scopes_wires_reminders_notes_and_contacts(tmp_path, monkeypatch):
    from app.services.device_sync_points import ensure_apple_scopes
    monkeypatch.setenv("SNACKBAR_COLLECTIONS_TOML", str(tmp_path / "collections.toml"))
    update_collection("fst", {"enabled": True, "reminders_list": "FST",
                              "contacts_group": "FST", "notes_folder": "FST"})
    class Store:
        saved = None
        def connections(self, profile):
            return [{"id": "apple1", "provider": "apple", "config": {
                "enabled": True, "interval": 3600, "collections": {
                    "tasks": {"lists": [], "direction": "pull"},
                    "contacts": {"lists": ["all"], "direction": "pull"}}}}]
        def configure(self, profile, provider, config, cid=None):
            Store.saved = (profile, provider, config, cid)
            return {"id": cid}
    class Adapter:
        def discover(self, connection):
            return {"tasks": [{"id": "list1", "title": "FST"}],
                    "notes": [{"id": "folder1", "title": "FST"}],
                    "contacts": [{"id": "group1", "title": "FST"}]}
    result = ensure_apple_scopes("default", "fst", Store(), Adapter())
    assert result["scopes"] == {"tasks": ["list1"], "notes": ["folder1"],
                                "contacts": ["group1"]}
    contacts = Store.saved[2]["collections"]["contacts"]
    assert contacts["lists"] == ["group1"]
    assert contacts["binder_id"] == "fst"


def test_message_allowlists_roundtrip_and_match(tmp_path, monkeypatch):
    from app.services.device_sync_points import _binder_match
    path = tmp_path / "collections.toml"
    row = update_collection("fst", {"enabled": True, "imessage_chats": "David Venn",
                                    "whatsapp_chats": "FST group"}, path)
    assert read_collections(path)[0]["whatsapp_chats"] == "FST group"
    assert _binder_match("messages", {"source": "imessage", "chat_name": "David Venn"}, row)
    assert not _binder_match("messages", {"source": "imessage", "chat_name": "Someone"}, row)
    assert not _binder_match("messages", {"source": "instagram", "chat_name": "FST group"}, row)


def test_records_page_important_flags_vip_no_body(tmp_path, monkeypatch):
    monkeypatch.setenv("SNACKBAR_COLLECTIONS_TOML", str(tmp_path / "collections.toml"))
    class Store:
        def connections(self, profile): return []
        def records(self, profile, kind):
            return [{"id": "m1", "updated": "2026-12-19", "data": {
                "title": "FST group", "source": "whatsapp", "body": "secret",
                "flags": ["red"], "vip": True}}]
    page = records_page("default", "messages", store=Store())
    assert page["records"][0]["important"] is True
    assert page["records"][0]["vip"] is True
    assert "secret" not in str(page)


def test_local_collections_preferred_over_tracked_base(tmp_path, monkeypatch):
    import app.services.device_sync_points as dsp
    base = tmp_path / "Code" / "SnackMachine"
    base.mkdir(parents=True)
    (base / "collections.toml").write_text(
        '[[binder]]\nslug = "fst"\nenabled = false\n')
    (base / "collections.local.toml").write_text(
        '[[binder]]\nslug = "fst"\nenabled = true\n')
    monkeypatch.delenv("SNACKBAR_COLLECTIONS_TOML", raising=False)
    monkeypatch.setattr(dsp.Path, "home", classmethod(lambda cls: tmp_path))
    assert dsp.collections_path() == base / "collections.local.toml"
    assert dsp.read_collections()[0]["enabled"] is True
