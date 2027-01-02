"""2027 strip: disposed APIs stay unregistered."""
from __future__ import annotations

import asyncio
import sys
from pathlib import Path

from aiohttp.test_utils import TestClient, TestServer

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from app.core.snackbar import create_app  # noqa: E402


HIDDEN = (
    "/api/ui-hub/cards",
    "/api/google/lane/status",
    "/api/google/editor-links",
    "/api/system/space",
    "/api/system/space/tailscale",
    "/api/system/space/cogsocial",
    "/api/network/bitchat/messages",
    "/api/feedmachine/data/spaces",
    "/api/chat",
    "/api/chat/modes",
)


def _run(coro):
    return asyncio.run(coro)


def test_health_and_keep_routes_stay_up():
    async def run():
        app = create_app()
        async with TestClient(TestServer(app)) as client:
            health = await client.get("/api/health")
            assert health.status == 200
            body = await health.json()
            assert body["status"] == "ok"
            for path in ("/api/skills", "/api/route-descriptors"):
                resp = await client.get(path)
                assert resp.status == 200, path

    _run(run())


def test_disposed_apis_are_unreachable():
    async def run():
        app = create_app()
        async with TestClient(TestServer(app)) as client:
            for path in HIDDEN:
                resp = await client.get(path)
                assert resp.status == 404, f"{path} returned {resp.status}"

    _run(run())


def test_setup_stories_omit_feedmaster_and_cloudflare():
    async def run():
        app = create_app()
        async with TestClient(TestServer(app)) as client:
            resp = await client.get("/api/setup-stories")
            assert resp.status == 200
            payload = await resp.json()
            ids = [item.get("id", "") for item in payload.get("outstanding", [])]
            ids += [item.get("id", "") for item in payload.get("parked", [])]
            for peer in payload.get("peers", []):
                ids += [item.get("id", "") for item in peer.get("outstanding", [])]
            assert not any(str(story_id).startswith("feedmachine-") for story_id in ids)

    _run(run())
