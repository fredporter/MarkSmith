import asyncio
import sys
from pathlib import Path

import pytest
from aiohttp import web
from aiohttp.test_utils import TestClient, TestServer

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from app.api.route_descriptors import (  # noqa: E402
    all_descriptors, get_descriptor, mcp_tools,
    register_route_descriptor_routes, render_index_markdown,
    validate_descriptor,
)


def _fetch(path, headers=None):
    async def run():
        app = web.Application()
        register_route_descriptor_routes(app)
        client = TestClient(TestServer(app))
        await client.start_server()
        try:
            resp = await client.get(path, headers=headers or {})
            return resp.status, resp.content_type, await resp.text()
        finally:
            await client.close()
    return asyncio.run(run())


def test_registry_representative_set_and_invariants():
    rows = all_descriptors()
    ids = {d["id"] for d in rows}
    assert {"system.health.get", "system.health.probe", "setup.stories.list", "agent.shells.list",
            "peer.secrets.status", "docs.catalogue.get",
            "routes.descriptors.list"} <= ids
    assert len(ids) == len(rows)  # unique
    for d in rows:
        validate_descriptor(d)
        if d["faces"]["mcp"]:
            assert d["mcp_tool"] == d["id"]
            assert d["write_policy"] == "read"  # MCP is read-only
    # Secret-adjacent routes: described, but no agent tool face, and
    # descriptors carry scope names only — never values.
    serve = get_descriptor("peer.secrets.serve")
    assert serve["faces"] == {"html": False, "markdown": False, "mcp": False}
    assert serve["auth_scope"] == "peer-bridge"


def test_validation_fails_closed():
    base = get_descriptor("system.health.get")
    for mutate in (
            lambda d: d.update(id="NotDotted"),
            lambda d: d.update(lane="everyone"),
            lambda d: d.update(auth_scope="bearer hunter2"),
            lambda d: d.update(write_policy="write-on-tap"),  # GET + write
            lambda d: d.update(mcp_tool="other.tool.name"),
    ):
        bad = {**base, "faces": dict(base["faces"]),
               "inputs": dict(base["inputs"]), "audit": dict(base["audit"])}
        mutate(bad)
        with pytest.raises(ValueError):
            validate_descriptor(bad)


def test_index_json_and_markdown_face():
    status, ctype, body = _fetch("/api/route-descriptors")
    assert status == 200 and ctype == "application/json"
    assert '"system.health.get"' in body
    status, ctype, body = _fetch(
        "/api/route-descriptors", {"Accept": "text/markdown"})
    assert status == 200 and ctype == "text/markdown"
    assert body.startswith("# Route descriptors")
    assert "`peer.secrets.status`" in body
    # ?format=md is the explicit override for clients that cannot set Accept.
    status, ctype, _ = _fetch("/api/route-descriptors?format=md")
    assert (status, ctype) == (200, "text/markdown")


def test_single_descriptor_and_404():
    status, ctype, body = _fetch("/api/route-descriptors/agent.shells.generate")
    assert status == 200 and '"write-on-tap"' in body
    status, ctype, body = _fetch(
        "/api/route-descriptors/agent.shells.generate",
        {"Accept": "text/markdown"})
    assert ctype == "text/markdown" and "MCP tool: none" in body
    status, _, body = _fetch("/api/route-descriptors/nope.nope.nope")
    assert status == 404 and "unknown descriptor" in body


def test_mcp_tools_bridge_shape():
    tools = mcp_tools()
    names = {t["name"] for t in tools}
    assert {"system.health.get", "routes.descriptors.list",
            "routes.descriptor.get", "agent.instructions.get"} <= names
    for tool in tools:
        assert tool["description"]
        assert tool["inputSchema"]["type"] == "object"
    status, ctype, body = _fetch("/api/route-descriptors/mcp-tools")
    assert status == 200 and '"tools"' in body


def test_markdown_index_is_pure_render():
    md = render_index_markdown()
    assert md.count("\n| `") == len(all_descriptors())
