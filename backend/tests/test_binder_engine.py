"""Tests for Durable Binder Engine & Anti-Drift Pipeline (Milestone P4).

Verifies:
1. Creation of all 7 canonical binder records.
2. Source attachment and citation tag assignment ([SRC-1]).
3. State machine transitions: draft_brief -> planned -> ready_for_review -> accepted -> published.
4. Concurrency conflict detection on draft updates (base_hash check).
5. Edition freezing and manifest creation.
6. Offline static publishing into ~/Public/editions/.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from app.flow import binder_engine
from app.flow.binder_engine import ConcurrencyConflictError
from app.services import intake_service


@pytest.fixture
def temp_environment(tmp_path, monkeypatch):
    vault = tmp_path / "Vault"
    binders = vault / "Binders"
    orig = vault / "Originals"
    docs = vault / "Documents"
    pub = tmp_path / "Public"

    monkeypatch.setattr(binder_engine, "VAULT_ROOT", vault)
    monkeypatch.setattr(binder_engine, "BINDERS_ROOT", binders)
    monkeypatch.setattr(binder_engine, "PUBLIC_ROOT", pub)
    monkeypatch.setattr(Path, "home", lambda: tmp_path)

    monkeypatch.setattr(intake_service, "VAULT_ROOT", vault)
    monkeypatch.setattr(intake_service, "ORIGINALS_ROOT", orig)
    monkeypatch.setattr(intake_service, "DOCUMENTS_ROOT", docs)

    from app.services.vault_history import VaultHistoryStore

    history = VaultHistoryStore(
        root=vault / "Memory" / "Archive" / "History",
        staging_root=tmp_path / "staging",
        index_path=tmp_path / "history.sqlite3",
        min_saving_bytes=32,
    )
    monkeypatch.setattr(binder_engine, "HISTORY_STORE_FACTORY", lambda: history)

    return {
        "vault": vault,
        "binders": binders,
        "public": pub,
        "home": tmp_path,
        "history": history,
    }


def test_create_binder_canonical_records(temp_environment):
    binder = binder_engine.create_binder(
        binder_id="proj-alpha",
        title="Project Alpha System Spec",
        outcome="Deploy verified micro-kernel architecture",
        audience="Engineers & Leadership",
        document_type="Specification",
    )

    bdir = temp_environment["vault"] / "proj-alpha"
    assert bdir.is_dir()
    assert (bdir / "brief.md").exists()
    assert (bdir / "requirements.json").exists()
    assert (bdir / "sources.json").exists()
    assert (bdir / "plan.json").exists()
    assert (bdir / "draft.md").exists()
    assert (bdir / "evidence.json").exists()
    assert (bdir / "editions").is_dir()
    assert (bdir / "binder.json").exists()

    meta = binder["metadata"]
    assert meta["id"] == "proj-alpha"
    assert meta["state"] == "draft_brief"
    assert len(binder["requirements"]) == 3


def test_source_intake_and_attachment(temp_environment):
    binder_engine.create_binder(
        binder_id="proj-beta",
        title="Project Beta",
        outcome="Integrate external references",
    )

    content = b"# Raw Reference\nDetails of subsystem APIs and latencies."
    receipt = intake_service.intake_file(
        file_name="ref.md",
        content_bytes=content,
        author="Analyst",
    )

    source_entry = binder_engine.attach_source_to_binder(
        binder_id="proj-beta",
        doc_id=receipt["doc_id"],
        file_name=receipt["file_name"],
        source_sha256=receipt["source_sha256"],
        markdown_path=receipt["markdown_path"],
    )

    assert source_entry["citation_tag"] == "[SRC-1]"
    assert source_entry["file_name"] == "ref.md"

    bdata = binder_engine.get_binder("proj-beta")
    assert bdata["metadata"]["state"] == "planned"
    assert len(bdata["sources"]) == 1


def test_assemble_draft_and_evidence_citations(temp_environment):
    binder_engine.create_binder(
        binder_id="proj-gamma",
        title="Project Gamma",
        outcome="Synthesize verified findings",
    )

    receipt = intake_service.intake_file(
        file_name="data.md",
        content_bytes=b"Performance metrics: latency < 10ms in all benchmarks.",
    )
    binder_engine.attach_source_to_binder(
        binder_id="proj-gamma",
        doc_id=receipt["doc_id"],
        file_name=receipt["file_name"],
        source_sha256=receipt["source_sha256"],
        markdown_path=receipt["markdown_path"],
    )

    assembled = binder_engine.assemble_draft("proj-gamma")
    assert assembled["metadata"]["state"] == "ready_for_review"
    assert "<!-- section: REQ-001 -->" in assembled["draft"]
    assert "[SRC-1]" in assembled["draft"]

    # Verify evidence chain
    assert len(assembled["evidence"]) > 0
    assert assembled["evidence"][0]["citation"] == "[SRC-1]"


def test_anti_drift_concurrency_conflict(temp_environment):
    binder = binder_engine.create_binder(
        binder_id="proj-delta",
        title="Project Delta",
        outcome="Test revision conflict guardrail",
    )

    initial_hash = binder["draft_sha256"]

    # Legitimate save with matching base hash
    res = binder_engine.update_draft(
        binder_id="proj-delta",
        new_content="# Project Delta\n\nUpdated paragraph 1.",
        expected_base_hash=initial_hash,
    )
    assert res["saved"] is True
    new_hash = res["draft_sha256"]
    assert new_hash != initial_hash

    # Stale save attempt using initial_hash should fail with ConcurrencyConflictError
    with pytest.raises(ConcurrencyConflictError) as exc_info:
        binder_engine.update_draft(
            binder_id="proj-delta",
            new_content="# Project Delta\n\nConflicting stale rewrite.",
            expected_base_hash=initial_hash,
        )
    assert "Draft conflict" in str(exc_info.value)


def test_accept_and_publish_edition(temp_environment):
    binder_engine.create_binder(
        binder_id="proj-epsilon",
        title="Project Epsilon",
        outcome="Test full freeze and publication pipeline",
    )

    # 1. Assemble draft
    binder_engine.assemble_draft("proj-epsilon")
    bdata = binder_engine.get_binder("proj-epsilon")
    binder_engine.update_draft(
        "proj-epsilon",
        "# Project Epsilon\n\nSee [[#Requirements|View Requirements]] and [[Private Document]].\n\n## Requirements\n\nAll verified.",
        expected_base_hash=bdata["draft_sha256"],
    )

    # 2. Accept edition
    manifest = binder_engine.accept_edition(
        binder_id="proj-epsilon",
        reviewer_notes="Approved for public distribution.",
    )
    assert manifest["edition"] == 1
    assert manifest["requirements_verified"] is True

    bdata = binder_engine.get_binder("proj-epsilon")
    assert bdata["metadata"]["state"] == "accepted"
    assert len(bdata["editions"]) == 1

    # 3. Publish edition
    pub_receipt = binder_engine.publish_edition("proj-epsilon", edition_num=1)
    assert pub_receipt["target"] == "local_static"
    assert Path(pub_receipt["output_path"]).is_file()

    # Verify generated HTML
    html_content = Path(pub_receipt["output_path"]).read_text(encoding="utf-8")
    assert "Edition 1 • Sovereign Publication" in html_content
    # Internal section markers should be stripped in published edition
    assert "<!-- section:" not in html_content
    # In-edition wiki links rewritten to html anchors; unverified links rendered as safe text
    assert '<a href="#requirements">View Requirements</a>' in html_content
    assert "Private Document" in html_content
    assert "[[Private Document]]" not in html_content

    bdata = binder_engine.get_binder("proj-epsilon")
    assert bdata["metadata"]["state"] == "published"


def _accepted_binder_with_links(binder_id="proj-links", markdown=None):
    binder_engine.create_binder(
        binder_id=binder_id,
        title="Project Links",
        outcome="Pin edition link preview statuses",
    )
    binder_engine.assemble_draft(binder_id)
    bdata = binder_engine.get_binder(binder_id)
    binder_engine.update_draft(
        binder_id,
        markdown or (
            "# Project Links\n\n"
            "See [[#Overview|Overview link]], [[#Missing Section|Missing link]], "
            "[[#Duplicate|Duplicate link]], [[folder/private.md#Secret|Outside link]], "
            "[[#Overview]], ![[image.png|Embedded image]] and "
            "![[#Overview|Embedded heading]].\n\n"
            "## Overview\n\nIncluded.\n\n"
            "## Duplicate\n\nFirst.\n\n"
            "## Duplicate\n\nSecond.\n"
        ),
        expected_base_hash=bdata["draft_sha256"],
    )
    return binder_engine.accept_edition(binder_id=binder_id, reviewer_notes="Link preview fixture.")


def test_preview_edition_links_status_matrix_writes_nothing(temp_environment):
    _accepted_binder_with_links()
    bdir = temp_environment["vault"] / "proj-links"
    binder_before = (bdir / "binder.json").read_text(encoding="utf-8")
    files_before = sorted(str(p.relative_to(bdir)) for p in bdir.rglob("*") if p.is_file())

    preview = binder_engine.preview_edition_links("proj-links", 1)

    assert preview["edition"] == 1
    by_target = {(link["target"], link.get("label")): link["status"] for link in preview["links"]}
    assert by_target[("#Overview", "Overview link")] == "heading_found"
    assert by_target[("#Missing Section", "Missing link")] == "missing_heading"
    assert by_target[("#Duplicate", "Duplicate link")] == "ambiguous_heading"
    assert by_target[("folder/private.md#Secret", "Outside link")] == "outside_edition"
    assert by_target[("#Overview", None)] == "heading_found"
    # Embeds are reported as ordinary wiki links in preview.
    assert by_target[("image.png", "Embedded image")] == "outside_edition"
    assert by_target[("#Overview", "Embedded heading")] == "heading_found"

    assert (bdir / "binder.json").read_text(encoding="utf-8") == binder_before
    assert sorted(str(p.relative_to(bdir)) for p in bdir.rglob("*") if p.is_file()) == files_before
    assert not (temp_environment["public"] / "editions" / "proj-links").exists()


def test_preview_edition_links_rejects_unaccepted_editions(temp_environment):
    binder_engine.create_binder("proj-no-edition", "No Edition", "Nothing accepted yet")
    with pytest.raises(ValueError):
        binder_engine.preview_edition_links("proj-no-edition", 0)
    with pytest.raises(FileNotFoundError):
        binder_engine.preview_edition_links("proj-no-edition", 1)


def test_publish_edition_sanitizes_private_targets(temp_environment):
    _accepted_binder_with_links(
        binder_id="proj-private",
        markdown=(
            "# Project Private\n\n"
            "Unlabeled [[folder/private.md]], labeled [[folder/private.md#Secret|Readable label]], "
            "duplicate [[#Duplicate|Duplicate label]], embed ![[folder/secret-image.png|Image label]], "
            "markdown [path link](folder/private.md#h) and [web](https://example.com/page).\n\n"
            "## Duplicate\n\nFirst.\n\n"
            "## Duplicate\n\nSecond.\n"
        ),
    )

    receipt = binder_engine.publish_edition("proj-private", edition_num=1)

    assert receipt["target"] == "local_static"
    html_text = Path(receipt["output_path"]).read_text(encoding="utf-8")
    md_text = Path(receipt["markdown_export"]).read_text(encoding="utf-8")
    for bundle in (html_text, md_text):
        assert "folder/private.md" not in bundle
        assert "folder/secret-image.png" not in bundle
        assert "[[" not in bundle
        assert "]]" not in bundle
        assert 'href="folder/' not in bundle
        assert "secret-image" not in bundle
    assert "Readable label" in html_text
    assert "Duplicate label" in html_text
    assert "Image label" in html_text
    assert "path link" in html_text
    assert "https://example.com/page" in html_text


def test_publish_local_witness_keeps_earlier_edition(temp_environment):
    _accepted_binder_with_links(
        binder_id="proj-witness",
        markdown="# Witness\n\nEdition one body.\n\n## Overview\n\nOne.\n",
    )
    first_receipt = binder_engine.publish_edition("proj-witness", edition_num=1)
    first_html = Path(first_receipt["output_path"]).read_text(encoding="utf-8")
    first_bytes = Path(first_receipt["output_path"]).read_bytes()

    bdata = binder_engine.get_binder("proj-witness")
    binder_engine.update_draft(
        "proj-witness",
        "# Witness\n\nEdition two body.\n\n## Overview\n\nTwo.\n",
        expected_base_hash=bdata["draft_sha256"],
    )
    second_manifest = binder_engine.accept_edition(
        binder_id="proj-witness", reviewer_notes="Second witnessed edition."
    )
    assert second_manifest["edition"] == 2
    second_receipt = binder_engine.publish_edition("proj-witness", edition_num=2)

    for receipt in (first_receipt, second_receipt):
        assert receipt["schema"] == "ucore.binder.publication/1"
        assert receipt["binder_id"] == "proj-witness"
        assert receipt["target"] == "local_static"
        assert len(receipt["edition_sha256"]) == 64
        assert receipt["edition_pin_digest"]
        assert Path(receipt["output_path"]).is_file()
    assert (temp_environment["public"] / "editions" / "proj-witness" / "edition-1" / "index.html").is_file()
    assert (temp_environment["public"] / "editions" / "proj-witness" / "edition-2" / "index.html").is_file()
    assert Path(first_receipt["output_path"]).read_bytes() == first_bytes
    assert "Edition one body." in first_html


def test_document_projection_preserves_binder_and_excludes_external_symlinks(temp_environment, tmp_path):
    binder_engine.create_binder("garden", "Garden", "Plan planting")
    docs = binder_engine.get_binder_documents_dir("garden")
    docs.mkdir()
    (docs / "seeds.md").write_text("Plant beans. Source: https://example.com", encoding="utf-8")
    outside = tmp_path / "private.md"
    outside.write_text("Private", encoding="utf-8")
    (docs / "outside.md").symlink_to(outside)
    loaded = binder_engine.get_binder("garden")
    assert loaded["documents"] == [{"filename": "seeds.md", "path": "/garden/docs/seeds.md"}]
    assert loaded["sources"] == []
    with pytest.raises(FileNotFoundError):
        binder_engine.get_binder_documents_dir("missing")
    assert not (temp_environment["binders"] / "missing").exists()


def test_rename_preserves_identity_materials_and_metadata(temp_environment):
    binder_engine.create_binder("garden", "Garden", "Plan planting")
    before = binder_engine.get_binder("garden")
    result = binder_engine.rename_binder("garden", "  Spring garden  ")
    after = binder_engine.get_binder("garden")
    assert result["title"] == "Spring garden"
    assert result["id"] == "garden"
    for key in before:
        if key != "metadata":
            assert after[key] == before[key]
    for key in before["metadata"]:
        if key not in {"title", "updated_at"}:
            assert after["metadata"][key] == before["metadata"][key]
    with pytest.raises(ValueError):
        binder_engine.rename_binder("garden", " ")
    with pytest.raises(ValueError):
        binder_engine.rename_binder("garden", "x" * 201)
    with pytest.raises(FileNotFoundError):
        binder_engine.rename_binder("missing", "Name")


def test_binder_is_collection_by_default_and_mission_is_opt_in(temp_environment):
    binder_engine.create_binder("notes", "Notes", "Just information")
    listed = {b["id"]: b for b in binder_engine.list_binders()}
    assert listed["notes"]["kind"] == "collection"
    assert listed["notes"]["has_mission"] is False
    assert listed["notes"]["mission"] is None

    updated = binder_engine.set_binder_mission(
        "notes", {"title": "Ship it", "goal": "Launch", "muse_goal_uid": "goal-1"})
    assert updated["kind"] == "mission"
    assert updated["has_mission"] is True
    assert updated["mission"]["title"] == "Ship it"
    assert updated["mission"]["goal"] == "Launch"
    assert updated["mission"]["muse_goal_uid"] == "goal-1"
    # A mission is born with its 4-layer stack declaration (docs/MISSION-STACK.md).
    assert updated["mission"]["stack"]["terminal"]["host"] == "dell-mint"
    assert [s["id"] for s in updated["mission"]["stack"]["skills"]][0] == "binder-librarian"
    assert binder_engine.get_binder("notes")["metadata"]["has_mission"] is True

    cleared = binder_engine.set_binder_mission("notes", None)
    assert cleared["kind"] == "collection"
    assert cleared["has_mission"] is False


def test_create_binder_with_mission_config(temp_environment):
    created = binder_engine.create_binder(
        "launch", "Launch", "Ship", mission={"title": "Launch", "goal": "Ship"})
    assert created["metadata"]["kind"] == "mission"
    assert created["metadata"]["mission"]["goal"] == "Ship"


def test_binder_md_frontmatter_declares_mission(temp_environment):
    binder_engine.create_binder("garden", "Garden", "Plan")
    bdir = temp_environment["vault"] / "garden"
    (bdir / "BINDER.md").write_text(
        "---\nkind: mission\nmission:\n  title: Spring garden\n  goal: Plant by October\n---\n# Garden\n",
        encoding="utf-8")
    listed = {b["id"]: b for b in binder_engine.list_binders()}
    assert listed["garden"]["has_mission"] is True
    assert listed["garden"]["mission"]["title"] == "Spring garden"
