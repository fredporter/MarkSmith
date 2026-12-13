"""Depot-first artifact resolution in scripts/install_nanocoder.sh.

Refusal paths run anywhere against tmp fixtures. The happy paths need the
real pinned bytes, so they copy them from the live Depot / legacy cache when
present and skip otherwise. Every run uses --resolve-only: no install, no
npm fetch, no network.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
INSTALLER = REPO_ROOT / "scripts" / "install_nanocoder.sh"
PIN = re.search(
    r'^EXPECTED_SHA256="([0-9a-f]{64})"', INSTALLER.read_text(encoding="utf-8"), re.MULTILINE
).group(1)  # type: ignore[union-attr]

REAL_DEPOT = Path(os.environ.get("SONIC_DEPOT_ROOT", "~/Code/Depot")).expanduser()
REAL_ARCHIVE_NAME = "nanocollective-nanocoder-1.30.0.tgz"
REAL_ARCHIVE = REAL_DEPOT / REAL_ARCHIVE_NAME


def run_resolve(depot: Path, udos_home: Path) -> subprocess.CompletedProcess:
    env = dict(os.environ)
    env.pop("SONIC_DEPOT_ROOT", None)
    env.pop("NANOCODER_DEPOT_ROOT", None)
    env["SONIC_DEPOT_ROOT"] = str(depot)
    env["UDOS_HOME"] = str(udos_home)
    return subprocess.run(
        ["bash", str(INSTALLER), "--resolve-only"],
        capture_output=True, text=True, env=env, cwd=REPO_ROOT, timeout=300,
    )


def fixture_depot(
    tmp_path: Path,
    *,
    relative_path: str = "artifact.tgz",
    manifest_sha: str = PIN,
    payload: bytes = b"corrupt-bytes",
    file_rel: str | None = "artifact.tgz",
    wrap: bool = False,
) -> tuple[Path, Path]:
    """A tmp Depot registering id ``nanocoder``; bytes are unpinned by default."""
    depot = tmp_path / "Depot"
    depot.mkdir(parents=True)
    if file_rel is not None:
        target = depot / file_rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(payload)
    entry = {
        "id": "nanocoder", "kind": "installer", "version": "1.30.0",
        "file_name": Path(relative_path).name, "relative_path": relative_path,
        "sha256": manifest_sha, "size_bytes": len(payload),
        "upstream_url": "", "added_at": "", "target_profiles": [], "description": "",
    }
    manifest = {"artifacts": {"nanocoder": entry}} if wrap else {"nanocoder": entry}
    (depot / "depot_manifest.json").write_text(json.dumps(manifest) + "\n", encoding="utf-8")
    udos_home = tmp_path / "udos"
    udos_home.mkdir(parents=True)
    return depot, udos_home


def test_corrupt_depot_bytes_are_refused(tmp_path):
    """Manifest claims the pin but the bytes differ: verify_archive refuses."""
    depot, udos_home = fixture_depot(tmp_path)
    result = run_resolve(depot, udos_home)
    assert result.returncode == 1
    assert "artifact hash mismatch" in result.stderr


def test_manifest_repoint_away_from_pin_is_refused(tmp_path):
    """An id repointed at different bytes (honest digest) still fails: pin wins."""
    depot, udos_home = fixture_depot(
        tmp_path, manifest_sha=hashlib.sha256(b"other-bytes").hexdigest(),
    )
    result = run_resolve(depot, udos_home)
    assert result.returncode == 1
    assert "Depot manifest and installer pin disagree" in result.stderr


def test_relative_path_escape_is_refused(tmp_path):
    (tmp_path / "outside.tgz").write_bytes(b"escape")
    depot, udos_home = fixture_depot(
        tmp_path, relative_path="../outside.tgz", file_rel=None,
    )
    result = run_resolve(depot, udos_home)
    assert result.returncode == 1
    assert "escapes the Depot root" in result.stderr


def test_registered_but_missing_file_is_refused(tmp_path):
    depot, udos_home = fixture_depot(tmp_path, file_rel=None)
    result = run_resolve(depot, udos_home)
    assert result.returncode == 1
    assert "registered but missing" in result.stderr


def test_missing_manifest_and_missing_legacy_exits_3(tmp_path):
    depot = tmp_path / "Depot"
    depot.mkdir(parents=True)
    udos_home = tmp_path / "udos"
    udos_home.mkdir(parents=True)
    result = run_resolve(depot, udos_home)
    assert result.returncode == 3
    assert "No retained NanoCoder artifact" in result.stderr


def test_wrapped_manifest_is_parsed(tmp_path):
    """The {"artifacts": ...} wrapper resolves, then byte verification refuses."""
    depot, udos_home = fixture_depot(tmp_path, wrap=True)
    result = run_resolve(depot, udos_home)
    assert result.returncode == 1
    assert "artifact hash mismatch" in result.stderr

def test_valid_depot_lane_resolves_and_verifies(tmp_path):
    if not REAL_ARCHIVE.is_file() or hashlib.sha256(REAL_ARCHIVE.read_bytes()).hexdigest() != PIN:
        pytest.skip("real pinned Depot archive not present on this machine")
    depot = tmp_path / "Depot"
    depot.mkdir(parents=True)
    shutil.copyfile(REAL_ARCHIVE, depot / REAL_ARCHIVE_NAME)
    entry = {
        "id": "nanocoder", "kind": "installer", "version": "1.30.0",
        "file_name": REAL_ARCHIVE_NAME, "relative_path": REAL_ARCHIVE_NAME,
        "sha256": PIN, "size_bytes": REAL_ARCHIVE.stat().st_size,
    }
    (depot / "depot_manifest.json").write_text(
        json.dumps({"nanocoder": entry}) + "\n", encoding="utf-8"
    )
    udos_home = tmp_path / "udos"
    udos_home.mkdir(parents=True)

    result = run_resolve(depot, udos_home)

    assert result.returncode == 0, result.stderr
    assert "Archive lane:    depot" in result.stdout
    assert str(depot) in result.stdout
    assert PIN in result.stdout


def test_legacy_fallback_warns_loudly(tmp_path):
    legacy_home = Path(os.environ.get("UDOS_HOME", "~/Code/.udos")).expanduser()
    legacy_archive = legacy_home / "vendor/artifacts/nanocoder" / REAL_ARCHIVE_NAME
    if not legacy_archive.is_file() or hashlib.sha256(legacy_archive.read_bytes()).hexdigest() != PIN:
        pytest.skip("legacy cache not present on this machine")
    depot = tmp_path / "Depot"
    depot.mkdir(parents=True)
    (depot / "depot_manifest.json").write_text("{}\n", encoding="utf-8")
    udos_home = tmp_path / "udos"
    cache = udos_home / "vendor/artifacts/nanocoder"
    cache.mkdir(parents=True)
    shutil.copyfile(legacy_archive, cache / REAL_ARCHIVE_NAME)

    result = run_resolve(depot, udos_home)

    assert result.returncode == 0, result.stderr
    assert "Archive lane:    legacy" in result.stdout
    assert "falling back to the legacy UDOS_HOME cache" in result.stderr
