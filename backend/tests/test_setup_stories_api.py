"""Setup Steps native CogSend actions: Snackbar only, no values out."""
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


def test_generic_secret_allowlisted(fake):
    with pytest.raises(ValueError):
        api.save_story_secret("publishsmith-wordpress", "snackbar/evil", "x")
    result = api.save_story_secret(
        "publishsmith-wordpress",
        "snackbar/publishsmith/media-studio/user", "fred")
    assert result["ok"]
