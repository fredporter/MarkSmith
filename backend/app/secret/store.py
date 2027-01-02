"""SnackMachine secret-store broker client for MarkSmith.

SnackMachine owns secrets (macOS Keychain, namespaces
``snackbar/marksmith/<service>/<key>``, client ``marksmith``). MarkSmith
consumes through the SnackMachine broker contract (``snackbar.secrets``) and
keeps no encrypted secret file of its own.

Transition: a legacy AES-256-GCM store file, if present, is migrated into
Keychain on load (hash-verified per key, legacy files removed only after
every key verifies). Keychain needs a GUI (Aqua) session, so migration
succeeds from the LaunchAgent backend or Fred's Terminal
(``python -m app.secret.migrate``) and fails closed from SSH: the legacy
file stays untouched and reads fall back to it read-only until migration
completes. Writes always go to Keychain and raise if it is unavailable —
never to a local file.

Only secret *names* are kept locally (metadata index); values never touch
disk outside Keychain.
"""

from __future__ import annotations

import hashlib
import json
import logging
import os
import re
import subprocess
from pathlib import Path
from typing import Any

from app.core.settings import settings

log = logging.getLogger("marksmith.secret")

CLIENT = "marksmith"
SECRETS_DIR = settings.secrets_dir
INDEX_FILE = SECRETS_DIR / "secret-index.json"
LEGACY_FILE = settings.secrets_file
LEGACY_KEY_FILE = settings.secret_key_file
AUDIT_FILE = Path.home() / "Code/.udos/runtime/secret-audit.log"

# Names already registered in SnackMachine keep their canonical namespace.
NAMESPACE_OVERRIDES = {
    "GITHUB_TOKEN": "snackbar/marksmith/github/token",
    "GITHUB_WEBHOOK_SECRET": "snackbar/marksmith/github/webhook-secret",
}

KNOWN_ENV_KEYS = [
    "OPENROUTER_API_KEY", "GITHUB_TOKEN", "ANTHROPIC_API_KEY",
    "MISTRAL_API_KEY", "DEEPSEEK_API_KEY", "OPENAI_API_KEY",
    "GEMINI_API_KEY", "GROQ_API_KEY", "HUGGINGFACE_TOKEN",
    "REPLICATE_API_KEY", "COHERE_API_KEY", "AI21_API_KEY",
]


def namespace_for(name: str) -> str:
    if name in NAMESPACE_OVERRIDES:
        return NAMESPACE_OVERRIDES[name]
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    return f"snackbar/marksmith/env/{slug}"


class _SnackbarBroker:
    """Thin wrapper over the SnackMachine broker contract."""

    def _secrets(self):
        from snackbar import secrets

        return secrets

    def use(self, namespace: str) -> str:
        return self._secrets().use(namespace, CLIENT)

    def store(self, namespace: str, value: str) -> None:
        self._secrets().store(namespace, CLIENT, value)

    def exists(self, namespace: str) -> bool:
        return self._secrets().exists(namespace, CLIENT)

    def delete(self, namespace: str) -> bool:
        out = subprocess.run(
            ["security", "delete-generic-password", "-a", CLIENT, "-s", namespace],
            capture_output=True, text=True, timeout=30,
        )
        return out.returncode == 0


_broker: Any = _SnackbarBroker()


def _read_legacy() -> dict[str, str]:
    """Decrypt the legacy store read-only; {} when absent."""
    if not LEGACY_FILE.exists():
        return {}
    if not LEGACY_KEY_FILE.exists():
        raise RuntimeError("Legacy secret key missing; cannot migrate")
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM

    master = LEGACY_KEY_FILE.read_bytes()
    if len(master) == 32:
        key = master
    else:
        from cryptography.hazmat.primitives import hashes
        from cryptography.hazmat.primitives.hkdf import HKDF

        key = HKDF(algorithm=hashes.SHA256(), length=32, salt=None,
                   info=b"ucore-secret-store-v1").derive(master)
    data = LEGACY_FILE.read_bytes()
    payload = json.loads(AESGCM(key).decrypt(data[:12], data[12:], None))
    if not isinstance(payload, dict):
        raise RuntimeError("Invalid legacy secret payload")
    return {str(k): str(v) for k, v in payload.items()}


class SecretStore:
    """Broker-backed secret store; same interface callers already use."""

    def __init__(self, broker: Any = None):
        self._broker = broker or _broker
        self._names: set[str] = set()
        self._legacy: dict[str, str] = {}
        self.migration_pending = False
        self._dirty = False

    # -- index (names only) -------------------------------------------------
    def _load_index(self) -> None:
        try:
            names = json.loads(INDEX_FILE.read_text(encoding="utf-8"))
            self._names = {str(n) for n in names} if isinstance(names, list) else set()
        except (OSError, ValueError):
            self._names = set()

    def _save_index(self) -> None:
        INDEX_FILE.parent.mkdir(parents=True, exist_ok=True)
        tmp = INDEX_FILE.with_suffix(".tmp")
        tmp.write_text(json.dumps(sorted(self._names)) + "\n", encoding="utf-8")
        os.chmod(tmp, 0o600)
        os.replace(tmp, INDEX_FILE)

    # -- lifecycle ----------------------------------------------------------
    def load(self) -> None:
        self._load_index()
        self._legacy = {}
        self.migration_pending = False
        if LEGACY_FILE.exists():
            try:
                self._legacy = _read_legacy()
            except Exception as exc:
                log.error("Legacy secret store unreadable: %s", exc)
                self.migration_pending = True
                return
            if self._legacy:
                self.migration_pending = not self._migrate_legacy()

    def _migrate_legacy(self) -> bool:
        """Copy every legacy secret to Keychain, verify, remove legacy files."""
        try:
            for name, value in sorted(self._legacy.items()):
                ns = namespace_for(name)
                self._broker.store(ns, value)
                check = self._broker.use(ns)
                if hashlib.sha256(check.encode()).digest() != \
                        hashlib.sha256(value.encode()).digest():
                    raise RuntimeError(f"Verification mismatch for {name}")
                self._names.add(name)
            self._save_index()
        except Exception as exc:
            log.warning(
                "Secret migration to SnackMachine pending (GUI session required?): %s",
                exc,
            )
            return False
        LEGACY_FILE.unlink(missing_ok=True)
        LEGACY_KEY_FILE.unlink(missing_ok=True)
        self._legacy = {}
        log.info("Legacy secrets migrated to SnackMachine Keychain store")
        return True

    def reload(self) -> None:
        self.load()

    def save(self) -> None:
        """No local secret file to save; writes persist via the broker."""
        self._dirty = False

    def status(self) -> dict:
        return {
            "owner": "SnackMachine",
            "broker": "snackbar.secrets",
            "client": CLIENT,
            "count": len(self.names()),
            "migration_pending": self.migration_pending,
            "legacy_present": LEGACY_FILE.exists(),
        }

    # -- CRUD ---------------------------------------------------------------
    def names(self) -> list[str]:
        return sorted(self._names | set(self._legacy))

    @property
    def _secrets(self) -> dict[str, str]:
        """Name-only view for legacy callers that enumerate keys."""
        return {name: "" for name in self.names()}

    def get(self, key: str, default: str | None = None,
            actor: str = "system") -> str | None:
        try:
            return self._broker.use(namespace_for(key))
        except KeyError:
            pass
        except Exception as exc:
            log.warning("SnackMachine broker read failed for %s: %s", key, exc)
        if key in self._legacy:
            return self._legacy[key]
        return default

    def set(self, key: str, value: str, actor: str = "system",
            *, persist: bool = True) -> None:
        ns = namespace_for(key)
        self._broker.store(ns, value)  # raises if Keychain unavailable
        if self._broker.use(ns) != value:
            raise RuntimeError(f"Verification mismatch for {key}")
        self._names.add(key)
        self._legacy.pop(key, None)
        if persist:
            self._save_index()

    def delete(self, key: str, actor: str = "system",
               *, persist: bool = True) -> bool:
        deleted = self._broker.delete(namespace_for(key))
        was_indexed = key in self._names
        self._names.discard(key)
        if persist and was_indexed:
            self._save_index()
        if key in self._legacy:
            # Still only in the legacy file: migration must land first so
            # the delete is real, not a silent no-op.
            if self._migrate_legacy():
                self.migration_pending = False
                return self.delete(key, actor=actor, persist=persist)
            return False
        return deleted or was_indexed

    def list(self) -> list[dict]:
        rows = []
        for name in self.names():
            value = self.get(name) or ""
            masked = value[:4] + "****" if len(value) > 8 else "****"
            rows.append({"name": name, "masked": masked,
                         "namespace": namespace_for(name), "owner": "SnackMachine"})
        return rows

    def list_audit(self, limit: int = 100) -> list[dict]:
        events: list[dict] = []
        try:
            lines = AUDIT_FILE.read_text(encoding="utf-8").splitlines()
        except OSError:
            return events
        for line in reversed(lines):
            if len(events) >= limit:
                break
            try:
                event = json.loads(line)
            except ValueError:
                continue
            if isinstance(event, dict) and event.get("client") == CLIENT:
                events.append(event)
        return events

    def get_all_env_vars(self) -> dict[str, str]:
        result = {}
        for name in self.names():
            value = os.environ.get(name) or self.get(name)
            if value:
                result[name] = value
        return result

    def sync_from_env(self) -> None:
        for key in KNOWN_ENV_KEYS:
            value = os.environ.get(key)
            if value and self.get(key) is None:
                try:
                    self.set(key, value, actor="startup")
                    log.info("Imported %s from environment into SnackMachine store", key)
                except Exception as exc:
                    log.warning("Env import for %s failed closed: %s", key, exc)


_store: SecretStore | None = None


def get_store() -> SecretStore:
    global _store
    if _store is None:
        _store = SecretStore()
        _store.load()
        _store.sync_from_env()
    return _store
