"""Tests for the MarkSmith Google lane API (uCoreGoo contract revived)."""
from __future__ import annotations

from aiohttp import web
from aiohttp.test_utils import AioHTTPTestCase

from app.api.google_lane_api import (
    build_editor_links,
    lane_status,
    register_google_lane_routes,
)


class GoogleLaneAPITest(AioHTTPTestCase):
    async def get_application(self):
        app = web.Application()
        register_google_lane_routes(app)
        return app

    async def test_editor_links_basic(self):
        resp = await self.client.get(
            "/api/google/editor-links", params={"title": "Barrel Well Notes"}
        )
        assert resp.status == 200
        data = await resp.json()
        assert data["credentials"] is False
        assert data["contract"] == "ucoregoo-no-credentials"
        links = data["links"]
        assert "docs.google.com/document/u/0/create" in links["docs_new"]["url"]
        assert "Barrel+Well+Notes" in links["docs_new"]["url"]
        assert "drive.google.com" in links["drive_search"]["url"]
        assert "mail.google.com" in links["gmail_search"]["url"]

    async def test_editor_links_ids_and_account(self):
        resp = await self.client.post(
            "/api/google/editor-links",
            json={"doc_id": "abcDEF123_-xyz", "folder_id": "folder_1", "account": 2},
        )
        assert resp.status == 200
        data = await resp.json()
        assert data["account_index"] == 2
        assert "/u/2/d/abcDEF123_-xyz/edit" in data["links"]["doc_open"]["url"]
        assert "/folders/folder_1" in data["links"]["drive_folder"]["url"]

    async def test_editor_links_rejects_bad_id(self):
        resp = await self.client.get(
            "/api/google/editor-links", params={"doc_id": "../etc/passwd"}
        )
        assert resp.status == 400

    async def test_lane_status_shape(self):
        resp = await self.client.get("/api/google/lane/status")
        assert resp.status == 200
        data = await resp.json()
        assert data["lane"] == "google"
        assert data["credentials"] is False
        names = {c["name"] for c in data["capabilities"]}
        assert {"editor-links", "drive-sync", "docs-web-apps", "thunderbird"} <= names
        for cap in data["capabilities"]:
            assert cap["state"] in ("ready", "unavailable")
            if cap["state"] == "unavailable":
                assert cap["remedy"]


def test_build_editor_links_no_ids_no_open_links():
    data = build_editor_links({})
    assert "doc_open" not in data["links"]
    assert "drive_search" not in data["links"]


def test_lane_status_no_secret_material():
    import json

    blob = json.dumps(lane_status()).lower()
    for word in ("token", "password", "secret", "oauth"):
        assert word not in blob
