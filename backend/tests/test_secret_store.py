"""SnackMachine broker client tests: fake broker, temp index, no Keychain."""
from __future__ import annotations

import json

import pytest

from app.secret import store as store_module
from app.secret.store import SecretStore, namespace_for


class FakeBroker:
    def __init__(self):
        self.data: dict[str, str] = {}
        self.fail = False

    def use(self, namespace):
        if self.fail:
            raise RuntimeError("User interaction is not allowed")
        if namespace not in self.data:
            raise KeyError(namespace)
        return self.data[namespace]

    def store(self, namespace, value):
        if self.fail:
            raise RuntimeError("User interaction is not allowed")
        self.data[namespace] = value

    def exists(self, namespace):
        return namespace in self.data

    def delete(self, namespace):
        return self.data.pop(namespace, None) is not None


@pytest.fixture(autouse=True)
def isolated(tmp_path, monkeypatch):
    monkeypatch.setattr(store_module, "INDEX_FILE", tmp_path / "secret-index.json")
    monkeypatch.setattr(store_module, "LEGACY_FILE", tmp_path / "secrets.enc")
    monkeypatch.setattr(store_module, "LEGACY_KEY_FILE", tmp_path / ".store_key")
    monkeypatch.setattr(store_module, "AUDIT_FILE", tmp_path / "audit.log")
    return tmp_path


def make_store():
    broker = FakeBroker()
    store = SecretStore(broker=broker)
    store.load()
    return store, broker


def test_namespace_mapping():
    assert namespace_for("GITHUB_TOKEN") == "snackbar/marksmith/github/token"
    assert namespace_for("OPENROUTER_API_KEY") == \
        "snackbar/marksmith/env/openrouter-api-key"


def test_set_get_delete_via_broker():
    store, broker = make_store()
    store.set("API_KEY", "sk-test-12345")
    assert broker.data["snackbar/marksmith/env/api-key"] == "sk-test-12345"
    assert store.get("API_KEY") == "sk-test-12345"
    assert store.delete("API_KEY") is True
    assert store.get("API_KEY") is None
    assert store.delete("API_KEY") is False


def test_index_holds_names_only(isolated):
    store, _ = make_store()
    store.set("API_KEY", "sk-test-12345")
    raw = (isolated / "secret-index.json").read_text()
    assert json.loads(raw) == ["API_KEY"]
    assert "sk-test" not in raw


def test_list_masked_with_namespace():
    store, _ = make_store()
    store.set("LONG_KEY", "abcdefghijklmnop")
    rows = store.list()
    assert rows[0]["name"] == "LONG_KEY"
    assert rows[0]["masked"].startswith("abcd")
    assert rows[0]["owner"] == "SnackMachine"


def test_write_fails_closed_without_keychain():
    store, broker = make_store()
    broker.fail = True
    with pytest.raises(RuntimeError):
        store.set("API_KEY", "sk-test")
    assert store.names() == []


def _write_legacy(tmp_path, payload):
    import secrets as pysecrets

    from cryptography.hazmat.primitives.ciphers.aead import AESGCM

    key = pysecrets.token_bytes(32)
    (tmp_path / ".store_key").write_bytes(key)
    nonce = pysecrets.token_bytes(12)
    (tmp_path / "secrets.enc").write_bytes(
        nonce + AESGCM(key).encrypt(nonce, json.dumps(payload).encode(), None))


def test_legacy_migrates_and_files_removed(isolated):
    _write_legacy(isolated, {"OPENROUTER_API_KEY": "sk-or-legacy"})
    store, broker = make_store()
    assert store.migration_pending is False
    assert broker.data["snackbar/marksmith/env/openrouter-api-key"] == "sk-or-legacy"
    assert not (isolated / "secrets.enc").exists()
    assert not (isolated / ".store_key").exists()
    assert store.get("OPENROUTER_API_KEY") == "sk-or-legacy"


def test_legacy_pending_when_keychain_unavailable(isolated):
    _write_legacy(isolated, {"OPENROUTER_API_KEY": "sk-or-legacy"})
    broker = FakeBroker()
    broker.fail = True
    store = SecretStore(broker=broker)
    store.load()
    assert store.migration_pending is True
    assert (isolated / "secrets.enc").exists()  # untouched, fail closed
    assert store.get("OPENROUTER_API_KEY") == "sk-or-legacy"  # read-only fallback
    assert store.status()["owner"] == "SnackMachine"
