"""Depot qualification contract (Phase 4 / b1ecd): fixture checks must hold.

The live Depot is never touched: every test builds the disposable fixture in
``tmp_path`` and drives ``scripts/depot_qualify.py`` against it. The parts that
must not drift are the manifest shape (2081d), the named refusals for corrupt
bytes and wrong architecture, offline completeness reporting a missing
dependency, duplicate-safe retry, and the byte-level rollback proof.
"""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pytest

MODULE_PATH = Path(__file__).resolve().parents[2] / "scripts" / "depot_qualify.py"
spec = importlib.util.spec_from_file_location("depot_qualify", MODULE_PATH)
qualify_mod = importlib.util.module_from_spec(spec)
assert spec.loader is not None
spec.loader.exec_module(qualify_mod)
# depot_qualify imports its script siblings as top-level modules; unregister
# them so sibling test files that load their own copies (and reload as
# ``depot_adopt``) are not handed this module's registrations. qualify_mod
# keeps its own references, so nothing here needs them back.
for _sibling in ("depot_adopt", "depot_coverage", "depot_drill"):
    sys.modules.pop(_sibling, None)


def test_fixture_manifest_carries_provenance_and_full_pins(tmp_path):
    manifest = qualify_mod.build_fixture(tmp_path / "depot")

    for entry in manifest.values():
        assert entry["upstream_url"].startswith("http")
        assert len(entry["sha256"]) == 64
        assert entry["added_at"]
        assert entry["file_name"] and entry["relative_path"] and entry["size_bytes"] > 0


def test_happy_path_passes_every_check_and_writes_a_receipt(tmp_path):
    root = tmp_path / "depot"
    receipt = qualify_mod.qualify(fixture_root=root)

    assert receipt["ok"] is True
    assert receipt["schema"] == "ucore.depot.qualification/1"
    assert receipt["mint_boot_gate"] == "blocked"
    names = [check["name"] for check in receipt["checks"]]
    assert names == [
        "provenance", "digest", "corrupt_rejected", "architecture",
        "offline_completeness", "duplicate_safe_retry", "rollback", "receipt",
    ]
    assert all(check["status"] == "pass" for check in receipt["checks"])
    assert Path(receipt["receipt_path"]).is_file()
    on_disk = json.loads(Path(receipt["receipt_path"]).read_text(encoding="utf-8"))
    assert on_disk["manifest_sha256"] == receipt["manifest_sha256"]


def test_corrupt_fixture_fails_the_digest_check_not_silently(tmp_path):
    receipt = qualify_mod.qualify(fixture_root=tmp_path / "depot", corrupt=True)

    assert receipt["ok"] is False
    digest = next(c for c in receipt["checks"] if c["name"] == "digest")
    assert digest["status"] == "fail"
    assert "digest mismatch" in digest["detail"]


def test_corrupt_copy_is_refused_by_name_with_nothing_extracted(tmp_path):
    root = tmp_path / "depot"
    manifest = qualify_mod.build_fixture(root)
    host = qualify_mod.host_triple()
    entry = manifest[f"qualify-demo-{host}"]
    source = root / entry["relative_path"]
    data = bytearray(source.read_bytes())
    data[len(data) // 2] ^= 0xFF
    copy = tmp_path / "corrupted.tar.gz"
    copy.write_bytes(bytes(data))

    workdir = tmp_path / "work"
    workdir.mkdir()
    result = qualify_mod.depot_drill.restore(entry, copy, workdir)

    assert result["verified"] is False
    assert "digest mismatch" in result["detail"]
    assert not (workdir / "corrupted.tar.gz.d").exists()


def test_foreign_architecture_is_refused_and_host_architecture_is_not(tmp_path):
    manifest = qualify_mod.build_fixture(tmp_path / "depot")
    host = qualify_mod.host_triple()
    other = qualify_mod.other_triple(host)

    refusal = qualify_mod.architecture_refusal(manifest[f"qualify-demo-{other}"], host)
    assert refusal is not None and "architecture mismatch" in refusal
    assert qualify_mod.architecture_refusal(manifest[f"qualify-demo-{host}"], host) is None


def test_missing_dependency_is_reported_offline_incomplete(tmp_path):
    root = tmp_path / "depot"
    receipt = qualify_mod.qualify(fixture_root=root, missing_dep=True)

    assert receipt["ok"] is False
    offline = next(c for c in receipt["checks"] if c["name"] == "offline_completeness")
    assert offline["status"] == "fail"
    assert "qualify-absent" in offline["detail"]
    assert "not registered" in offline["detail"]


def test_rebuilding_the_fixture_is_byte_identical(tmp_path):
    first = qualify_mod.build_fixture(tmp_path / "one")
    second = qualify_mod.build_fixture(tmp_path / "two")

    assert qualify_mod.sha256_of(tmp_path / "one" / "depot_manifest.json") == \
        qualify_mod.sha256_of(tmp_path / "two" / "depot_manifest.json")
    for artifact_id, entry in first.items():
        assert qualify_mod.sha256_of(tmp_path / "one" / entry["relative_path"]) == \
            qualify_mod.sha256_of(tmp_path / "two" / entry["relative_path"])
        assert second[artifact_id]["sha256"] == entry["sha256"]


def test_rollback_restores_v1_bytes(tmp_path):
    result = qualify_mod.check_rollback(tmp_path / "depot")

    assert result["status"] == "pass", result["detail"]
    assert "2.0.0 -> 1.0.0" in result["detail"]


def test_provenance_check_names_a_missing_pin(tmp_path):
    manifest = qualify_mod.build_fixture(tmp_path / "depot")
    host = qualify_mod.host_triple()
    manifest[f"qualify-demo-{host}"]["sha256"] = "short"

    row = qualify_mod.check_provenance(manifest, host=host)

    assert row["status"] == "fail"
    assert "64-hex" in row["detail"]
