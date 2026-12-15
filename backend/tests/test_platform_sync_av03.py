"""AV-03 shared connector contract — fixture acceptance (uCore side).

Proves stable profile-scoped ids, duplicate-replay safety, merge/conflict
rules, both modes, observation != provider verification, remote-readback
gating, Mac monitor + Documents preview classification, Linux parity
fixtures with explicit gaps, and Mac-first onboarding (free Gmail +
free GitHub, private user-owned vault remote, iCloud/Google sealed
destinations, offline/quota). Disposable fixtures only.
"""
from __future__ import annotations

import pytest

from app.services.platform_sync import (
    CAP_UNSUPPORTED,
    MODE_SYNC_ARCHIVE,
    OBS_MISSING,
    OBS_REMOTE_VERIFIED,
    ConnectorCapability,
    OnboardingState,
    PlatformSyncError,
    absent_record,
    connector_contract,
    evaluate_onboarding,
    is_remote_verified,
    linux_parity_checks,
    merge_record,
    new_record,
    placeholder_record,
    preview_documents_to_binders,
    qualify_mac_observation,
    scoped_source_id,
    verify_remote_readback,
)


def _rec(tmp, provider_id="msg-1", data=b"hello", revision=1, **kw):
    return new_record(owner="ucoremac", profile="alice", connector="apple_mail", provider_id=provider_id, kind="mail", locator=f"mail:{provider_id}", data=data, revision=revision, **kw)


def test_scoped_ids_stable_and_profile_isolated(tmp_path):
    a = scoped_source_id("ucoremac", "alice", "msg-1")
    assert a == scoped_source_id("ucoremac", "alice", "msg-1")
    assert a != scoped_source_id("ucoremac", "bob", "msg-1")
    assert a != scoped_source_id("ucorelinux", "alice", "msg-1")
    with pytest.raises(PlatformSyncError):
        scoped_source_id("ucoremac", "", "msg-1")
    with pytest.raises(PlatformSyncError):
        scoped_source_id("bogus", "alice", "msg-1")


def test_merge_created_unchanged_updated_conflict(tmp_path):
    first = _rec(tmp_path)
    assert merge_record(None, first).outcome == "created"
    replay = _rec(tmp_path)
    assert merge_record(first, replay).outcome == "unchanged"
    newer = _rec(tmp_path, data=b"v2", revision=2)
    assert merge_record(first, newer).outcome == "updated"
    assert merge_record(first, newer, mode=MODE_SYNC_ARCHIVE).detail == "sync_archive"
    diverged = _rec(tmp_path, data=b"other", revision=1)
    result = merge_record(first, diverged)
    assert result.outcome == "conflict" and result.record is first
    # Neither side overwritten on conflict.
    assert first.sha256 != diverged.sha256


def test_merge_unsupported_offline_and_incomplete_hold(tmp_path):
    caps = [ConnectorCapability("ucoregoo", "tasks", CAP_UNSUPPORTED, "no Tasks API surface", "Use the Google adapter once qualified")]
    task = new_record(owner="ucoregoo", profile="alice", connector="tasks", provider_id="t1", kind="tasks", data=b"x")
    assert merge_record(None, task, capabilities=caps).outcome == "unsupported"
    rec = _rec(tmp_path)
    assert merge_record(None, rec, offline=True).outcome == "offline_queued"
    incomplete = _rec(tmp_path, provider_id="partial", complete_scan=False)
    assert merge_record(rec, incomplete).outcome == "held"
    assert absent_record(rec, complete_scan=False).outcome == "held"
    assert absent_record(rec, complete_scan=True).outcome == OBS_MISSING


def test_observation_is_not_remote_verification(tmp_path):
    rec = _rec(tmp_path)
    assert is_remote_verified(rec) is False
    placeholder_record(rec)
    assert rec.observed_state == "placeholder" and is_remote_verified(rec) is False
    verify_remote_readback(rec, "0" * 64, "rcpt-bad")
    assert is_remote_verified(rec) is False
    verify_remote_readback(rec, rec.sha256, "rcpt-1")
    assert is_remote_verified(rec) is True and rec.observed_state == OBS_REMOTE_VERIFIED


def test_mac_observation_and_documents_preview(tmp_path):
    docs = tmp_path / "Documents"
    (docs / "sub").mkdir(parents=True)
    (docs / "sub" / "note.md").write_bytes(b"# Note\n")
    (docs / "sub" / "copy.md").write_bytes(b"# Note\n")
    (docs / "binary.xyz").write_bytes(b"\x00\x01")
    (docs / ".report.pdf.icloud").write_text("")
    pkg = docs / "Deck.pages"
    pkg.mkdir()
    (pkg / "inner").write_bytes(b"x")
    observed = qualify_mac_observation(docs)
    kinds = {e["kind"] for e in observed["entries"]}
    assert {"file", "package", "placeholder"} <= kinds
    assert observed["provider_sync"] == "unknown"
    preview = preview_documents_to_binders(docs, profile="alice")
    assert preview["counts"]["supported"] == 2
    assert preview["counts"]["unsupported"] == 1
    assert preview["counts"]["placeholder"] == 1
    assert preview["counts"]["package"] == 1
    assert preview["duplicate_candidates"][0]["paths"] == ["sub/copy.md", "sub/note.md"] or len(preview["duplicate_candidates"]) == 1
    assert preview["batches"] == [["sub/copy.md", "sub/note.md"]]
    missing = preview_documents_to_binders(tmp_path / "absent")
    assert missing["state"] == "unavailable" and missing["complete_scan"] is False


def test_linux_parity_fixtures_and_explicit_gaps(tmp_path):
    root = tmp_path / "linux"
    (root / "drive" / "nested").mkdir(parents=True)
    (root / "drive" / "nested" / "a.md").write_bytes(b"drive doc")
    (root / "bookmarks.html").write_text('<!DOCTYPE NETSCAPE-Bookmark-file-1><DL><p><DT><A HREF="https://example.com/a">Alpha</A><DT><A HREF="https://example.com/b">Beta</A></DL>', encoding="utf-8")
    (root / "thunderbird").mkdir()
    (root / "thunderbird" / "m1.eml").write_bytes(b"Message-ID: <m1@example.com>\r\nSubject: Parity mail\r\nFrom: A <a@example.com>\r\nTo: B <b@example.com>\r\nDate: Thu, 29 Nov 2026 00:00:00 +0000\r\n\r\nBody text\r\n")
    result = linux_parity_checks(root, profile="alice")
    assert result["gaps"] == []
    states = {c["check"]: c["state"] for c in result["checks"]}
    assert set(states.values()) == {"implemented"}
    ids = {r["source_id"] for r in result["records"]}
    assert len(ids) == len(result["records"]) == 4
    empty = linux_parity_checks(tmp_path / "nowhere", profile="alice")
    assert set(empty["gaps"]) == {"drive_folder", "firefox_bookmarks", "thunderbird_mail"}
    assert all(c["remedy"] for c in empty["checks"])


def test_onboarding_gates(tmp_path):
    bare = evaluate_onboarding(OnboardingState())
    assert bare["ready"] is False and bare["archive_ready"] is False
    assert {g["gap"] for g in bare["gaps"]} == {"gmail_account", "github_account"}
    ready = evaluate_onboarding(OnboardingState(gmail_account="a@gmail.com", github_account="fredporter", github_remote_url="https://github.com/fredporter/vault.git", github_remote_private=True, github_remote_owner="fredporter", icloud_available=True, icloud_plan="free"))
    assert ready["ready"] is True and ready["archive_ready"] is True
    assert ready["live_checkout"] == "local"
    public = evaluate_onboarding(OnboardingState(gmail_account="a@gmail.com", github_account="fredporter", github_remote_url="https://github.com/fredporter/vault.git", github_remote_private=False, google_drive_available=True))
    assert public["ready"] is True and public["archive_ready"] is False
    assert {g["gap"] for g in public["archive_gaps"]} == {"github_remote_not_private"}
    offline = evaluate_onboarding(OnboardingState(gmail_account="a@gmail.com", github_account="fredporter", github_remote_url="https://github.com/fredporter/vault.git", github_remote_private=True, github_remote_owner="fredporter", google_drive_available=True, offline=True, quota_exceeded=True))
    assert {g["gap"] for g in offline["archive_gaps"]} == {"offline", "quota_exceeded"}


def test_contract_advertises_both_modes_and_invariants(tmp_path):
    contract = connector_contract()
    assert contract["modes"] == ["sync", "sync_archive"]
    assert set(contract["owners"]) == {"ucoregoo", "ucorelinux", "ucoremac"}
    assert any("observation is local metadata" in line for line in contract["invariants"])
    assert any("sealed archive payloads" in line for line in contract["invariants"])


@pytest.mark.asyncio
async def test_platform_health_block_same_shape_and_held_reason(tmp_path, monkeypatch):
    from app.core.settings import settings
    from app.services.system_health import get_storage_snapshot

    home = tmp_path / "udos"
    vault = tmp_path / "Vault"
    home.mkdir(); vault.mkdir()
    monkeypatch.setattr(settings, "udos_home", home)
    monkeypatch.setattr(settings, "vault_root", vault)
    monkeypatch.setattr(settings, "data_dir", home / "data")
    monkeypatch.setattr(settings, "storage_reserve_bytes", 1024 * 1024)
    monkeypatch.setattr(settings, "storage_max_staging_bytes", 10 * 1024 * 1024)
    monkeypatch.setattr(settings, "storage_max_concurrent_writes", 2)
    monkeypatch.setattr(settings, "vault_quota_bytes", 0)
    payload = await get_storage_snapshot(profile="alice", held_reason="free_space:device:0")
    platform = payload["platform"]
    assert platform["schema"] == "ucore.platform.health/1"
    assert platform["platforms"] == ["ucoremac", "ucorelinux", "ucoregoo"]
    assert platform["job_held"] is True and platform["held_reason"] == "free_space:device:0"
    assert "target_free_bytes" in platform["available_space"]
    assert "history_bytes" in platform["archive_growth"]
    assert "fixity_status" in platform["recovery_status"]
    assert platform["provider_quotas"]["state"] == "unsupported"


def test_expired_deep_link_falls_back_to_system(tmp_path):
    from app.services.system_notifications import SystemNotificationStore
    notes = SystemNotificationStore(tmp_path / "notes.json")
    record = notes.notify_event({"kind": "archive_sync.failed", "profile": "alice", "workflow": "p1", "run_id": "run-9", "status": "failed", "reason": "remote_offline", "deep_link": "/api/archive-sync/runs/run-9"})
    assert record is not None
    live = notes.resolve_deep_link(record["id"], profile="alice", run_exists=lambda t: t == "run-9")
    assert live == "/api/archive-sync/runs/run-9"
    expired = notes.resolve_deep_link(record["id"], profile="alice", run_exists=lambda t: False)
    assert expired == "/system"
    foreign = notes.resolve_deep_link(record["id"], profile="bob", run_exists=lambda t: True)
    assert foreign == "/system"
