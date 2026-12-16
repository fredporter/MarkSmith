from pathlib import Path

import pytest

from app.knowledge.config import (
    global_knowledge_root,
    udos_home,
    workspace_permissions,
    workspace_registry_path,
)
from app.knowledge.editions import EditionVerificationFailed


def test_mutable_state_defaults_below_udos_root(monkeypatch, tmp_path: Path):
    monkeypatch.setenv("UDOS_ROOT", str(tmp_path / "Code"))
    monkeypatch.delenv("UDOS_HOME", raising=False)

    assert udos_home() == tmp_path / "Code" / ".udos"
    assert workspace_registry_path() == (
        tmp_path / "Code" / ".udos" / "knowledge" / "vault_workspaces.json"
    )


def test_global_knowledge_defaults_to_public(monkeypatch, tmp_path: Path):
    monkeypatch.setenv("UDOS_PUBLIC_ROOT", str(tmp_path / "Public"))
    monkeypatch.delenv("UKNOWLEDGE_GLOBAL_ROOT", raising=False)

    assert global_knowledge_root() == tmp_path / "Public" / "global-knowledge"


def test_verified_active_pointer_resolves_without_env_override(monkeypatch, tmp_path: Path):
    public = tmp_path / "Public"
    root = public / "global-knowledge"
    root.mkdir(parents=True)
    monkeypatch.setenv("UDOS_PUBLIC_ROOT", str(public))
    monkeypatch.delenv("UKNOWLEDGE_GLOBAL_ROOT", raising=False)

    article = root / "survival" / "water-purification.md"
    article.parent.mkdir(parents=True)
    article.write_bytes(b"# Water purification\n\nBoil water.\n")
    import hashlib
    import json

    (root / "active.json").write_text(
        json.dumps(
            {
                "schema": "ucore-knowledge-active/1",
                "edition_id": "core-active",
                "edition": "core",
                "version": "1.0.0",
                "digest": "a" * 64,
                "files": [
                    {
                        "path": "survival/water-purification.md",
                        "sha256": hashlib.sha256(article.read_bytes()).hexdigest(),
                        "bytes": article.stat().st_size,
                    }
                ],
                "totals": {"files": 1, "bytes": article.stat().st_size},
            }
        ),
        encoding="utf-8",
    )

    assert global_knowledge_root() == root

    # Env override still wins over a verified pointer.
    override = tmp_path / "override"
    monkeypatch.setenv("UKNOWLEDGE_GLOBAL_ROOT", str(override))
    assert global_knowledge_root() == override


def test_unverified_active_pointer_fails_closed(monkeypatch, tmp_path: Path):
    public = tmp_path / "Public"
    root = public / "global-knowledge"
    root.mkdir(parents=True)
    monkeypatch.setenv("UDOS_PUBLIC_ROOT", str(public))
    monkeypatch.delenv("UKNOWLEDGE_GLOBAL_ROOT", raising=False)
    (root / "active.json").write_text('{"schema": "ucore-knowledge-active/1", "files": []}', encoding="utf-8")

    with pytest.raises(EditionVerificationFailed, match=r"active\.json:"):
        global_knowledge_root()

    # Malformed pointer JSON also fails closed by name.
    (root / "active.json").write_text("{not json", encoding="utf-8")
    with pytest.raises(EditionVerificationFailed, match=r"active\.json:"):
        global_knowledge_root()


def test_public_vaults_are_read_only(monkeypatch, tmp_path: Path):
    public = tmp_path / "Public"
    monkeypatch.setenv("UDOS_PUBLIC_ROOT", str(public))

    assert workspace_permissions(public / "global-knowledge") == "read_only"
    assert workspace_permissions(public / "addon-vault") == "read_only"
    assert workspace_permissions(tmp_path / "Vault") == "read_write"

