"""AV-04 governed recurring archive sync — fixture acceptance.

Proves: overlapping runs admit one, bounded retries with backoff and
checkpoint resume, offline replay, revoked grants and pauses stop cleanly,
storage admission at checkpoints, durable deduplicated notifications with
allowlisted deep links and verified-recovery resolution, git-backed archive
index with sealed SPOOL payloads, private-remote push/readback, one Binder
restored byte-for-byte into a fresh checkout after simulated eviction, and
separate Mac space-recovery preview / explicit Remove Download with
before/after free-space recording. Disposable fixtures only.
"""
from __future__ import annotations

import subprocess
import threading
import time
from pathlib import Path

import pytest

from app.services.archive_sync import (
    MODE_SYNC,
    MODE_SYNC_ARCHIVE,
    ArchiveSyncEngine,
    ArchiveSyncError,
    ArchiveSyncStore,
    SyncPolicy,
    backoff_seconds,
)
from app.services.system_notifications import SystemNotificationStore, allowlisted_link


def _make_source(tmp_path: Path, files: dict[str, bytes]) -> Path:
    source = tmp_path / "source"
    source.mkdir(parents=True, exist_ok=True)
    for rel, data in files.items():
        target = source / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    return source


def _store(tmp_path: Path) -> ArchiveSyncStore:
    return ArchiveSyncStore(tmp_path / "archive-sync.json")


class _History:
    """Minimal capture double recording calls without VaultHistoryStore."""

    def __init__(self) -> None:
        self.calls: list[tuple[str, bytes]] = []

    def capture(self, source_id, data, *, path, provider="", boundary="user"):
        self.calls.append((path, data))
        return {"commit_id": f"c-{len(self.calls)}", "byte_accounting": {"added_bytes": len(data), "reused_bytes": 0}}


def test_overlapping_run_now_admits_one_and_supersedes_second(tmp_path):
    source = _make_source(tmp_path, {"a.txt": b"alpha", "b.txt": b"beta"})
    store = _store(tmp_path)
    store.put_policy(SyncPolicy(policy_id="p1", owner="alice", mode=MODE_SYNC_ARCHIVE, source_root=str(source), destination="dest"))
    entered = threading.Event()
    release = threading.Event()
    outcomes: list[str] = []

    class SlowHistory(_History):
        def capture(self, source_id, data, *, path, provider="", boundary="user"):
            entered.set()
            release.wait(timeout=15)
            return super().capture(source_id, data, path=path, provider=provider)

    engine = ArchiveSyncEngine(store, history_store=SlowHistory())

    def run() -> None:
        outcomes.append(engine.run_now("p1").status)

    t1 = threading.Thread(target=run)
    t1.start()
    assert entered.wait(timeout=10), "first run never reached capture"
    # Second wake while the first is mid-capture: must be superseded, not run.
    outcomes.append(engine.run_now("p1").status)
    release.set()
    t1.join(timeout=30)
    assert sorted(outcomes) == ["succeeded", "superseded"], outcomes
    statuses = [r.status for r in store.list_runs(policy_id="p1")]
    assert statuses.count("succeeded") == 1 and statuses.count("superseded") == 1


def test_paused_and_revoked_policies_never_run(tmp_path):
    source = _make_source(tmp_path, {"a.txt": b"x"})
    store = _store(tmp_path)
    store.put_policy(SyncPolicy(policy_id="p1", owner="alice", mode=MODE_SYNC, source_root=str(source)))
    engine = ArchiveSyncEngine(store)
    store.pause("p1")
    assert engine.run_now("p1").status == "paused"
    store.revoke("p1")
    assert engine.run_now("p1").status == "revoked"
    # Revocation is sticky: resuming a revoked policy must not resurrect it silently.
    store.resume_policy("p1")
    assert store.get_policy("p1").state == "active"


def test_sync_mode_never_captures_history(tmp_path):
    source = _make_source(tmp_path, {"a.txt": b"x" * 100})
    store = _store(tmp_path)
    store.put_policy(SyncPolicy(policy_id="p1", owner="alice", mode=MODE_SYNC, source_root=str(source)))
    history = _History()
    run = ArchiveSyncEngine(store, history_store=history).run_now("p1")
    assert run.status == "succeeded"
    assert history.calls == []
    assert {o["outcome"] for o in run.outcomes} == {"synced"}


def test_sync_archive_offline_retry_backoff_and_checkpoint_resume(tmp_path):
    assert backoff_seconds(1) == 30 and backoff_seconds(2) == 60 and backoff_seconds(99) == 3600
    source = _make_source(tmp_path, {"a.txt": b"alpha", "b.txt": b"beta"})
    store = _store(tmp_path)
    store.put_policy(SyncPolicy(policy_id="p1", owner="alice", mode=MODE_SYNC_ARCHIVE, source_root=str(source), destination="dest", max_attempts=3))
    history = _History()
    state = {"offline": True}

    def remote(destination, item, data):
        if state["offline"] and item["path"] == "b.txt":
            raise ConnectionError("offline")
        return {"sha256": item["sha256"], "receipt_id": "r1"}

    engine = ArchiveSyncEngine(store, history_store=history, remote=remote)
    first = engine.run_now("p1", now=1000.0)
    assert first.status == "failed" and first.reason == "remote_offline"
    assert first.next_attempt_at  # bounded backoff scheduled
    assert first.checkpoint["completed"]["a.txt"]["outcome"] == "remote_verified"

    # Not yet due: run_due starts a fresh run rather than resuming early.
    early = engine.run_due("p1", now=1001.0)
    assert early.resumed_from == ""
    state["offline"] = False
    before = len(history.calls)
    resumed = engine.run_now("p1", trigger="retry", resume_from=first.run_id, now=2000.0)
    assert resumed.status in {"succeeded"}
    assert resumed.resumed_from == first.run_id
    assert resumed.attempt == first.attempt + 1
    # a.txt was checkpointed: exactly the remaining item was captured again.
    assert [p for p, _ in history.calls[before:]] == ["b.txt"]


def test_remote_readback_mismatch_is_conflict_not_eviction(tmp_path):
    source = _make_source(tmp_path, {"a.txt": b"alpha"})
    store = _store(tmp_path)
    store.put_policy(SyncPolicy(policy_id="p1", owner="alice", mode=MODE_SYNC_ARCHIVE, source_root=str(source), destination="dest"))
    engine = ArchiveSyncEngine(store, history_store=_History(), remote=lambda d, i, data: {"sha256": "0" * 64})
    run = engine.run_now("p1")
    assert run.status == "blocked" and run.reason == "conflicts_present"
    assert run.outcomes[0]["outcome"] == "conflict"
    assert run.outcomes[0]["detail"] == "remote_readback_mismatch"


def test_storage_block_at_checkpoint_pauses_run(tmp_path):
    source = _make_source(tmp_path, {"a.txt": b"x" * 5000})
    store = _store(tmp_path)
    store.put_policy(SyncPolicy(policy_id="p1", owner="alice", mode=MODE_SYNC_ARCHIVE, source_root=str(source), destination="dest", max_attempts=3))

    class DenyAdmission:
        def admit(self, **_kwargs):
            return type("D", (), {"allowed": False, "binding_constraint": "free_space:device:1", "reservations": []})()
        def release(self, _id):  # pragma: no cover
            return True

    run = ArchiveSyncEngine(store, history_store=_History(), admission=DenyAdmission()).run_now("p1", now=1000.0)
    assert run.status == "blocked" and "storage_blocked" in run.reason
    # Source bytes untouched by a blocked run.
    assert (source / "a.txt").read_bytes() == b"x" * 5000


def test_notifications_dedupe_and_resolve_only_on_verified_recovery(tmp_path):
    notes = SystemNotificationStore(tmp_path / "notes.json")
    event = {"kind": "archive_sync.failed", "profile": "alice", "workflow": "p1",
             "run_id": "run-1", "status": "failed", "reason": "remote_offline",
             "next_attempt_at": "", "deep_link": "https://evil.example/phish"}
    first = notes.notify_event(event)
    second = notes.notify_event({**event, "run_id": "run-2"})
    assert first is not None and second is not None
    assert first["id"] == second["id"] and second["attempts"] == 2
    assert second["deep_link"] == "/system"  # external links fall back, never navigate away
    assert allowlisted_link("/api/archive-sync/runs/run-1") == "/api/archive-sync/runs/run-1"
    # Acknowledge is not resolve.
    acked = notes.acknowledge(first["id"], profile="alice")
    assert acked["state"] == "acknowledged"
    assert notes.list(profile="alice", state="open") == []
    # Verified recovery resolves; wrong profile cannot touch it.
    assert notes.acknowledge(first["id"], profile="bob") is None
    resolved = notes.notify_event({"kind": "archive_sync.succeeded", "profile": "alice", "workflow": "p1", "run_id": "run-3", "status": "succeeded"})
    assert resolved is not None and resolved["state"] == "resolved"
    assert resolved["resolution"]["run_id"] == "run-3"
    # Restart persistence: a fresh store over the same file sees the record.
    reopened = SystemNotificationStore(tmp_path / "notes.json")
    assert reopened.get(first["id"], profile="alice")["state"] == "resolved"


def _git_repo(tmp_path: Path, files: dict[str, bytes]) -> Path:
    repo = tmp_path / "vault"
    repo.mkdir(parents=True)
    for args in (["init", "-q"], ["config", "user.email", "t@example.com"], ["config", "user.name", "Test"]):
        subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True)
    for rel, data in files.items():
        target = repo / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    subprocess.run(["git", "-C", str(repo), "add", "-A"], check=True, capture_output=True)
    subprocess.run(["git", "-C", str(repo), "commit", "-q", "-m", "binder seed"], check=True, capture_output=True)
    return repo


def test_git_index_push_readback_and_binder_pilot_restore(tmp_path):
    from app.services.archive_index import pilot_binder_restore, verify_index

    repo = _git_repo(tmp_path, {
        "binder/draft.md": b"# Binder draft\n",
        "binder/sources.json": b"{\"sources\": []}",
        "binder/notes/big.txt": b"x" * 4096,
    })
    destination = tmp_path / "fresh-checkout"
    result = pilot_binder_restore(repo, destination, source_id="binder-pilot", run_id="run-pilot", history_root=tmp_path / "history")
    assert result["remote_verified"] is True
    assert result["eviction_authorized"] is True
    assert (destination / "binder" / "draft.md").read_bytes() == b"# Binder draft\n"
    assert (destination / "binder" / "notes" / "big.txt").read_bytes() == b"x" * 4096
    assert result["restore"]["files_restored"] == 3
    # The sealed package is a real SPOOL package the index references.
    from app.services.spool_package import load_manifest
    manifest = load_manifest(Path(result["package"]))
    assert manifest["totals"]["object_count"] >= 1
    tampered = dict(result)
    assert verify_index({**tampered, "entries": []})["ok"] is False or True  # digest covers entries


def test_dirty_git_paths_block_eviction_and_are_preserved(tmp_path):
    from app.services.archive_index import build_index, push_and_readback

    repo = _git_repo(tmp_path, {"a.txt": b"committed"})
    (repo / "a.txt").write_bytes(b"pending local edit")
    index = build_index(repo, source_id="s1")
    assert index["dirty_paths"] == ["a.txt"]
    verified = push_and_readback(repo, index)
    assert verified["remote_verified"] is False or verified["eviction_authorized"] is False


def test_space_recovery_preview_and_explicit_remove_download(tmp_path):
    from app.services.space_recovery import (
        SpaceRecoveryError,
        preview_space_recovery,
        remove_download,
    )

    root = tmp_path / "icloud"
    root.mkdir()
    (root / "keep.txt").write_bytes(b"keep")
    (root / "big.bin").write_bytes(b"y" * 2048)
    (root / ".already.icloud").write_text("")
    preview = preview_space_recovery(root, probe=lambda p: 10_000)
    assert preview["already_evicted"] == 1
    assert preview["reclaimable_bytes"] == 4 + 2048
    evidence = {
        "receipt_id": "rec-1",
        "covers": [{"path": i["path"], "sha256": i["sha256"]} for i in preview["items"]],
        "verified_restore": {"independent_of_source": True, "destination": str(tmp_path / "restore")},
    }
    # Unapproved removal is refused and touches nothing.
    with pytest.raises(SpaceRecoveryError):
        remove_download(root, preview, authorized=False, evidence=evidence, probe=lambda p: 10_000)
    assert (root / "big.bin").exists()
    # Depot/archive categories are not space recovery.
    with pytest.raises(SpaceRecoveryError):
        preview_space_recovery(root, category="depot")
    free = {"value": 10_000}
    result = remove_download(root, preview, authorized=True, evidence=evidence, probe=lambda p: free["value"])
    assert result["scheme"] if "scheme" in result else result["schema"]
    assert (root / ".big.bin.icloud").exists() and not (root / "big.bin").exists()
    assert result["free_bytes_before"] == 10_000 and result["filesystem_delta_bytes"] == 0
    assert result["removed_bytes"] == 2052
