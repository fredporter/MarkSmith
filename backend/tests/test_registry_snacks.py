from app.api import registry_api
from app.api.registry_api import skills, snacks


def test_snacks_registered_as_device_skills():
    device = skills()["device"]
    ids = {d["id"] for d in device}
    assert {"apple-contacts-sync", "apple-intelligence-shortcuts", "snackbar-secret-store"} <= ids
    assert all(d["owner"] == "SnackMachine" for d in snacks())

def test_snack_kinds_cover_sync_intelligence_device():
    assert {s["kind"] for s in snacks()} == {"apple-sync", "apple-intelligence", "device"}


def _probe_env(monkeypatch, clipboard=None, files=None, shortcuts=(),
               enabled=()):
    monkeypatch.setattr(registry_api.platform, "system", lambda: "Darwin")
    monkeypatch.setattr(registry_api, "_clipboard_evidence",
                        lambda: clipboard)
    monkeypatch.setattr(registry_api, "_files_evidence", lambda: files)
    monkeypatch.setattr(registry_api, "_shortcuts_evidence",
                        lambda: list(shortcuts))
    monkeypatch.setattr(registry_api, "_collections_evidence",
                        lambda: list(enabled))
    registry_api._probe_cache.update(at=0.0, value={})


def test_probes_upgrade_only_with_evidence(monkeypatch):
    _probe_env(monkeypatch, clipboard="capture on, 3 item(s) buffered",
               files="9 file(s) in binder mirrors",
               shortcuts=registry_api.AI_SHORTCUTS, enabled=["fst"])
    by_id = {s["id"]: s for s in snacks()}
    assert by_id["snackbar-clipboard"]["status"] == "live"
    assert "3 item" in by_id["snackbar-clipboard"]["evidence"]
    assert by_id["apple-files-sync"]["status"] == "live"
    assert by_id["apple-intelligence-shortcuts"]["status"] == "live"
    # Writing stays setup until Show Result is removed headless.
    assert by_id["apple-intelligence-writing"]["status"] == "setup"
    assert "Show Result" in by_id["apple-intelligence-writing"]["evidence"]
    assert by_id["snackbar-collections"]["status"] == "live"
    assert by_id["apple-reminders-sync"]["status"] == "live"
    # Planned skills are never upgraded by probes.
    assert by_id["apple-notes-sync"]["status"] == "planned"


def test_probes_fail_soft_to_declared(monkeypatch):
    _probe_env(monkeypatch)
    by_id = {s["id"]: s for s in snacks()}
    assert by_id["snackbar-clipboard"]["status"] == "setup"
    assert by_id["apple-files-sync"]["status"] == "setup"
    assert by_id["apple-intelligence-shortcuts"]["status"] == "setup"
    assert "evidence" not in by_id["snackbar-clipboard"]


def test_probes_off_on_linux(monkeypatch):
    monkeypatch.setattr(registry_api.platform, "system", lambda: "Linux")
    assert registry_api.probe_snacks() == {}
