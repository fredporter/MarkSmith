"""K12: archive/corpus reconciliation crosswalk (read-only, dry-run).

Fixtures are synthetic plates in ``tmp_path`` plus tmp Vault/Shared roots for
the live-ref lane; the committed ``config/corpus_reconciliation.json`` is
verified against a fresh rebuild so plate/catalogue drift fails loudly.
Sources must be byte-identical after a build (zero writes).
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest
import yaml

from app.services import corpus_reconciliation as cr
from app.services.markdown_import_pipeline import payload_sha256, web_source_uid

SOURCE_URL = "https://Example.com:443/guide?utm=1#frag"
CAPTURED_AT = "2026-12-01T10:00:00+00:00"


def _write(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def _plate(tmp_path: Path, *, plate_id: str, vault_layer: str, files: list[tuple[str, str]],
           licence: str | None = None) -> Path:
    plate: dict = {
        "id": plate_id,
        "version": "1.0.0",
        "domain": "vault",
        "vault_layer": vault_layer,
        "seed_files": [{"path": p, "content": c} for p, c in files],
    }
    document: dict = {"plate": plate}
    if licence is not None:
        document["seed_package"] = {
            "schema": "ucore-seed-vault/1",
            "seed_id": plate_id,
            "licence": licence,
            "provenance": {"source": "builtin", "upstream": "uCore"},
        }
    path = tmp_path / f"{plate_id}.yaml"
    path.write_text(yaml.safe_dump(document), encoding="utf-8")
    return path


def _by_id(document: dict) -> dict[str, dict]:
    return {row["id"]: row for row in document["items"]}


def _intake(source: str, kind: str, body: str) -> str:
    return (
        "schema_version: 1\n"
        f"source_kind: {kind}\n"
        f"source: {source}\n"
        f"captured_at: {CAPTURED_AT}\n"
        f"payload_sha256: {payload_sha256(body)}\n"
    )


LICENSED_BODY = "# Licensed guide\n\nStable body text. [source](https://example.com/a)\n"
LICENSED_USER = (
    "---\ntitle: Licensed guide\nlicence: CC-BY-4.0\n"
    f"intake:\n{_intake(SOURCE_URL, 'web', LICENSED_BODY.strip())}"
    "---\n\n" + LICENSED_BODY
)
UNLICENSED = "---\ntitle: Mystery\n---\n\n# Mystery\n\nNo licence declared.\n"


@pytest.fixture()
def roots(tmp_path):
    user = tmp_path / "vault"
    shared = tmp_path / "shared"
    user.mkdir()
    shared.mkdir()
    return {"user": user, "shared": shared, "public": tmp_path / "public"}


def test_committed_inventory_rebuilds_identically():
    document = cr.load_inventory()
    assert document["schema"] == cr.CROSSWALK_SCHEMA
    assert document["dry_run"] is True
    assert document["canon_approval"]["approved"] is False
    assert cr.validate_crosswalk(document) == []
    fresh = cr.build_crosswalk()
    assert fresh["digest"] == document["digest"]
    assert fresh["items"] == document["items"]
    real = cr.PLATES_ROOT
    for plate_path in sorted(real.rglob("*.yaml")):
        if ".rendered" in plate_path.parts:
            continue
        meta = cr._plate_meta(plate_path)
        for rel_path, content in cr._plate_files(plate_path):
            row = _by_id(document)[f"{meta['id']}:{rel_path}"]
            assert row["sha256"] == hashlib.sha256(content.encode()).hexdigest()
            assert row["bytes"] == len(content.encode())


def test_seed_plate_classifies_seed_and_matches_k11_manifest():
    document = cr.build_crosswalk()
    rows = _by_id(document)
    sandbox = rows["vault.user_vault_seed:Sandbox/README.md"]
    assert sandbox["candidate_layer"] == "seed"
    assert sandbox["status"] == "ok"
    assert sandbox["promotion_ready"] is True
    assert sandbox["licence"] == "CC0-1.0"
    manifest = json.loads(
        (cr.PLATES_ROOT / "vault" / "user_vault_seed.manifest.json").read_text(encoding="utf-8")
    )
    assert manifest["licence"] == "CC0-1.0"


def test_unknown_licence_never_promoted_and_canon_never_assigned(tmp_path, roots):
    _plate(tmp_path, plate_id="vault.mystery", vault_layer="user",
           files=[("Notes/mystery.md", UNLICENSED)])
    document = cr.build_crosswalk(plates_root=tmp_path)
    row = _by_id(document)["vault.mystery:Notes/mystery.md"]
    assert row["candidate_layer"] == "personal"
    assert row["promotion_ready"] is False
    assert "licence_not_release_allowed" in row["blockers"]
    assert all(r["candidate_layer"] != "canon" for r in document["items"])
    assert document["canon_approval"]["approved"] is False


def test_global_and_public_plates_are_needs_attention_not_canon(tmp_path):
    _plate(tmp_path, plate_id="vault.global", vault_layer="global",
           files=[("README.md", "# Global\n")])
    _plate(tmp_path, plate_id="vault.pub", vault_layer="public",
           files=[("README.md", "# Public\n")])
    document = cr.build_crosswalk(plates_root=tmp_path)
    rows = _by_id(document)
    assert rows["vault.global:README.md"]["candidate_layer"] == "needs-attention"
    assert rows["vault.pub:README.md"]["candidate_layer"] == "needs-attention"



def test_advanced_rows_retained_verbatim_including_unsupported_google():
    document = cr.build_crosswalk()
    rows = _by_id(document)
    studio = rows["workflow:google-studio-grounding"]
    assert studio["retention"] == "retained"
    assert studio["candidate_layer"] == "archived-reference"
    assert studio["status"] == "needs-attention"
    assert "catalogue_unsupported" in studio["blockers"]
    assert "POST /api/google/grounded-search" in studio["detail"]
    recipe = rows["recipe:task-list"]
    assert recipe["links"]["targets"] == ["/workflow?tab=tasks"]
    assert document["summary"]["by_retention"]["retained"] == document["summary"]["items"]


def test_live_refs_keep_uid_hashes_and_duplicates(tmp_path, roots):
    _write(roots["user"] / "guide.md", LICENSED_USER)
    _write(roots["user"] / "guide-copy.md", LICENSED_USER)
    _write(roots["user"] / "mystery.md", UNLICENSED)
    document = cr.build_crosswalk(
        plates_root=tmp_path,
        live_refs=[
            {"root": "user", "path": "guide.md"},
            {"root": "user", "path": "guide-copy.md"},
            {"root": "user", "path": "mystery.md"},
        ],
        roots=roots,
    )
    rows = _by_id(document)
    guide = rows["user:guide.md"]
    assert guide["uid"] == web_source_uid(SOURCE_URL)
    assert guide["sha256"] == hashlib.sha256(LICENSED_USER.encode()).hexdigest()
    assert guide["duplicate"] is True
    assert guide["content_duplicate_of"] == "user:guide-copy.md"
    mystery = rows["user:mystery.md"]
    assert mystery["candidate_layer"] == "needs-attention"
    assert mystery["promotion_ready"] is False
    assert document["dry_run"] is True


def test_canon_candidate_requires_review_and_stays_unapproved(tmp_path, roots):
    _write(roots["shared"] / "seed.md",
           "---\ntitle: Seed\nlicence: public-domain\n---\n\n# Seed\n\nBody.\n")
    document = cr.build_crosswalk(
        plates_root=tmp_path,
        live_refs=[{"root": "shared", "path": "seed.md"}],
        roots=roots,
        canon_requests={"shared:seed.md": "canon-candidate"},
    )
    row = _by_id(document)["shared:seed.md"]
    assert row["candidate_layer"] == "canon-candidate"
    assert row["promotion_ready"] is False
    assert "canon_approval_separate_k03" in row["blockers"]
    assert document["canon_approval"]["approved"] is False


def test_zero_writes_to_sources(tmp_path, roots):
    plate = _plate(tmp_path, plate_id="vault.user_vault_seed", vault_layer="user",
                   files=[("Sandbox/README.md", "# Welcome\n")], licence="CC0-1.0")
    _write(roots["user"] / "note.md", UNLICENSED)
    before = {str(p): hashlib.sha256(p.read_bytes()).hexdigest()
              for p in list(tmp_path.rglob("*")) + list(roots["user"].rglob("*")) if p.is_file()}
    cr.build_crosswalk(
        plates_root=tmp_path,
        live_refs=[{"root": "user", "path": "note.md"}],
        roots=roots,
    )
    after = {str(p): hashlib.sha256(p.read_bytes()).hexdigest()
             for p in list(tmp_path.rglob("*")) + list(roots["user"].rglob("*")) if p.is_file()}
    assert before == after
    assert plate.is_file()


def test_validate_refuses_tampered_and_canon_rows():
    document = cr.build_crosswalk()
    canon = json.loads(json.dumps(document))
    canon["items"][0]["candidate_layer"] = "canon"
    problems = cr.validate_crosswalk(canon)
    assert any("canon is never assigned" in p for p in problems)
    tampered = json.loads(json.dumps(document))
    tampered["items"][0]["sha256"] = "0" * 64
    problems = cr.validate_crosswalk(tampered)
    assert any("digest" in p for p in problems)
    assert any("differs from a fresh rebuild" in p for p in problems)

