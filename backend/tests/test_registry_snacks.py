from app.api.registry_api import skills, snacks

def test_snacks_registered_as_device_skills():
    device = skills()["device"]
    ids = {d["id"] for d in device}
    assert {"apple-contacts-sync", "apple-intelligence-shortcuts", "snackbar-secret-store"} <= ids
    assert all(d["owner"] == "Snackbar" for d in snacks())

def test_snack_kinds_cover_sync_intelligence_device():
    assert {s["kind"] for s in snacks()} == {"apple-sync", "apple-intelligence", "device"}
