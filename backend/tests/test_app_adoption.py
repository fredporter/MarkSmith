"""A03/C06 Binder adoption: completed run output linked into a Binder safely."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from aiohttp import web
from aiohttp.test_utils import TestClient, TestServer

from app.api import app_runs_api, catalogue_api
from app.core.settings import settings
from app.flow import binder_engine
from app.services.app_catalogue.adoption import AdoptionRefused, adopt_run_output
from app.services.app_catalogue.runs import AppRunQueue, run_dir
from tests.test_app_runs import FakeRunner, FakeSecretStore, _entry, _input_file


@pytest.fixture()
def home(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    root = tmp_path / "udos_home"
    vault = tmp_path / "vault"
    vault.mkdir(parents=True)
    monkeypatch.setattr(settings, "udos_home", root)
    monkeypatch.setattr(settings, "vault_root", vault)
    monkeypatch.setattr(settings, "shared_vault_root", tmp_path / "shared")
    monkeypatch.setattr(binder_engine, "VAULT_ROOT", vault)
    from app.flow.binder_engine import BINDERS_ROOT as _br  # noqa: F401
    monkeypatch.setattr(binder_engine, "BINDERS_ROOT", vault / "Binders")
    binder_engine.create_binder("reading", "Reading Pack", "Offline reading")
    return root


def _queue(tmp_path: Path) -> AppRunQueue:
    return AppRunQueue(
        tmp_path / "app-runs.db", runner=FakeRunner(), secret_store=FakeSecretStore(),
        entry_provider=lambda app_id: _entry(), verify_provider=lambda e: {"state": "ready"},
    )


@pytest.mark.asyncio
async def test_adopt_completed_run_into_binder_and_repeat_safely(home: Path, tmp_path: Path):
    queue = _queue(tmp_path)
    source = _input_file(home)
    job = await queue.enqueue("demo-app", inputs=[{"mount": "input", "path": str(source)}])
    done = await queue.process_next()
    assert done["state"] == "completed"

    result = adopt_run_output(queue, app_id="demo-app", run_id=job["id"], binder_id="reading")
    assert result["totals"]["files"] == 1
    dest = binder_engine.get_binder_documents_dir("reading") / "offline-reading-pack" / job["id"] / "result.txt"
    assert dest.read_text(encoding="utf-8") == "transformed\n"
    binder = binder_engine.get_binder("reading")
    assert any(s.get("source_sha256") == result["files"][0]["sha256"] for s in binder["sources"])

    again = adopt_run_output(queue, app_id="demo-app", run_id=job["id"], binder_id="reading")
    assert again["files"][0]["already_adopted"] is True
    assert len(binder_engine.get_binder("reading")["sources"]) == len(binder["sources"])


@pytest.mark.asyncio
async def test_adopt_refuses_non_completed_and_unknown(home: Path, tmp_path: Path):
    queue = _queue(tmp_path)
    source = _input_file(home)
    job = await queue.enqueue("demo-app", inputs=[{"mount": "input", "path": str(source)}])
    with pytest.raises(AdoptionRefused, match="only completed"):
        adopt_run_output(queue, app_id="demo-app", run_id=job["id"], binder_id="reading")
    with pytest.raises(AdoptionRefused, match="was not found"):
        adopt_run_output(queue, app_id="demo-app", run_id="nope", binder_id="reading")
    with pytest.raises(FileNotFoundError):
        await queue.process_next()
        adopt_run_output(queue, app_id="demo-app", run_id=job["id"], binder_id="missing-binder")


@pytest.mark.asyncio
async def test_adopt_api_lifecycle(home: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    queue = _queue(tmp_path)
    source = _input_file(home)
    job = await queue.enqueue("demo-app", inputs=[{"mount": "input", "path": str(source)}])
    await queue.process_next()
    monkeypatch.setattr(catalogue_api, "_has_capability", lambda: True)
    monkeypatch.setattr(app_runs_api, "_has_capability", lambda: True)
    monkeypatch.setattr(catalogue_api, "_entry", lambda a: _entry() if a == "demo-app" else None)
    monkeypatch.setattr(app_runs_api, "_entry", lambda a: _entry() if a == "demo-app" else None)
    app = web.Application()
    app["app_run_queue"] = queue
    app_runs_api.register_app_run_routes(app)
    async with TestClient(TestServer(app)) as client:
        missing = await client.post(
            f"/api/catalogue/demo-app/runs/{job['id']}/adopt", json={}
        )
        assert missing.status == 400
        created = await client.post(
            f"/api/catalogue/demo-app/runs/{job['id']}/adopt",
            json={"binder_id": "reading"},
        )
        assert created.status == 201
        body = await created.json()
        assert body["binder_id"] == "reading" and body["totals"]["files"] == 1
        unknown = await client.post(
            "/api/catalogue/demo-app/runs/nope/adopt", json={"binder_id": "reading"}
        )
        assert unknown.status == 404
