"""K01/C13 CP3: unattended cadence tick (maintenance cycle leg).

The tick enumerates profiles, applies the pure digest_due predicate,
and runs due profiles through the same guarded routine as HTTP. Tests
use tmp IdentityStoryStores (owner-aware factory) and a tmp
ResearchQueue — no network, no crawl.
"""
from __future__ import annotations

import hashlib
from datetime import UTC, datetime, timedelta

import pytest

from app.api.interest_api import run_digest_for_owner, run_due_interest_digests
from app.identity.story_store import IdentityStoryStore
from app.services import interest_profile as ip
from app.services.research_queue import ResearchQueue

NOW = datetime(2026, 12, 13, 12, 0, tzinfo=UTC)


def _factory(tmp_path):
    def factory(owner):
        suffix = hashlib.sha256(owner.encode()).hexdigest()[:16]
        return IdentityStoryStore(data_file=tmp_path / f"identity-story-{suffix}.json")
    return factory


def _prefs(**over):
    base = {
        "enabled": True, "cadence": "daily", "relevance_threshold": 50,
        "keywords": ["#garden"],
        "sources": [{"url": "https://example.com/garden", "label": "Garden", "enabled": True, "keywords": ["#garden"]}],
        "budgets": {"max_items_per_run": 5, "max_time_seconds_per_run": 120, "max_storage_bytes": 1048576, "max_network_bytes_per_run": 1048576},
    }
    base.update(over)
    return base


@pytest.fixture()
def queue(tmp_path):
    return ResearchQueue(db_path=tmp_path / "research.db")


@pytest.mark.asyncio
async def test_tick_runs_due_profile_once_then_noops(tmp_path, queue):
    factory = _factory(tmp_path)
    ip.save_preferences("alice", _prefs(), store_factory=factory)
    ip.save_preferences("bob", _prefs(cadence="manual"), store_factory=factory)
    results = await run_due_interest_digests(queue=queue, store_factory=factory, now=NOW, profile_ids=["alice", "bob"])
    assert results == [{"owner": "alice", "state": "ran", "enqueued": results[0]["enqueued"]}]
    assert len(results[0]["enqueued"]) == 1
    # Watermark advanced to the tick time.
    saved = ip.load_preferences("alice", store_factory=factory)
    assert saved["last_run_at"] == NOW.isoformat()
    assert saved["last_run_job_ids"] == results[0]["enqueued"]
    # Second tick at the same instant: period not elapsed, no-op (manual bob never runs).
    again = await run_due_interest_digests(queue=queue, store_factory=factory, now=NOW, profile_ids=["alice", "bob"])
    assert again == []
    assert len(await queue.list_jobs()) == 1


@pytest.mark.asyncio
async def test_tick_paused_profile_never_enqueued(tmp_path, queue):
    factory = _factory(tmp_path)
    ip.save_preferences("alice", _prefs(paused=True), store_factory=factory)
    results = await run_due_interest_digests(queue=queue, store_factory=factory, now=NOW, profile_ids=["alice"])
    assert results == []
    assert await queue.list_jobs() == []


@pytest.mark.asyncio
async def test_tick_one_profile_failure_does_not_block_others(tmp_path, queue, monkeypatch):
    factory = _factory(tmp_path)
    ip.save_preferences("alice", _prefs(), store_factory=factory)
    ip.save_preferences("carol", _prefs(sources=[{"url": "https://example.com/carol", "label": "C", "enabled": True, "keywords": ["#garden"]}]), store_factory=factory)
    real_enqueue = queue.enqueue
    async def flaky_enqueue(*args, **kwargs):
        if "carol" in (kwargs.get("url") or ""):
            raise RuntimeError("carol queue down")
        return await real_enqueue(*args, **kwargs)
    monkeypatch.setattr(queue, "enqueue", flaky_enqueue)
    results = await run_due_interest_digests(queue=queue, store_factory=factory, now=NOW, profile_ids=["carol", "alice"])
    by_owner = {r["owner"]: r for r in results}
    assert by_owner["carol"]["state"] == "failed"
    assert by_owner["alice"]["state"] == "ran"
    # carol's watermark did not advance; alice's did.
    assert ip.load_preferences("carol", store_factory=factory)["last_run_at"] is None
    assert ip.load_preferences("alice", store_factory=factory)["last_run_at"] == NOW.isoformat()


@pytest.mark.asyncio
async def test_tick_missing_binder_refused_without_enqueue(tmp_path, queue, monkeypatch):
    from app.api import interest_api as api
    monkeypatch.setattr(api, "_binder_exists", lambda binder_id: False if binder_id == "nope" else True)
    factory = _factory(tmp_path)
    ip.save_preferences("alice", _prefs(binder="nope"), store_factory=factory)
    results = await run_due_interest_digests(queue=queue, store_factory=factory, now=NOW, profile_ids=["alice"])
    assert results[0]["state"] == "refused"
    assert "nope" in results[0]["reason"]
    assert await queue.list_jobs() == []
    assert ip.load_preferences("alice", store_factory=factory)["last_run_at"] is None


@pytest.mark.asyncio
async def test_tick_catchup_after_missed_period_runs_once(tmp_path, queue):
    factory = _factory(tmp_path)
    stale = (NOW - timedelta(days=3)).isoformat()
    ip.save_preferences("alice", _prefs(last_run_at=stale), store_factory=factory)
    results = await run_due_interest_digests(queue=queue, store_factory=factory, now=NOW, profile_ids=["alice"])
    assert len(results) == 1 and results[0]["state"] == "ran"
    assert len(await queue.list_jobs()) == 1


@pytest.mark.asyncio
async def test_run_digest_for_owner_http_equivalent_guards(tmp_path, queue):
    # The shared routine behind HTTP and the tick refuses before enqueue.
    factory = _factory(tmp_path)
    ip.save_preferences("alice", _prefs(paused=True), store_factory=factory)
    from app.api.interest_api import DigestRunRefused
    with pytest.raises(DigestRunRefused) as excinfo:
        await run_digest_for_owner("alice", queue, store_factory=factory, now=NOW)
    assert excinfo.value.status == 409
    assert await queue.list_jobs() == []
