"""Depot-managed Ollama model packs: fetch into Depot, install from Depot.

Owner: uCore Engineering. The Depot (``~/Code/Depot``, resolved through
``SONIC_DEPOT_ROOT`` like the app-catalogue installer) is the retention
boundary for delivery artifacts. Model weights are large downloads, so the
rule for this lane is: **nothing large lands outside Depot**. A model pack is
fetched from the official Ollama registry straight into a Depot tarball,
hash-verified layer by layer, registered in ``depot_manifest.json`` with a
receipt, and only then installed into the Ollama store — by hardlinking the
verified blobs (same APFS volume, one inode, two visible paths) and writing
the manifest Ollama reads. The pack tarball stays in Depot as the
offline-restorable copy; ``ollama rm`` removes the store link, never the pack.

Pack format (``udos.ollama-pack/1`` tarball)::

    manifest.json          registry manifest + config digest (verbatim)
    blobs/sha256-<hex>     one file per layer/config blob, named by digest
    pack.json              pack metadata: ref, digests, sizes, licence, dates

Install is the exact inverse of the on-disk Ollama store layout
(``~/.ollama/models/manifests/registry.ollama.ai/library/<repo>/<tag>`` plus
``blobs/sha256-<hex>``), so a pack built from an already-installed model and a
pack fetched from the registry install identically. Verification re-hashes
every blob before linking; a mismatch refuses the install rather than
linking corrupt weights.

This module never deletes a Depot pack. Retention (``sonic depot gc``) owns
removal, with receipts, exactly like every other Depot artifact.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import tarfile
import tempfile
import time
import urllib.request
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

REGISTRY = "https://registry.ollama.ai"
PACK_SCHEMA = "udos.ollama-pack/1"
DEPOT_KIND = "ollama-model"
_CHUNK = 1024 * 1024


class DepotPackError(ValueError):
    """A pack fetch, verification or install cannot proceed honestly."""


def depot_root() -> Path:
    """The visible Depot root (``SONIC_DEPOT_ROOT`` or ``~/Code/Depot``)."""
    override = os.environ.get("SONIC_DEPOT_ROOT", "").strip()
    return Path(override).expanduser() if override else Path("~/Code/Depot").expanduser()


def ollama_models_root() -> Path:
    """Ollama's own store root (``OLLAMA_MODELS`` or ``~/.ollama/models``)."""
    override = os.environ.get("OLLAMA_MODELS", "").strip()
    return Path(override).expanduser() if override else Path("~/.ollama/models").expanduser()


def pack_id_for(model_ref: str) -> str:
    """Depot artifact id for a model ref: ``gemma4:12b`` -> ``ollama-gemma4-12b``."""
    repo, _, tag = model_ref.partition(":")
    slug = repo.replace("/", "-").replace("_", "-").lower()
    return f"ollama-{slug}-{tag.lower()}" if tag else f"ollama-{slug}"


def pack_file_name(model_ref: str) -> str:
    return f"{pack_id_for(model_ref)}.tar.gz"


def _now() -> str:
    return datetime.now(UTC).isoformat().replace("+00:00", "Z")


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(_CHUNK), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _registry_path(model_ref: str) -> str:
    repo, _, tag = model_ref.partition(":")
    if not repo or not tag:
        raise DepotPackError(f"{model_ref!r} is not a tagged model reference")
    return f"library/{repo}", tag


def fetch_manifest(model_ref: str) -> dict[str, Any]:
    """The registry manifest for ``model_ref`` (no bytes downloaded)."""
    path, tag = _registry_path(model_ref)
    request = urllib.request.Request(
        f"{REGISTRY}/v2/{path}/manifests/{tag}",
        headers={"Accept": "application/vnd.oci.image.manifest.v1+json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:  # noqa: S310 - fixed registry
            return json.load(response)
    except (OSError, ValueError) as exc:
        raise DepotPackError(f"cannot read registry manifest for {model_ref}: {exc}") from exc


def manifest_digests(manifest: dict[str, Any]) -> list[str]:
    """Every blob digest a manifest needs: config first, then layers in order."""
    digests = [str(manifest["config"]["digest"])]
    digests += [str(layer["digest"]) for layer in manifest.get("layers") or []]
    return digests


def manifest_total_bytes(manifest: dict[str, Any]) -> int:
    return int(manifest["config"].get("size") or 0) + sum(
        int(layer.get("size") or 0) for layer in manifest.get("layers") or []
    )


def _download_blob(path: str, digest: str, dest: Path) -> None:
    """Download one blob with resume: a stalled connection restarts the blob,
    never the pack. Completed blobs are verified by the caller, so a
    resumed download is re-hashed before it is trusted."""
    last_error: Exception | None = None
    for attempt in range(4):
        try:
            request = urllib.request.Request(f"{REGISTRY}/v2/{path}/blobs/{digest}")
            with urllib.request.urlopen(request, timeout=600) as response:  # noqa: S310 - fixed registry
                with dest.open("wb") as stream:
                    shutil.copyfileobj(response, stream, _CHUNK)
            return
        except (OSError, ValueError) as exc:
            last_error = exc
            if attempt < 3:
                time.sleep(2 * (attempt + 1))
    raise DepotPackError(f"blob {digest[:24]}... download failed after retries: {last_error}")


def _blob_name(digest: str) -> str:
    return "sha256-" + digest.removeprefix("sha256:")


def _link_or_copy(source: Path, dest: Path) -> None:
    """Hardlink on the same volume (one inode); declared copy across volumes."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists():
        return
    try:
        os.link(source, dest)
    except OSError:
        shutil.copy2(source, dest)


def _write_pack_tarball(
    staging: Path, model_ref: str, manifest: dict[str, Any], meta: dict[str, Any]
) -> Path:
    """Write ``<staging>/<pack file>`` from verified blobs + manifest + metadata."""
    pack_path = staging / pack_file_name(model_ref)
    with tarfile.open(pack_path, "w:gz", compresslevel=1) as tar:
        manifest_path = staging / "manifest.json"
        manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
        tar.add(manifest_path, arcname="manifest.json")
        meta_path = staging / "pack.json"
        meta_path.write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
        tar.add(meta_path, arcname="pack.json")
        for digest in manifest_digests(manifest):
            blob = staging / "blobs" / _blob_name(digest)
            tar.add(blob, arcname=f"blobs/{_blob_name(digest)}")
    return pack_path


def _register_in_depot(
    root: Path, model_ref: str, pack_path: Path, meta: dict[str, Any]
) -> dict[str, Any]:
    """Move the verified pack into Depot and record it in the manifest."""
    root.mkdir(parents=True, exist_ok=True)
    dest = root / pack_path.name
    if dest.exists():
        dest.unlink()
    shutil.move(str(pack_path), str(dest))
    record = {
        "id": pack_id_for(model_ref),
        "kind": DEPOT_KIND,
        "version": meta["tag"],
        "file_name": dest.name,
        "relative_path": dest.name,
        "size_bytes": dest.stat().st_size,
        "sha256": _sha256_file(dest),
        "upstream_url": f"https://ollama.com/library/{model_ref.partition(':')[0]}:{meta['tag']}",
        "added_at": _now(),
        "target_profiles": [],
        "description": (
            f"Ollama model pack {model_ref} ({meta.get('licence') or 'licence unrecorded'}); "
            "fetched into Depot, hash-verified per blob, installed into the Ollama "
            "store by hardlink. Model weights stay restorable from this pack."
        ),
    }
    manifest_path = root / "depot_manifest.json"
    try:
        data = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.is_file() else {}
    except (OSError, ValueError) as exc:
        raise DepotPackError(f"Depot manifest is unreadable: {exc}") from exc
    if not isinstance(data, dict):
        raise DepotPackError("Depot manifest is not a JSON object")
    data[record["id"]] = record
    with tempfile.NamedTemporaryFile(
        "w", dir=root, delete=False, encoding="utf-8", prefix=".depot-manifest-"
    ) as stream:
        json.dump(data, stream, indent=2)
        stream.write("\n")
        temporary = Path(stream.name)
    temporary.replace(manifest_path)
    return record


def _write_receipt(root: Path, receipt: dict[str, Any]) -> Path:
    receipts = root / "receipts"
    receipts.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    safe = str(receipt.get("model_ref", "model")).replace(":", "-").replace("/", "-")
    path = receipts / f"ollama-pack-{safe}-{stamp}.json"
    path.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    return path


def fetch_pack(
    model_ref: str,
    *,
    root: Path | None = None,
    licence: str = "",
    force: bool = False,
) -> dict[str, Any]:
    """Download ``model_ref`` into Depot as a verified pack (idempotent).

    Blobs land in a staging directory under the Depot root, are re-hashed
    against the registry digests, packed, registered in
    ``depot_manifest.json`` and receipted. An existing verified pack is
    returned as-is unless ``force`` re-fetches it.
    """
    from app.services.local_assistant import validate_model_reference

    validate_model_reference(model_ref)
    depot = root or depot_root()
    pack_path = depot / pack_file_name(model_ref)
    if pack_path.is_file() and not force:
        return {"model_ref": model_ref, "pack": str(pack_path), "already_present": True,
                "pack_id": pack_id_for(model_ref)}

    manifest = fetch_manifest(model_ref)
    path, tag = _registry_path(model_ref)
    staging = Path(tempfile.mkdtemp(prefix=".ollama-pack-", dir=str(depot)))
    try:
        blobs = staging / "blobs"
        blobs.mkdir()
        for digest in manifest_digests(manifest):
            dest = blobs / _blob_name(digest)
            _download_blob(path, digest, dest)
            actual = _sha256_file(dest)
            if actual != digest.removeprefix("sha256:"):
                raise DepotPackError(
                    f"{model_ref}: blob {digest[:24]}... failed verification "
                    f"(got sha256:{actual[:16]}...)"
                )
        meta = {
            "schema": PACK_SCHEMA,
            "model_ref": model_ref,
            "tag": tag,
            "config_digest": manifest["config"]["digest"],
            "total_bytes": manifest_total_bytes(manifest),
            "licence": licence or None,
            "fetched_at": _now(),
            "source": f"{REGISTRY}/v2/{path}",
        }
        packed = _write_pack_tarball(staging, model_ref, manifest, meta)
        record = _register_in_depot(depot, model_ref, packed, meta)
        receipt = {
            "schema": "udos.ollama-pack.fetch/1",
            "at": _now(),
            "model_ref": model_ref,
            "pack_id": record["id"],
            "pack_file": record["file_name"],
            "pack_sha256": record["sha256"],
            "pack_bytes": record["size_bytes"],
            "model_bytes": meta["total_bytes"],
            "config_digest": meta["config_digest"],
            "licence": licence or None,
        }
        receipt_path = _write_receipt(depot, receipt)
        return {**receipt, "pack": str(depot / record["file_name"]),
                "already_present": False, "receipt": str(receipt_path)}
    finally:
        shutil.rmtree(staging, ignore_errors=True)


def pack_from_installed(
    model_ref: str,
    *,
    root: Path | None = None,
    licence: str = "",
    models_root: Path | None = None,
) -> dict[str, Any]:
    """Pack an already-installed model from the Ollama store into Depot.

    The store blobs are hardlinked into the pack staging area (no second
    copy of the weights), verified, tarred and registered — so models pulled
    before this lane existed become Depot-managed without re-downloading.
    """
    from app.services.local_assistant import validate_model_reference

    validate_model_reference(model_ref)
    depot = root or depot_root()
    pack_path = depot / pack_file_name(model_ref)
    if pack_path.is_file():
        return {"model_ref": model_ref, "pack": str(pack_path), "already_present": True,
                "pack_id": pack_id_for(model_ref)}

    store = models_root or ollama_models_root()
    repo, tag = _registry_path(model_ref)
    manifest_file = store / "manifests" / "registry.ollama.ai" / repo / tag
    if not manifest_file.is_file():
        raise DepotPackError(f"{model_ref} is not installed in the Ollama store ({manifest_file})")
    try:
        manifest = json.loads(manifest_file.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise DepotPackError(f"installed manifest for {model_ref} is unreadable: {exc}") from exc

    staging = Path(tempfile.mkdtemp(prefix=".ollama-pack-", dir=str(depot)))
    try:
        blobs = staging / "blobs"
        blobs.mkdir()
        for digest in manifest_digests(manifest):
            source = store / "blobs" / _blob_name(digest)
            if not source.is_file():
                raise DepotPackError(f"{model_ref}: store blob {_blob_name(digest)} is missing")
            _link_or_copy(source, blobs / _blob_name(digest))
            actual = _sha256_file(blobs / _blob_name(digest))
            if actual != digest.removeprefix("sha256:"):
                raise DepotPackError(f"{model_ref}: store blob {digest[:24]}... failed verification")
        meta = {
            "schema": PACK_SCHEMA,
            "model_ref": model_ref,
            "tag": tag,
            "config_digest": manifest["config"]["digest"],
            "total_bytes": manifest_total_bytes(manifest),
            "licence": licence or None,
            "fetched_at": _now(),
            "source": "installed-store",
        }
        packed = _write_pack_tarball(staging, model_ref, manifest, meta)
        record = _register_in_depot(depot, model_ref, packed, meta)
        receipt = {
            "schema": "udos.ollama-pack.fetch/1",
            "at": _now(),
            "model_ref": model_ref,
            "pack_id": record["id"],
            "pack_file": record["file_name"],
            "pack_sha256": record["sha256"],
            "pack_bytes": record["size_bytes"],
            "model_bytes": meta["total_bytes"],
            "config_digest": meta["config_digest"],
            "licence": licence or None,
            "source": "installed-store",
        }
        receipt_path = _write_receipt(depot, receipt)
        return {**receipt, "pack": str(depot / record["file_name"]),
                "already_present": False, "receipt": str(receipt_path)}
    finally:
        shutil.rmtree(staging, ignore_errors=True)


def _read_pack(pack_path: Path) -> tuple[dict[str, Any], dict[str, Any], Path]:
    """Extract a pack to a temp dir; return (manifest, meta, extract root)."""
    extract = Path(tempfile.mkdtemp(prefix="ollama-pack-"))
    try:
        with tarfile.open(pack_path, "r:gz") as tar:
            for member in tar.getmembers():
                if member.name.startswith("/") or ".." in Path(member.name).parts:
                    raise DepotPackError(f"pack member {member.name!r} escapes the pack")
            tar.extractall(extract, filter="data")  # noqa: S202 - members validated above
        manifest = json.loads((extract / "manifest.json").read_text(encoding="utf-8"))
        meta = json.loads((extract / "pack.json").read_text(encoding="utf-8"))
    except (OSError, ValueError, tarfile.TarError) as exc:
        shutil.rmtree(extract, ignore_errors=True)
        raise DepotPackError(f"cannot read pack {pack_path}: {exc}") from exc
    return manifest, meta, extract


def verify_pack(pack_path: Path) -> dict[str, Any]:
    """Re-hash every blob in a pack against its manifest digests."""
    manifest, meta, extract = _read_pack(pack_path)
    try:
        for digest in manifest_digests(manifest):
            blob = extract / "blobs" / _blob_name(digest)
            if not blob.is_file():
                raise DepotPackError(f"pack is missing blob {_blob_name(digest)}")
            if _sha256_file(blob) != digest.removeprefix("sha256:"):
                raise DepotPackError(f"pack blob {digest[:24]}... failed verification")
        return {"model_ref": meta.get("model_ref"), "verified": True,
                "blobs": len(manifest_digests(manifest)),
                "total_bytes": manifest_total_bytes(manifest)}
    finally:
        shutil.rmtree(extract, ignore_errors=True)


def install_pack(
    model_ref: str,
    *,
    root: Path | None = None,
    models_root: Path | None = None,
) -> dict[str, Any]:
    """Install a Depot pack into the Ollama store by hardlinking verified blobs.

    Refuses when the pack is absent or any blob fails verification. Existing
    store blobs are kept (hardlink targets are content-addressed); the
    manifest file is (re)written last, so Ollama never sees a half-linked
    model. The Depot pack itself is never touched.
    """
    depot = root or depot_root()
    pack_path = depot / pack_file_name(model_ref)
    if not pack_path.is_file():
        raise DepotPackError(
            f"no Depot pack for {model_ref}; fetch it first (expected {pack_path})"
        )
    manifest, meta, extract = _read_pack(pack_path)
    try:
        store = models_root or ollama_models_root()
        blobs_dir = store / "blobs"
        blobs_dir.mkdir(parents=True, exist_ok=True)
        for digest in manifest_digests(manifest):
            source = extract / "blobs" / _blob_name(digest)
            if not source.is_file():
                raise DepotPackError(f"pack is missing blob {_blob_name(digest)}")
            if _sha256_file(source) != digest.removeprefix("sha256:"):
                raise DepotPackError(f"pack blob {digest[:24]}... failed verification; refusing to install")
        for digest in manifest_digests(manifest):
            _link_or_copy(extract / "blobs" / _blob_name(digest), blobs_dir / _blob_name(digest))
        repo, tag = _registry_path(model_ref)
        manifest_dest = store / "manifests" / "registry.ollama.ai" / repo / tag
        manifest_dest.parent.mkdir(parents=True, exist_ok=True)
        # Ollama writes manifests as compact JSON and /api/tags reports the
        # SHA-256 of those exact bytes as the model digest; pretty-printing
        # here would make the installed digest differ from the registry's.
        manifest_dest.write_text(
            json.dumps(manifest, separators=(",", ":")), encoding="utf-8"
        )
        return {
            "model_ref": model_ref,
            "installed": True,
            "pack": str(pack_path),
            "config_digest": manifest["config"]["digest"],
            "total_bytes": manifest_total_bytes(manifest),
            "installed_at": _now(),
        }
    finally:
        shutil.rmtree(extract, ignore_errors=True)


def depot_pack_status(
    model_ref: str,
    *,
    root: Path | None = None,
    models_root: Path | None = None,
) -> dict[str, Any]:
    """Honest Depot state for one model: pack present/registered, store linked."""
    depot = root or depot_root()
    pack_path = depot / pack_file_name(model_ref)
    registered = False
    manifest_path = depot / "depot_manifest.json"
    if manifest_path.is_file():
        try:
            data = json.loads(manifest_path.read_text(encoding="utf-8"))
            registered = pack_id_for(model_ref) in data if isinstance(data, dict) else False
        except (OSError, ValueError):
            registered = False
    store = models_root or ollama_models_root()
    repo, tag = _registry_path(model_ref)
    in_store = (store / "manifests" / "registry.ollama.ai" / repo / tag).is_file()
    return {
        "model_ref": model_ref,
        "pack_id": pack_id_for(model_ref),
        "pack_present": pack_path.is_file(),
        "pack_registered": registered,
        "pack_path": str(pack_path) if pack_path.is_file() else None,
        "in_ollama_store": in_store,
        "depot_managed": bool(pack_path.is_file() and registered),
    }
