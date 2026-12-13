"""K10 S3/S4 curation API + optional-AI seam.

The identity gate is monkeypatched at the ``get_full_identity`` seam (the
same predicate shape ``local_assistant_api`` tests use); the queue runs on
a ``tmp_path`` mini-vault via the ``curation_queue`` app key.
"""
from __future__ import annotations

import pytest

from app.services.curation_pipeline import CurationQueue

MISSION = "b03bbc72-3588-413c-a398-4d2da1efaa2c"
REFS = [{"root": "user", "path": "a.md"}]


def _identity(role="user", authenticated=True, profile_id="default"):
    return {
        "authenticated": authenticated,
        "active_profile_id": profile_id,
        "active_profile": {"role": role} if profile_id else None,
    }


@pytest.fixture()
def vaults(tmp_path):
    user = tmp_path / "vault"
    shared = tmp_path / "shared"
    user.mkdir()
    shared.mkdir()
    (user / "a.md").write_text("---\ntitle: A\nlicence: CC-BY-4.0\n---\n\n# A\n\nBody.\n", encoding="utf-8")
    return {"user": user, "shared": shared}


@pytest.fixture()
def queue(tmp_path, vaults):
    return CurationQueue(tmp_path / "curation.db", roots=vaults)


def _api_app(queue, monkeypatch, *, identity=None):
    from aiohttp import web

    from app.api import curation_api as api

    monkeypatch.setattr(
        "app.services.identity.get_full_identity",
        lambda: identity if identity is not None else _identity())
    app = web.Application()
    app["curation_queue"] = queue
    api.register_curation_routes(app)
    return app


@pytest.mark.asyncio
async def test_curation_job_api_lifecycle(queue, monkeypatch):
    from aiohttp.test_utils import TestClient, TestServer

    app = _api_app(queue, monkeypatch)
    async with TestClient(TestServer(app)) as client:
        bad_mission = await client.post("/api/curation", json={"refs": REFS, "mission_id": "nope"})
        assert bad_mission.status == 400
        created = await client.post("/api/curation", json={"refs": REFS, "mission_id": MISSION})
        assert created.status == 202
        body = await created.json()
        job_id = body["job_id"]
        assert body["id"] == job_id and body["mission_id"] == MISSION
        assert body["state"] == "queued" and body["kind"] == "curation"
        assert body["dry_run"] is True

        await queue.process_next()
        status = await (await client.get(f"/api/curation/{job_id}")).json()
        assert status["state"] == "completed"
        assert status["report"]["digest"]
        diff = await (await client.get(f"/api/curation/{job_id}/diff")).json()
        assert diff["job_id"] == job_id and diff["dry_run"] is True
        assert diff["report_digest"] == status["report"]["digest"]
        listed = await (await client.get("/api/curation?active=1")).json()
        assert listed["jobs"] == []
        mission = await (await client.get(f"/api/curation?mission_id={MISSION}")).json()
        assert [j["id"] for j in mission["jobs"]] == [job_id]

        missing = await client.get("/api/curation/nope")
        assert missing.status == 404
        cancel_missing = await client.post("/api/curation/nope/cancel")
        assert cancel_missing.status == 404


@pytest.mark.asyncio
async def test_curation_api_guest_forbidden(queue, monkeypatch):
    from aiohttp.test_utils import TestClient, TestServer

    app = _api_app(queue, monkeypatch, identity=_identity(role="guest"))
    async with TestClient(TestServer(app)) as client:
        resp = await client.post("/api/curation", json={"refs": REFS})
        assert resp.status == 403
        listed = await client.get("/api/curation")
        assert listed.status == 403


@pytest.mark.asyncio
async def test_curation_api_unauthenticated_forbidden(queue, monkeypatch):
    from aiohttp.test_utils import TestClient, TestServer

    app = _api_app(queue, monkeypatch, identity=_identity(authenticated=False, profile_id=""))
    async with TestClient(TestServer(app)) as client:
        resp = await client.post("/api/curation", json={"refs": REFS})
        assert resp.status == 403


@pytest.mark.asyncio
async def test_curation_api_dry_run_false_refused(queue, monkeypatch):
    from aiohttp.test_utils import TestClient, TestServer

    app = _api_app(queue, monkeypatch)
    async with TestClient(TestServer(app)) as client:
        resp = await client.post("/api/curation", json={"refs": REFS, "dry_run": False})
        assert resp.status == 400
        assert queue.list_jobs() == []


@pytest.mark.asyncio
async def test_curation_api_retry_endpoint(queue, monkeypatch):
    from aiohttp.test_utils import TestClient, TestServer

    app = _api_app(queue, monkeypatch)
    async with TestClient(TestServer(app)) as client:
        created = await client.post("/api/curation", json={"refs": REFS})
        job_id = (await created.json())["job_id"]
        queue._set(job_id, state="failed", error="boom")
        retried = await client.post(f"/api/curation/{job_id}/retry")
        assert retried.status == 200
        assert (await retried.json())["state"] == "queued"


@pytest.mark.asyncio
async def test_curation_api_human_roles_pass(queue, monkeypatch):
    """K10 qualification CP1: every K09 human role may run the dry-run legs.

    Wizard, Sorcerer, Knight and the ``sorceror`` migration alias resolve
    to a canonical human role with no needs-attention flag, so enqueue and
    list succeed for each (the dry-run pipeline is not Wizard-gated).
    """
    from aiohttp.test_utils import TestClient, TestServer

    for role in ("wizard", "sorcerer", "knight", "sorceror"):
        app = _api_app(queue, monkeypatch, identity=_identity(role=role))
        async with TestClient(TestServer(app)) as client:
            created = await client.post("/api/curation", json={"refs": REFS})
            assert created.status == 202, role
            listed = await client.get("/api/curation")
            assert listed.status == 200, role


@pytest.mark.asyncio
async def test_curation_api_unknown_and_device_roles_refused(queue, monkeypatch):
    """K10 qualification CP1: unknown and device-profile strings are refused.

    ``crypt``/``drone``/``tomb`` are K14 device profiles, not human roles;
    an unknown stored string resolves to knight with needs-attention in the
    K09 matrix and must never be treated as an authenticated human here.
    """
    from aiohttp.test_utils import TestClient, TestServer

    for role in ("crypt", "drone", "tomb", "ghost", "wizard2"):
        app = _api_app(queue, monkeypatch, identity=_identity(role=role))
        async with TestClient(TestServer(app)) as client:
            resp = await client.post("/api/curation", json={"refs": REFS})
            assert resp.status == 403, role
            listed = await client.get("/api/curation")
            assert listed.status == 403, role
    assert queue.list_jobs() == []


def test_curate_canon_gate_is_wizard_only(monkeypatch):
    """K10 qualification CP1: the future canon gate refuses non-Wizards.

    Dry-run review stays open to every human role, but promoting content
    into canon would require the Wizard-only ``curate_canon`` capability.
    This pin keeps that boundary honest while no apply leg exists.
    """
    from aiohttp import web

    from app.api import curation_api as api

    for role in ("knight", "sorcerer", "sorceror", "guest", "crypt"):
        monkeypatch.setattr(
            "app.services.identity.get_full_identity",
            lambda role=role: _identity(role=role),
        )
        with pytest.raises(web.HTTPForbidden):
            api._require_curate_canon(None)  # type: ignore[arg-type]
    monkeypatch.setattr(
        "app.services.identity.get_full_identity",
        lambda: _identity(role="wizard"),
    )
    api._require_curate_canon(None)  # type: ignore[arg-type]  # Wizard passes


def test_ai_seam_off_vs_fake_on_same_digest(vaults):
    """S4: adviser is trace-only; content digest must not move."""
    from app.services import curation_pipeline as cur

    refs = REFS

    def fake_adviser(items):
        return [{"ref": items[0]["ref"], "suggestion": "rename title", "applied": True}]

    off = cur.run_pipeline(refs, roots=vaults)
    on = cur.run_pipeline(refs, roots=vaults, adviser=fake_adviser)
    assert off["digest"] == on["digest"]
    assert off["items"] == on["items"]
    assert off["ai"]["enabled"] is False and off["ai"]["status"] == "not-run"
    assert on["ai"]["enabled"] is True and on["ai"]["status"] == "ok"
    assert on["ai"]["applied"] is False and on["ai"]["output_kind"] == "draft"
    suggestion = on["ai"]["suggestions"][0]
    assert suggestion["applied"] is False and suggestion["output_kind"] == "draft"
    assert suggestion["suggestion"] == "rename title"


def test_ai_seam_adviser_failure_is_trace_only(vaults):
    """K10 qualification CP2: a raising adviser cannot fail the pipeline.

    AI is optional and traceable: the failure lands in the non-digest
    ``ai`` block as ``status: \"failed\"`` with the exception recorded, and
    the deterministic digest/items are identical to the adviser-off run.
    """
    import json

    from app.services import curation_pipeline as cur

    def boom(items):
        raise RuntimeError("model exploded")

    off = cur.run_pipeline(REFS, roots=vaults)
    failed = cur.run_pipeline(REFS, roots=vaults, adviser=boom)
    assert failed["digest"] == off["digest"] and failed["items"] == off["items"]
    assert failed["ai"]["status"] == "failed"
    assert "model exploded" in failed["ai"]["error"]
    assert failed["ai"]["suggestions"] == []
    json.dumps(failed, allow_nan=False)


def test_ai_seam_suggestions_are_json_safe_and_capped(vaults):
    """K10 qualification CP2: non-finite adviser values are sanitized.

    A suggestion carrying ``.nan`` must not break strict-JSON persistence of
    the report, and the suggestion list is capped so a verbose adviser
    cannot bloat the stored job.
    """
    import json

    from app.services import curation_pipeline as cur

    def noisy(items):
        return [{"ref": items[0]["ref"], "score": float("nan")} for _ in range(80)]

    report = cur.run_pipeline(REFS, roots=vaults, adviser=noisy)
    json.dumps(report, allow_nan=False)
    assert len(report["ai"]["suggestions"]) == 50
    assert report["ai"]["suggestions"][0]["score"] == "nan"
