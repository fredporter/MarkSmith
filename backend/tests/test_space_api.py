"""Space rename (Fred, 2026-12-25): wonderland/everland/agentdigital.

Stable ids and secret namespaces keep the old workspace ids; only the
user-visible Space names change. everland (wizard) stays Developer Mode.
"""
from app.api.space_api import (
    SPACES,
    cogsocial_status,
    parse_serve_status,
    parse_tailscale_status,
    resolve_space,
    space_display_name,
)


def test_space_mapping_is_freds_confirmed_names():
    assert [(s["id"], s["name"]) for s in SPACES] == [
        ("fredporter", "wonderland"),
        ("fitzroysttheatre", "agentdigital"),
        ("wizard", "everland"),
    ]
    assert SPACES[2]["mode"] == "Developer Mode"


def test_aliases_resolve_both_ways():
    assert resolve_space("fredporter")["name"] == "wonderland"
    assert resolve_space("wonderland")["id"] == "fredporter"
    assert resolve_space("agentdigital")["id"] == "fitzroysttheatre"
    assert resolve_space("everland")["id"] == "wizard"
    assert resolve_space("nope") is None
    assert space_display_name("wizard") == "everland"


def test_tailscale_status_projection():
    view = parse_tailscale_status({
        "BackendState": "Running",
        "MagicDNSSuffix": "tailc7bdeb.ts.net",
        "CurrentTailnet": {"Name": "example.ts.net"},
        "Self": {"HostName": "macbook", "DNSName": "macbook.tailc7bdeb.ts.net.",
                  "OS": "macOS", "Online": True, "TailscaleIPs": ["100.1.2.3"]},
        "Peer": {
            "k1": {"HostName": "dell-mint", "DNSName": "dell-mint.tailc7bdeb.ts.net.",
                   "OS": "linux", "Online": True, "TailscaleIPs": ["100.4.5.6"]},
            "k2": {"HostName": "freddy-imac", "DNSName": "freddy-imac.tailc7bdeb.ts.net.",
                   "OS": "macOS", "Online": False, "TailscaleIPs": []},
        },
    })
    assert view["available"] is True
    assert view["self"]["dns_name"] == "macbook.tailc7bdeb.ts.net"
    assert [p["hostname"] for p in view["peers"]] == ["dell-mint", "freddy-imac"]
    assert parse_tailscale_status(None)["available"] is False


def test_serve_status_projection():
    rows = parse_serve_status({"Web": {
        "macbook.tailc7bdeb.ts.net:8443": {"Handlers": {
            "/": {"Proxy": "http://localhost:5175"}}},
    }})
    assert rows == [{"host_port": "macbook.tailc7bdeb.ts.net:8443",
                     "path": "/", "proxy": "http://localhost:5175"}]
    assert parse_serve_status(None) == []


def test_cogsocial_applicability_is_honest_per_platform(tmp_path):
    mac = cogsocial_status(system="Darwin", root=tmp_path / "CogSocial")
    assert mac["applicable"] is False
    assert mac["drafts_only"] is True
    assert mac["hosted_on"] == "everland"
    assert "everland" in mac["reason"]
    assert [s["id"] for s in mac["spaces"]] == [
        "fredporter", "fitzroysttheatre", "grindr-musical", "baby-shark"]
    grindr = mac["spaces"][2]
    assert grindr["handles"] == {"ig": "@grindrparody"}
    assert any("cloudflare" in item for item in grindr["pending"])
    baby = mac["spaces"][3]
    assert any("handles pending" in item for item in baby["pending"])
    linux = cogsocial_status(system="Linux", root=tmp_path / "CogSocial")
    assert linux["applicable"] is True
    assert linux["installed"] is False


def test_mac_proxy_blocks_deploy_and_schedule(monkeypatch):
    import asyncio

    from aiohttp import web
    from aiohttp.test_utils import TestClient, TestServer

    from app.api import feedmachine_adapter as adapter

    assert adapter.FEEDMACHINE_HOST == "everland"
    assert "everland" in adapter.FEEDMACHINE_TAILNET_URL
    monkeypatch.setenv("FEEDMACHINE_HOST_DEVICE", "wonderland")
    assert adapter.is_feedmachine_host() is False

    async def run():
        app = web.Application()
        adapter.register_feedmachine_routes(app)
        client = TestClient(TestServer(app))
        await client.start_server()
        try:
            for action in ("deploy", "draft-schedule", "validate",
                           "feed-publish", "provision", "slot-sync"):
                response = await client.post(
                    f"/api/feedmachine/social/workspaces/baby-shark/{action}",
                    json={})
                assert response.status == 403, action
            for path in ("/api/feedmachine/data/spaces/baby-shark/flicket/webhook",
                         "/api/feedmachine/data/wordpress/write"):
                response = await client.post(path, json={})
                assert response.status == 403, path
        finally:
            await client.close()
    asyncio.run(run())
