"""Setup Steps native CogSend actions: Snackbar only, no values out."""
import re
import sys
import types

import pytest

from app.api import setup_stories_api as api


class FakeSecrets:
    def __init__(self):
        self.data = {(api.LEGACY_ENCRYPTION_KEY, "marksmith"): "legacy-key"}

    def exists(self, ns, client):
        return (ns, client) in self.data

    def use(self, ns, client):
        return self.data[(ns, client)]

    def store(self, ns, client, value):
        self.data[(ns, client)] = value


@pytest.fixture
def fake(monkeypatch):
    fake = FakeSecrets()
    monkeypatch.setattr(api, "_secrets", lambda: fake)
    return fake


def test_migrate_encryption_key_hash_verified_original_kept(fake):
    result = api.migrate_encryption_key()
    assert result["migrated"] and result["verified"]
    assert "legacy-key" not in str(result)
    assert fake.data[(api.CANONICAL_ENCRYPTION_KEY, "feedmachine")] == "legacy-key"
    assert fake.data[(api.LEGACY_ENCRYPTION_KEY, "marksmith")] == "legacy-key"
    assert api.migrate_encryption_key()["already_in_snackbar"]


def test_save_cogsend_api_key_requires_cog_prefix(fake):
    with pytest.raises(ValueError):
        api.save_cogsend_api_key("nope")
    result = api.save_cogsend_api_key("cog_test")
    assert result == {"ok": True, "stored": api.COGSEND_API_KEY}
    assert fake.data[(api.COGSEND_API_KEY, "feedmachine")] == "cog_test"


def test_step_labels_have_no_baked_in_step_numbers(monkeypatch):
    # Titles renumber as steps complete, so labels must not carry a
    # fixed "Step N:" prefix (the wizard shows the live position).
    monkeypatch.setattr(api, "_present", lambda ns, client: False)
    labels = [s["label"] for story in api.outstanding()
              for s in story["steps"]]
    assert labels
    assert not any(re.match(r"Step \d+:", label) for label in labels)


def test_generic_secret_allowlisted(fake):
    with pytest.raises(ValueError):
        api.save_story_secret("publishsmith-wordpress", "snackbar/evil", "x")
    result = api.save_story_secret(
        "publishsmith-wordpress",
        "snackbar/publishsmith/media-studio/user", "fred")
    assert result["ok"]
    result = api.save_story_secret(
        "cline-developer", "snackbar/cline/pass/api-key", "test-key")
    assert result == {"ok": True, "stored": "snackbar/cline/pass/api-key"}


def test_collections_story_outstanding_until_fst_enabled(monkeypatch):
    # PublishSmith secrets present, CogSend key absent: no Dell pointer.
    # Collections story is macOS-only; pin platform so this also passes
    # on the Linux host (Feedmachine stories are Linux-hosted there).
    monkeypatch.setattr(api.platform, "system", lambda: "Darwin")
    monkeypatch.setattr(api, "_present",
                        lambda ns, client: "api-token" not in ns)
    monkeypatch.setattr(api, "_verified_kinds", lambda: set())
    monkeypatch.setattr(api, "_fst_collection", lambda: {"enabled": False})
    stories = api.outstanding()
    assert [s["id"] for s in stories] == ["collections-fst"]
    assert [s["kind"] for s in stories[0]["steps"]] == [
        "collections-reminders", "collections-contacts",
        "collections-notes", "collections-enable"]
    monkeypatch.setattr(api, "_fst_collection", lambda: {"enabled": True})
    assert api.outstanding() == []


def test_verify_collections_step_requires_container_and_pilot(
        monkeypatch, tmp_path):
    # Isolate verified-step state: never write the live runtime file.
    monkeypatch.setenv("SNACKBAR_COLLECTIONS_VERIFIED",
                       str(tmp_path / "verified.json"))
    monkeypatch.setattr(api, "_jxa", lambda script: {
        "container": True, "pilot": 0, "detail": "FST list found, 0 pilot"})
    assert not api.verify_collections_step("collections-reminders")["verified"]
    monkeypatch.setattr(api, "_jxa", lambda script: {
        "container": True, "pilot": 1, "detail": "FST list found, 1 pilot"})
    assert api.verify_collections_step("collections-reminders")["verified"]
    with pytest.raises(ValueError):
        api.verify_collections_step("collections-evil")


def test_enable_fst_refuses_until_all_verified(monkeypatch):
    monkeypatch.setattr(api, "verify_collections_step", lambda kind: {
        "ok": True, "kind": kind,
        "verified": kind != "collections-notes", "detail": "x"})
    result = api.enable_fst_collection()
    assert not result["ok"] and not result["enabled"]
    assert "Notes" in result["error"]


def test_verified_collections_steps_drop_out(monkeypatch, tmp_path):
    monkeypatch.setenv("SNACKBAR_COLLECTIONS_VERIFIED",
                       str(tmp_path / "verified.json"))
    monkeypatch.setattr(api, "_fst_collection", lambda: {"enabled": False})
    monkeypatch.setattr(api, "_jxa", lambda script: {
        "container": True, "pilot": 1, "detail": "ok"})
    assert api.verify_collections_step("collections-reminders")["verified"]
    kinds = [s["kind"] for s in api.collections_story()["steps"]]
    assert kinds == ["collections-contacts", "collections-notes",
                     "collections-enable"]
    # A later failed verify puts the step back.
    monkeypatch.setattr(api, "_jxa", lambda script: {
        "container": False, "pilot": 0, "detail": "gone"})
    assert not api.verify_collections_step(
        "collections-reminders")["verified"]
    kinds = [s["kind"] for s in api.collections_story()["steps"]]
    assert kinds[0] == "collections-reminders"


def test_exposed_keys_story_outstanding_until_rotated(fake, monkeypatch):
    monkeypatch.setattr(api.platform, "system", lambda: "Linux")
    # Old copy already in canonical namespace does not clear rotation.
    fake.data[("snackbar/marksmith/env/openrouter-api-key", "marksmith")] = "old"
    story = next(s for s in api.outstanding()
                 if s["id"] == "exposed-keys-rotation")
    assert len(story["steps"]) == 7
    assert all("detail" in step for step in story["steps"])
    result = api.save_story_secret(
        "exposed-keys-rotation",
        "snackbar/marksmith/env/openrouter-api-key", "new-key")
    assert result["ok"] and "new-key" not in str(result)
    assert fake.data[("snackbar/marksmith/env/openrouter-api-key",
                      "marksmith")] == "new-key"
    story = next(s for s in api.outstanding()
                 if s["id"] == "exposed-keys-rotation")
    assert len(story["steps"]) == 6
    assert not any("OpenRouter" in s["label"] for s in story["steps"])


def test_exposed_keys_decision_values_validated(fake):
    with pytest.raises(ValueError):
        api.save_story_secret("exposed-keys-rotation",
                              "snackbar/marksmith/security/ecosystem-decision",
                              "maybe")
    assert api.save_story_secret(
        "exposed-keys-rotation",
        "snackbar/marksmith/security/ecosystem-decision", "RETIRE")["ok"]
    with pytest.raises(ValueError):
        api.save_story_secret("exposed-keys-rotation",
                              "snackbar/marksmith/security/macbook-reaudit",
                              "later")
