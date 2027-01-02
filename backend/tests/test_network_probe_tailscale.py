"""Tailscale status projection used by Server > Network."""
from app.services.network_probe import parse_serve_status, parse_tailscale_status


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
