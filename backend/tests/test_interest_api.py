"""K01/C13 interest-digest API: profile gate, validation, guarded run.

The identity gate is monkeypatched at ``get_full_identity`` (the
curation_api pattern); prefs persist via a tmp IdentityStoryStore and
the run route enqueues into a tmp ResearchQueue — no network, no crawl.
"""
from __future__ import annotations

import json

import pytest
from aiohttp import web
from aiohttp.test_utils import TestClient, TestServer


def _identity(role="user", authenticated=True, profile_id="owner-1"):
    return {"authenticated": authenticated, "active_profile_id": profile_id, "active_profile": {"role": role} if profile_id else None}

@pytest.fixture()
def store_file(tmp_path):
    return tmp_path / "identity-story.json"

@pytest.fixture()
def research_queue(tmp_path):
    from app.services.research_queue import ResearchQueue
    return ResearchQueue(db_path=tmp_path / "research.db")

def _app(monkeypatch, store_file, queue, identity=None, binders=()):
    from app.api import interest_api as api
    from app.identity.story_store import IdentityStoryStore
    from app.services import interest_profile
    monkeypatch.setenv("UDOS_IDENTITY_DATA_FILE", str(store_file))
    monkeypatch.setattr("app.api.connections_api.get_full_identity", lambda: identity if identity is not None else _identity())
    monkeypatch.setattr(api, "_binder_exists", lambda binder_id: binder_id in binders)
    # profile() in connections_api reads identity via get_full_identity in
    # app.services.identity; interest_profile stores use the env file.
    app = web.Application()
    app["research_queue"] = queue
    # research_api.get_queue is the process singleton; point run at our queue
    import app.api.research_api as research_api
    monkeypatch.setattr(research_api, "_queue", queue)
    api.register(app)
    return app

PREFS = {
    "enabled": True, "cadence": "weekly", "relevance_threshold": 50,
    "keywords": ["#garden"],
    "sources": [{"url": "https://example.com/garden", "label": "Garden", "enabled": True, "keywords": ["#garden"]}],
    "budgets": {"max_items_per_run": 5, "max_time_seconds_per_run": 120, "max_storage_bytes": 1048576, "max_network_bytes_per_run": 1048576},
}

@pytest.mark.asyncio
async def test_get_put_roundtrip(monkeypatch, store_file, research_queue):
    app = _app(monkeypatch, store_file, research_queue)
    async with TestClient(TestServer(app)) as client:
        got = await (await client.get("/api/profile/interests")).json()
        assert got["preferences"]["enabled"] is False
        assert got["plan"]["state"] == "disabled"
        assert got["plan"]["estimated"] is True
        assert got["plan"]["research_fetch_cap_bytes"] == 2_000_000
        assert got["limits"]["max_sources"] == 25
        assert got["limits"]["estimated_bytes_per_item"] == 64 * 1024
        assert got["limits"]["research_fetch_cap_bytes"] == 2_000_000
        put = await client.put("/api/profile/interests", json={"preferences": PREFS})
        assert put.status == 200, await put.text()
        body = await put.json()
        assert body["preferences"]["enabled"] is True
        assert body["plan"]["state"] == "ready"
        bad = await client.put("/api/profile/interests", json={"preferences": {**PREFS, "surprise": 1}})
        assert bad.status == 400
        assert "surprise" in await bad.text()
        public = await client.put("/api/profile/interests", json={"preferences": {**PREFS, "vault_layer": "public"}})
        assert public.status == 400
        got2 = await (await client.get("/api/profile/interests")).json()
        assert got2["preferences"]["cadence"] == "weekly"

@pytest.mark.asyncio
async def test_run_enqueues_bounded_jobs_and_records(monkeypatch, store_file, research_queue):
    app = _app(monkeypatch, store_file, research_queue, binders=("garden",))
    async with TestClient(TestServer(app)) as client:
        await client.put("/api/profile/interests", json={"preferences": {**PREFS, "binder": "garden"}})
        run = await client.post("/api/profile/interests/run", json={})
        assert run.status == 202, await run.text()
        body = await run.json()
        assert len(body["enqueued"]) == 1
        job = await research_queue.status(body["enqueued"][0])
        assert job["url"] == "https://example.com/garden"
        assert job["binder"] == "garden"
        assert job["tags"] == ["#garden"]
        assert body["preferences"]["last_run_job_ids"] == body["enqueued"]
        assert body["preferences"]["last_run_at"]

@pytest.mark.asyncio
async def test_run_refused_when_paused_disabled_or_binder_missing(monkeypatch, store_file, research_queue):
    app = _app(monkeypatch, store_file, research_queue, binders=())
    async with TestClient(TestServer(app)) as client:
        # off by default
        r = await client.post("/api/profile/interests/run", json={})
        assert r.status == 409
        await client.put("/api/profile/interests", json={"preferences": PREFS})
        paused = await client.post("/api/profile/interests/pause", json={"paused": True})
        assert paused.status == 200
        assert (await paused.json())["preferences"]["paused"] is True
        r = await client.post("/api/profile/interests/run", json={})
        assert r.status == 409
        assert "paused" in (await r.text()).lower()
        # resume, then missing Binder refuses before enqueue
        await client.post("/api/profile/interests/pause", json={"paused": False})
        await client.put("/api/profile/interests", json={"preferences": {**PREFS, "binder": "nope"}})
        r = await client.post("/api/profile/interests/run", json={})
        assert r.status == 400
        assert "nope" in await r.text()
        assert (await research_queue.list_jobs()) == []

@pytest.mark.asyncio
async def test_pause_requires_boolean(monkeypatch, store_file, research_queue):
    app = _app(monkeypatch, store_file, research_queue)
    async with TestClient(TestServer(app)) as client:
        r = await client.post("/api/profile/interests/pause", json={"paused": "yes"})
        assert r.status == 400

@pytest.mark.asyncio
async def test_binder_projection(monkeypatch, store_file, research_queue):
    app = _app(monkeypatch, store_file, research_queue, binders=("garden",))
    async with TestClient(TestServer(app)) as client:
        await client.put("/api/profile/interests", json={"preferences": {**PREFS, "binder": "garden"}})
        body = await (await client.get("/api/binder/garden/interests")).json()
        assert body["interests"]["is_digest_binder"] is True
        assert body["interests"]["source_count"] == 1
        other = await (await client.get("/api/binder/other/interests")).json()
        assert other["interests"]["is_digest_binder"] is False

@pytest.mark.asyncio
async def test_run_time_budget_deadline_partial_enqueue(monkeypatch, store_file, research_queue):
    # CP2: max_time_seconds_per_run bounds the enqueue loop; items past the
    # deadline are named in skipped[] and last_run_job_ids matches what
    # was actually enqueued.
    from app.api import interest_api as api
    app = _app(monkeypatch, store_file, research_queue)
    sources = [{"url": f"https://example.com/{i}", "label": str(i), "enabled": True, "keywords": ["#garden"]} for i in range(3)]
    prefs = {**PREFS, "sources": sources,
             "budgets": {"max_items_per_run": 5, "max_time_seconds_per_run": 1, "max_storage_bytes": 1048576, "max_network_bytes_per_run": 1048576}}
    # Fake clock: deadline (start+1s) passes after the first enqueue.
    clock = {"now": 1000.0}
    monkeypatch.setattr(api, "_monotonic", lambda: clock["now"])
    real_enqueue = research_queue.enqueue
    async def slow_enqueue(**kwargs):
        clock["now"] += 2.0  # each enqueue burns 2s of the 1s budget
        return await real_enqueue(**kwargs)
    monkeypatch.setattr(research_queue, "enqueue", slow_enqueue)
    async with TestClient(TestServer(app)) as client:
        await client.put("/api/profile/interests", json={"preferences": prefs})
        run = await client.post("/api/profile/interests/run", json={})
        assert run.status == 202, await run.text()
        body = await run.json()
        assert len(body["enqueued"]) == 1
        assert len(body["plan"]["items"]) == 3  # plan still shows all planned items
        skipped_time = [s for s in body["plan"]["skipped"] if "time budget" in s["reason"]]
        assert len(skipped_time) == 2
        assert body["preferences"]["last_run_job_ids"] == body["enqueued"]
        assert len(await research_queue.list_jobs()) == 1

@pytest.mark.asyncio
async def test_unauthenticated_forbidden(monkeypatch, store_file, research_queue):
    app = _app(monkeypatch, store_file, research_queue, identity=_identity(authenticated=False, profile_id=""))
    async with TestClient(TestServer(app)) as client:
        r = await client.get("/api/profile/interests")
        assert r.status == 401
