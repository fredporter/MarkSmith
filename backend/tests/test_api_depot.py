"""Tests for the Depot items API."""
from __future__ import annotations

import tempfile
from pathlib import Path

from aiohttp import web
from aiohttp.test_utils import AioHTTPTestCase

from app.api.depot_api import depot_items, register_depot_routes


def _fixture_depot(root: Path) -> Path:
    iso = root / "iso"
    iso.mkdir(parents=True)
    (iso / "PIN.md").write_text(
        "# Pinned ISO\n- File: linuxmint-22.3-cinnamon-64bit.iso\n"
        "- sha256: " + "a" * 64 + "\n- Source: https://example.invalid/mint.iso\n"
    )
    (iso / "linuxmint-22.3-cinnamon-64bit.iso").write_bytes(b"x" * 10)
    sonic = root / "sonic"
    sonic.mkdir()
    (sonic / "PIN.md").write_text("# Sonic pin\n- sonic 0.1.0 amd64\n")
    return root


class DepotItemsTest(AioHTTPTestCase):
    async def get_application(self):
        app = web.Application()
        register_depot_routes(app)
        return app

    def test_depot_items_shape(self):
        with tempfile.TemporaryDirectory() as td:
            data = depot_items(_fixture_depot(Path(td)))
        assert data["depot_present"] is True
        assert data["count"] == 2
        by_id = {i["id"]: i for i in data["items"]}
        assert by_id["iso"]["status"] == "present"
        assert by_id["iso"]["sha256"] == "a" * 64
        assert by_id["iso"]["version"] == "22.3"
        assert by_id["sonic"]["version"] == "0.1.0"
        assert by_id["sonic"]["status"] in ("installed", "missing")

    def test_missing_depot(self):
        data = depot_items(Path("/nonexistent-depot"))
        assert data["depot_present"] is False
        assert data["items"] == []

    async def test_route(self):
        resp = await self.client.get("/api/depot/items")
        assert resp.status == 200
        data = await resp.json()
        assert "items" in data and "device" in data
        assert data["device_id"] in ("everland", "agentdigital", "wonderland")
