"""Tests for Depot-managed Ollama model packs and host capability verdicts.

The pack lane moves multi-GB weights, so its tests stay small and honest:
a synthetic two-blob manifest is packed, verified, installed into a fake
Ollama store by hardlink, and read back through the store layout — no
network, no real weights. Capability verdicts are pure functions of
measured host numbers.
"""
from __future__ import annotations

import hashlib
import json
import tarfile
from pathlib import Path

import pytest

from app.services import depot_models as dm
from app.services.local_assistant import _capability_for


def _blob_bytes(label: str) -> bytes:
    return (label * 4096).encode()


def _fake_manifest() -> tuple[dict, dict[str, bytes]]:
    config = b'{"model_format":"gguf"}'
    model = _blob_bytes("weights")
    template = b"{{ .Prompt }}"
    digests = {
        "config": "sha256:" + hashlib.sha256(config).hexdigest(),
        "model": "sha256:" + hashlib.sha256(model).hexdigest(),
        "template": "sha256:" + hashlib.sha256(template).hexdigest(),
    }
    manifest = {
        "schemaVersion": 2,
        "mediaType": "application/vnd.docker.distribution.manifest.v2+json",
        "config": {
            "mediaType": "application/vnd.docker.container.image.v1+json",
            "digest": digests["config"],
            "size": len(config),
        },
        "layers": [
            {"mediaType": "application/vnd.ollama.image.model",
             "digest": digests["model"], "size": len(model)},
            {"mediaType": "application/vnd.ollama.image.template",
             "digest": digests["template"], "size": len(template)},
        ],
    }
    blobs = {
        digests["config"]: config,
        digests["model"]: model,
        digests["template"]: template,
    }
    return manifest, blobs


@pytest.fixture()
def pack_env(tmp_path, monkeypatch):
    depot = tmp_path / "Depot"
    depot.mkdir()
    store = tmp_path / "ollama-models"
    (store / "blobs").mkdir(parents=True)
    return depot, store


def _write_pack(depot: Path, manifest: dict, blobs: dict[str, bytes]) -> Path:
    staging = depot / "staging"
    (staging / "blobs").mkdir(parents=True)
    for digest, data in blobs.items():
        (staging / "blobs" / dm._blob_name(digest)).write_bytes(data)
    meta = {
        "schema": dm.PACK_SCHEMA,
        "model_ref": "demo:1b",
        "tag": "1b",
        "config_digest": manifest["config"]["digest"],
        "total_bytes": dm.manifest_total_bytes(manifest),
        "licence": "MIT",
        "fetched_at": dm._now(),
        "source": "test",
    }
    return dm._write_pack_tarball(staging, "demo:1b", manifest, meta)


def test_pack_roundtrip_installs_into_store_by_hardlink(pack_env):
    depot, store = pack_env
    manifest, blobs = _fake_manifest()
    packed = _write_pack(depot, manifest, blobs)
    record = dm._register_in_depot(depot, "demo:1b", packed, {
        "tag": "1b", "licence": "MIT",
    })

    assert record["id"] == "ollama-demo-1b"
    assert record["kind"] == "ollama-model"
    assert (depot / record["file_name"]).is_file()
    manifest_data = json.loads((depot / "depot_manifest.json").read_text(encoding="utf-8"))
    assert manifest_data["ollama-demo-1b"]["sha256"] == record["sha256"]

    status = dm.depot_pack_status("demo:1b", root=depot, models_root=store)
    assert status["depot_managed"] is True
    assert status["in_ollama_store"] is False

    result = dm.install_pack("demo:1b", root=depot, models_root=store)
    assert result["installed"] is True

    installed_manifest = (
        store / "manifests" / "registry.ollama.ai" / "library" / "demo" / "1b"
    )
    raw = installed_manifest.read_bytes()
    # Compact JSON: the /api/tags digest is the SHA-256 of these exact bytes.
    assert raw == json.dumps(manifest, separators=(",", ":")).encode()
    for digest, data in blobs.items():
        blob = store / "blobs" / dm._blob_name(digest)
        assert blob.read_bytes() == data

    status = dm.depot_pack_status("demo:1b", root=depot, models_root=store)
    assert status["in_ollama_store"] is True


def test_install_refuses_a_corrupt_pack(pack_env):
    depot, store = pack_env
    manifest, blobs = _fake_manifest()
    packed = _write_pack(depot, manifest, blobs)
    dm._register_in_depot(depot, "demo:1b", packed, {"tag": "1b", "licence": "MIT"})

    # Corrupt one blob inside the tarball (all blobs present, wrong bytes).
    corrupt = depot / "corrupt.tar.gz"
    with tarfile.open(corrupt, "w:gz") as tar:
        members = [
            ("manifest.json", json.dumps(manifest).encode()),
            ("pack.json", b"{}"),
        ]
        for digest in dm.manifest_digests(manifest):
            data = b"wrong-bytes" if digest == manifest["layers"][0]["digest"] else blobs[digest]
            members.append((f"blobs/{dm._blob_name(digest)}", data))
        for name, data in members:
            info = tarfile.TarInfo(name)
            info.size = len(data)
            import io

            tar.addfile(info, io.BytesIO(data))
    (depot / dm.pack_file_name("demo:1b")).write_bytes(corrupt.read_bytes())

    with pytest.raises(dm.DepotPackError, match="failed verification"):
        dm.install_pack("demo:1b", root=depot, models_root=store)
    assert not (
        store / "manifests" / "registry.ollama.ai" / "library" / "demo" / "1b"
    ).exists()


def test_verify_pack_rehashes_every_blob(pack_env):
    depot, _store = pack_env
    manifest, blobs = _fake_manifest()
    packed = _write_pack(depot, manifest, blobs)
    result = dm.verify_pack(packed)
    assert result["verified"] is True
    assert result["blobs"] == 3
    assert result["model_ref"] == "demo:1b"


def test_pack_from_installed_adopts_store_blobs(pack_env):
    depot, store = pack_env
    manifest, blobs = _fake_manifest()
    # Simulate an already-installed model in the store.
    for digest, data in blobs.items():
        (store / "blobs" / dm._blob_name(digest)).write_bytes(data)
    manifest_file = store / "manifests" / "registry.ollama.ai" / "library" / "demo" / "1b"
    manifest_file.parent.mkdir(parents=True)
    manifest_file.write_text(json.dumps(manifest, separators=(",", ":")), encoding="utf-8")

    result = dm.pack_from_installed("demo:1b", root=depot, licence="MIT", models_root=store)
    assert result["already_present"] is False
    assert (depot / dm.pack_file_name("demo:1b")).is_file()
    assert dm.depot_pack_status("demo:1b", root=depot, models_root=store)["depot_managed"] is True


def test_capability_verdicts_are_measured_not_guessed():
    host = 24 * 1024**3
    free = 120 * 1024**3
    floor = 20 * 1024**3

    fits = _capability_for("demo:8b", size_bytes=8 * 1024**3, host_bytes=host,
                           free_bytes=free, min_free_bytes=floor)
    assert fits["capable"] is True and fits["fits_memory"] is True and fits["fits_disk"] is True

    huge = _capability_for("demo:671b", size_bytes=404 * 1024**3, host_bytes=host,
                           free_bytes=free, min_free_bytes=floor)
    assert huge["capable"] is False and huge["fits_memory"] is False and huge["fits_disk"] is False

    unknown = _capability_for("demo:8b", size_bytes=None, host_bytes=host,
                              free_bytes=free, min_free_bytes=floor)
    assert unknown["capable"] is None and unknown["fits_memory"] is None

    no_host = _capability_for("demo:8b", size_bytes=8 * 1024**3, host_bytes=None,
                              free_bytes=free, min_free_bytes=floor)
    assert no_host["capable"] is None
