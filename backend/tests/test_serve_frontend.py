"""Static production frontend (scripts/serve_frontend.py): dist + /api proxy.

Vite is build-time only (Fred, 2026-12-28); this server holds the 5175
contract. Tests use a real throwaway backend app for proxy/WS proof.
"""
import importlib.util
from pathlib import Path

import pytest
from aiohttp import web
from aiohttp.test_utils import TestClient, TestServer

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "serve_frontend.py"


def load_module(dist: Path, api_origin: str):
    spec = importlib.util.spec_from_file_location("serve_frontend", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.DIST = dist
    module.API_ORIGIN = api_origin
    return module


@pytest.fixture
def dist(tmp_path):
    (tmp_path / "index.html").write_text("<html>marksmith</html>")
    (tmp_path / "assets").mkdir()
    (tmp_path / "assets" / "app-abc.js").write_text("console.log(1)")
    return tmp_path


async def backend_client():
    async def health(request):
        return web.json_response({"ok": True})

    async def echo_ws(request):
        ws = web.WebSocketResponse()
        await ws.prepare(request)
        async for msg in ws:
            await ws.send_str("echo:" + msg.data)
        return ws

    app = web.Application()
    app.router.add_get("/api/health", health)
    app.router.add_get("/api/ws", echo_ws)
    app.router.add_get("/snackmachine", health)
    return TestClient(TestServer(app))


async def test_static_spa_and_cache(dist):
    module = load_module(dist, "http://127.0.0.1:1")
    async with TestClient(TestServer(module.create_app())) as client:
        resp = await client.get("/")
        assert resp.status == 200 and "marksmith" in await resp.text()
        assert resp.headers["Cache-Control"] == "no-cache"
        resp = await client.get("/workflow", headers={"Accept": "text/html"})
        assert resp.status == 200 and "marksmith" in await resp.text()
        resp = await client.get("/assets/app-abc.js")
        assert resp.status == 200 and "immutable" in resp.headers["Cache-Control"]
        resp = await client.get("/assets/missing.js")
        assert resp.status == 404
        resp = await client.get("/../secret.txt")
        assert resp.status in (400, 404)


async def test_api_proxy_and_ws(dist):
    backend = await backend_client()
    await backend.start_server()
    try:
        module = load_module(dist, str(backend.make_url("/")).rstrip("/"))
        async with TestClient(TestServer(module.create_app())) as client:
            resp = await client.get("/api/health")
            assert resp.status == 200 and (await resp.json())["ok"] is True
            async with client.ws_connect("/api/ws") as ws:
                await ws.send_str("ping")
                assert (await ws.receive()).data == "echo:ping"
            # /snackmachine: navigation gets SPA, API call gets backend JSON.
            resp = await client.get("/snackmachine", headers={"Accept": "text/html"})
            assert "marksmith" in await resp.text()
            resp = await client.get("/snackmachine", headers={"Accept": "application/json"})
            assert (await resp.json())["ok"] is True
    finally:
        await backend.close()


async def test_missing_dist_is_honest_503(tmp_path):
    module = load_module(tmp_path / "nope", "http://127.0.0.1:1")
    async with TestClient(TestServer(module.create_app())) as client:
        resp = await client.get("/")
        assert resp.status == 503 and "pnpm build" in await resp.text()
        resp = await client.get("/api/health")
        assert resp.status == 502  # proxy still attempted, backend down
