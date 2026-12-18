"""Tailscale resolver: fred/macbook/vault/<binder>/<uid>."""
import pytest
from aiohttp import web
from aiohttp.test_utils import TestClient, TestServer

from app.api import resolver_api
from app.core.settings import settings


@pytest.fixture()
def vault(tmp_path, monkeypatch):
    binder = tmp_path / "fst"
    (binder / "docs").mkdir(parents=True)
    (binder / "TASKS.md").write_text("# Tasks\n", encoding="utf-8")
    (binder / "docs" / "fst-20261215-0002-49bd51.md").write_text("# Forecast\n", encoding="utf-8")
    index = tmp_path / "index"
    index.mkdir()
    (index / "uid-register.tsv").write_text(
        "uid\tbinder\ttitle\tdate\tsha256\tbytes\toriginal_location\tconverted_record\ttier\tstatus\n"
        "fst-20261215-0002-49bd51\tfst\tForecast\t2026-12-15\tx\t1\tBinder/fst/a.pdf\t"
        "Vault/fst/docs/fst-20261215-0002-49bd51.md\twarm\tconverted\n",
        encoding="utf-8")
    monkeypatch.setattr(settings, "vault_root", tmp_path)
    return tmp_path


def test_resolve_uid(vault):
    resolved = resolver_api.resolve_address("fred/macbook/vault/fst/fst-20261215-0002-49bd51")
    assert resolved["title"] == "Forecast"
    assert resolved["vault_path"] == "fst/docs/fst-20261215-0002-49bd51.md"
    assert resolved["tailscale_url"].endswith(
        "/api/resolve/fred/macbook/vault/fst/fst-20261215-0002-49bd51")


def test_resolve_operating_file_and_binder(vault):
    assert resolver_api.resolve_address("fred/macbook/vault/fst/TASKS")["kind"] == "operating-file"
    assert resolver_api.resolve_address("fred/macbook/vault/fst")["kind"] == "binder"


def test_fail_closed(vault):
    with pytest.raises(LookupError):
        resolver_api.resolve_address("fred/macbook/vault/baby-shark-live/fst-20261215-0002-49bd51")
    with pytest.raises(LookupError):
        resolver_api.resolve_address("fred/other/vault/fst/TASKS")
    with pytest.raises((ValueError, LookupError)):
        resolver_api.resolve_address("fred/macbook/vault/fst/../secret")
    with pytest.raises(LookupError):
        resolver_api.resolve_address("fred/macbook/vault/fst/unknown-uid")


@pytest.mark.asyncio
async def test_routes(vault):
    app = web.Application()
    resolver_api.register_resolver_routes(app)
    async with TestClient(TestServer(app)) as client:
        resp = await client.get("/api/resolve/fred/macbook/vault/fst/TASKS")
        assert resp.status == 200
        assert (await resp.json())["binder"] == "fst"
        resp = await client.get("/fred/macbook/vault/fst/fst-20261215-0002-49bd51?format=md")
        assert resp.status == 200
        assert "# Forecast" in await resp.text()
        resp = await client.get("/api/resolve/fred/macbook/vault/fst/nope")
        assert resp.status == 404
