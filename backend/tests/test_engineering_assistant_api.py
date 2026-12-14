"""Tests for the uEngineering approval proxy used by the embedded assistant."""
from __future__ import annotations

from unittest.mock import AsyncMock, patch

import pytest
from aiohttp import web
from aiohttp.test_utils import TestClient, TestServer

from app.api import engineering_assistant_api as api


def _app() -> web.Application:
    app = web.Application()
    api.register(app)
    return app


async def _client() -> TestClient:
    client = TestClient(TestServer(_app()))
    await client.start_server()
    return client


@pytest.fixture(autouse=True)
def _profile(monkeypatch):
    monkeypatch.setattr(
        api, "active_assistant_profile", lambda request, capability="edit_preferences": ("owner", {})
    )


class _Response:
    def __init__(self, status_code=303, location="/?board=ucore&card=c1"):
        self.status_code = status_code
        self.headers = {"Location": location}


@pytest.mark.asyncio
async def test_approve_forwards_form_with_authority_headers():
    captured = {}

    class FakeClient:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *exc):
            return False

        async def post(self, url, data=None, headers=None):
            captured["url"] = url
            captured["data"] = data
            captured["headers"] = headers
            return _Response()

    client = await _client()
    try:
        with patch.object(api.httpx, "AsyncClient", lambda **kw: FakeClient()):
            resp = await client.post(
                "/api/assistant/engineering/decide",
                json={
                    "board": "ucore",
                    "card": "c1",
                    "revision": 7,
                    "intent": "approve",
                    "commit": "abc123",
                    "reason": "",
                },
            )
        assert resp.status == 200
        body = await resp.json()
        assert body["ok"] is True
        assert captured["url"].endswith(":3486/")
        assert captured["data"]["intent"] == "approve"
        assert captured["data"]["revision"] == "7"
        assert captured["headers"]["Host"] == "127.0.0.1:3486"
        assert captured["headers"]["Origin"] == "http://127.0.0.1:3486"
    finally:
        await client.close()


@pytest.mark.asyncio
async def test_refusal_notice_is_reported_not_ok():
    class FakeClient:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *exc):
            return False

        async def post(self, url, data=None, headers=None):
            return _Response(location="/?board=ucore&card=c1&notice=This+board+has+changed.+Refresh+before+saving.")

    client = await _client()
    try:
        with patch.object(api.httpx, "AsyncClient", lambda **kw: FakeClient()):
            resp = await client.post(
                "/api/assistant/engineering/decide",
                json={
                    "board": "ucore",
                    "card": "c1",
                    "revision": 7,
                    "intent": "approve",
                    "commit": "abc123",
                    "reason": "",
                },
            )
        body = await resp.json()
        assert body["ok"] is False
        assert "changed" in body["notice"]
    finally:
        await client.close()


@pytest.mark.asyncio
async def test_park_requires_reason_of_eight_characters():
    client = await _client()
    try:
        resp = await client.post(
            "/api/assistant/engineering/decide",
            json={
                "board": "ucore",
                "card": "c1",
                "revision": 7,
                "intent": "park",
                "commit": "",
                "reason": "short",
            },
        )
        assert resp.status == 400
    finally:
        await client.close()


@pytest.mark.asyncio
async def test_unknown_intent_rejected():
    client = await _client()
    try:
        resp = await client.post(
            "/api/assistant/engineering/decide",
            json={
                "board": "ucore",
                "card": "c1",
                "revision": 7,
                "intent": "merge",
                "commit": "abc123",
                "reason": "",
            },
        )
        assert resp.status == 400
    finally:
        await client.close()
