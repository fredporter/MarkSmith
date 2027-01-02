"""Home-network device, routing and sync report for Server > Network.

Fred's land (2026-12-25): everland (Dell, Linux, always-on),
agentdigital (iMac, Apple, always-on), wonderland (MacBook,
workstation). Routing policy: LAN-direct first at home (SSH tunnel
over the LAN, no relay), Tailscale fallback when away (MagicDNS +
Serve). This module proves which route is live right now instead of
assuming either one.

Peer detail comes from each device's own MarkSmith build via the
non-recursive ``/api/server/network/local`` endpoint over Tailscale
Serve. A peer on an older build answers health/identity only; that
is reported honestly as ``detail: "legacy"`` rather than invented.

No secret values are read. Probes are bounded and parallel; results
are cached briefly so the panel cannot hammer the tailnet.
"""
from __future__ import annotations

import concurrent.futures
import getpass
import ipaddress
import json
import os
import platform
import re
import shutil
import socket
import subprocess
import time
import urllib.error
import urllib.request
from datetime import UTC, datetime
from pathlib import Path

from app.services import home_ssh

TAILNET_SUFFIX = "tailc7bdeb.ts.net"
SERVE_PORT = 8443
_CACHE: dict = {"at": 0.0, "report": None}
CACHE_SECONDS = 15

# Canonical device config. ``lan_hosts`` are mDNS names tried in
# order for the LAN-direct route; everland's hostname is still
# "linux", so both names are probed until it is renamed.
DEVICES = (
    {
        "id": "everland",
        "label": "everland",
        "hardware": "Dell PC",
        "role": "Linux host, always-on",
        "space": "wizard",
        "mode": "Developer Mode",
        "user": "wizard",
        "os": "Linux Mint",
        "lan_hosts": ["everland.local", "linux.local"],
        "extra_services": [
            {"name": "Beacon (global-knowledge)", "port": 8495, "path": "/"},
            {"name": "Public webhost", "port": 8090, "path": "/"},
            {"name": "Samba", "port": 445, "path": None},
        ],
    },
    {
        "id": "agentdigital",
        "label": "agentdigital",
        "hardware": "iMac M4",
        "role": "Apple host, always-on",
        "space": "fitzroysttheatre",
        "mode": "User",
        "user": "fredporter",
        "os": "macOS",
        "lan_hosts": ["agentdigital.local"],
        "extra_services": [
            {"name": "SnackMachine bridge", "port": 8490, "path": "/health"},
            {"name": "Ollama", "port": 11434, "path": "/api/version"},
        ],
    },
    {
        "id": "wonderland",
        "label": "wonderland",
        "hardware": "MacBook",
        "role": "Workstation",
        "space": "fredporter",
        "mode": "User",
        "user": "fredbook",
        "os": "macOS",
        "lan_hosts": ["wonderland.local"],
        "extra_services": [
            {"name": "SnackMachine bridge", "port": 8490, "path": "/health"},
        ],
    },
)

_BASE_SERVICES = (
    {"name": "MarkSmith backend", "port": 8484, "path": "/api/health"},
    {"name": "MarkSmith frontend", "port": 5175, "path": "/"},
    {"name": "SSH", "port": 22, "path": None},
)


def device_config(device_id: str) -> dict:
    for device in DEVICES:
        if device["id"] == device_id:
            return device
    return {"id": device_id, "label": device_id, "lan_hosts": [],
            "extra_services": []}


def tailnet_host(device_id: str) -> str:
    return f"{device_id}.{TAILNET_SUFFIX}"


def preferred_route(lan_ok: bool, tailnet_ok: bool, is_self: bool) -> str:
    """LAN-direct wins at home; Tailscale is the away fallback."""
    if is_self:
        return "self"
    if lan_ok:
        return "lan-direct"
    if tailnet_ok:
        return "tailscale-fallback"
    return "unreachable"


def sync_state(dirty: int, ahead: int, behind: int,
               has_upstream: bool) -> str:
    if ahead and behind:
        return "diverged"
    if dirty:
        return "dirty"
    if ahead:
        return "ahead"
    if behind:
        return "behind"
    if not has_upstream:
        return "no-upstream"
    return "clean"


# ─── local probes ─────────────────────────────────────────────────────

def _run(args: list[str], cwd: Path | None = None,
         timeout: float = 3) -> str:
    try:
        result = subprocess.run(args, cwd=cwd, capture_output=True,
                                text=True, timeout=timeout, check=False)
    except (OSError, subprocess.TimeoutExpired):
        return ""
    return result.stdout.strip() if result.returncode == 0 else ""


def _version_of(root: Path) -> str | None:
    package = root / "package.json"
    if package.is_file():
        try:
            version = json.loads(package.read_text(
                encoding="utf-8")).get("version")
            if version:
                return str(version)
        except (OSError, ValueError):
            pass
    pyproject = root / "pyproject.toml"
    if pyproject.is_file():
        try:
            match = re.search(r'(?m)^version\s*=\s*"([^"]+)"',
                              pyproject.read_text(encoding="utf-8"))
            if match:
                return match.group(1)
        except OSError:
            pass
    version_file = root / "version"
    if version_file.is_file():
        try:
            text = version_file.read_text(encoding="utf-8").strip()
            if text and len(text) < 40:
                return text.splitlines()[0]
        except OSError:
            pass
    return None


def repo_report(root: Path) -> dict:
    branch = _run(["git", "rev-parse", "--abbrev-ref", "HEAD"], root)
    head = _run(["git", "rev-parse", "--short", "HEAD"], root)
    dirty = len([line for line in _run(
        ["git", "status", "--porcelain"], root).splitlines() if line])
    upstream = _run(["git", "rev-parse", "--abbrev-ref",
                     "--symbolic-full-name", "@{upstream}"], root)
    ahead = behind = 0
    if upstream:
        counts = _run(["git", "rev-list", "--left-right", "--count",
                       "HEAD...@{upstream}"], root).split()
        if len(counts) == 2 and all(c.isdigit() for c in counts):
            ahead, behind = int(counts[0]), int(counts[1])
    return {
        "name": root.name,
        "branch": branch or None,
        "head": head or None,
        "version": _version_of(root),
        "dirty": dirty,
        "ahead": ahead,
        "behind": behind,
        "upstream": upstream or None,
        "sync": sync_state(dirty, ahead, behind, bool(upstream)),
    }


def local_repos(code_root: Path | None = None) -> list[dict]:
    root = code_root or (Path.home() / "Code")
    if not root.is_dir():
        return []
    repos = [child for child in sorted(root.iterdir())
             if child.is_dir() and (child / ".git").exists()
             and not child.name.startswith(".")]
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        return list(pool.map(repo_report, repos))


def tcp_probe(host: str, port: int, timeout: float = 1.5) -> dict:
    started = time.monotonic()
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return {"ok": True,
                    "ms": round((time.monotonic() - started) * 1000)}
    except OSError as exc:
        return {"ok": False, "ms": None, "error": type(exc).__name__}


def http_probe(url: str, timeout: float = 3) -> dict:
    started = time.monotonic()
    request = urllib.request.Request(
        url, headers={"Accept": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            body = response.read(65536)
            return {"ok": 200 <= response.status < 400,
                    "status": response.status,
                    "ms": round((time.monotonic() - started) * 1000),
                    "body": body}
    except urllib.error.HTTPError as exc:
        return {"ok": False, "status": exc.code,
                "ms": round((time.monotonic() - started) * 1000),
                "error": f"HTTP {exc.code}"}
    except Exception as exc:  # DNS, TLS, refused, timeout
        return {"ok": False, "status": None, "ms": None,
                "error": type(exc).__name__}


def local_services(device_id: str) -> list[dict]:
    config = device_config(device_id)
    wanted = list(_BASE_SERVICES) + list(config.get("extra_services", []))

    def check(service: dict) -> dict:
        row = {"name": service["name"], "port": service["port"],
               "running": False, "ms": None, "detail": None}
        if service.get("path"):
            probe = http_probe(
                f"http://127.0.0.1:{service['port']}{service['path']}",
                timeout=2)
            row["running"] = probe["ok"]
            row["ms"] = probe["ms"]
            row["detail"] = (f"HTTP {probe['status']}" if probe["status"]
                             else probe.get("error"))
            if service["name"] == "Ollama" and probe["ok"]:
                try:
                    row["detail"] = "v" + str(json.loads(
                        probe["body"]).get("version", "?"))
                except (ValueError, KeyError):
                    pass
        else:
            probe = tcp_probe("127.0.0.1", service["port"])
            row["running"] = probe["ok"]
            row["ms"] = probe["ms"]
            row["detail"] = "listening" if probe["ok"] else probe.get("error")
        return row

    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        return list(pool.map(check, wanted))


def lan_ips() -> list[str]:
    found: set[str] = set()
    try:
        for info in socket.getaddrinfo(socket.gethostname(), None,
                                       socket.AF_INET):
            found.add(info[4][0])
    except OSError:
        pass
    # UDP "connect" picks the default-route source address without
    # sending anything; catches the LAN address mDNS may miss.
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.connect(("192.168.1.1", 9))
            found.add(sock.getsockname()[0])
    except OSError:
        pass
    private = []
    for value in sorted(found):
        try:
            address = ipaddress.ip_address(value)
        except ValueError:
            continue
        if address.is_private and not address.is_loopback:
            private.append(value)
    return private


def _tool_version(name: str, args: list[str]) -> str | None:
    binary = shutil.which(name)
    if not binary:
        return None
    output = _run([binary, *args], timeout=3)
    return output.splitlines()[0] if output else None


def local_report(code_root: Path | None = None) -> dict:
    """This device only. Peers fetch this; it never recurses."""
    device_id = home_ssh.live_device()
    config = device_config(device_id)
    repos = local_repos(code_root)
    debt = {
        "repos": len(repos),
        "dirty": sum(1 for r in repos if r["dirty"]),
        "ahead": sum(r["ahead"] for r in repos),
        "behind": sum(r["behind"] for r in repos),
        "diverged": [r["name"] for r in repos if r["sync"] == "diverged"],
        "attention": [r["name"] for r in repos if r["sync"] != "clean"],
    }
    root = code_root or (Path.home() / "Code")
    return {
        "id": device_id,
        "label": config.get("label", device_id),
        "hardware": config.get("hardware"),
        "role": config.get("role"),
        "space": config.get("space"),
        "mode": config.get("mode"),
        "user": getpass.getuser(),
        "hostname": platform.node(),
        "os": platform.platform(),
        "arch": platform.machine(),
        "lan_hosts": config.get("lan_hosts", []),
        "lan_ips": lan_ips(),
        "tailnet_host": tailnet_host(device_id),
        "serve_port": SERVE_PORT,
        "versions": {
            "marksmith": _version_of(root / "MarkSmith"),
            "python": platform.python_version(),
            "node": _tool_version("node", ["--version"]),
            "git": _tool_version("git", ["--version"]),
            "tailscale": _tool_version("tailscale", ["version"]),
        },
        "config": {
            "code_root": str(root),
            "canonical_venv": (root / "MarkSmith" / "backend"
                               / ".venv").is_dir(),
            "serve_url": f"https://{tailnet_host(device_id)}:{SERVE_PORT}",
        },
        "repos": repos,
        "sync_debt": debt,
        "services": local_services(device_id),
        "detail": "local",
    }


# ─── peer probes ──────────────────────────────────────────────────────

def _resolve(host: str) -> str | None:
    try:
        return socket.gethostbyname(host)
    except OSError:
        return None


def route_probe(device: dict, is_self: bool) -> dict:
    """Prove LAN-direct vs Tailscale-fallback for one device."""
    if is_self:
        return {"preferred": "self", "lan": {"ok": True, "host": "this device"},
                "tailnet": {"ok": True, "host": tailnet_host(device["id"])}}
    lan = {"ok": False, "host": None, "ip": None, "ms": None,
           "error": "no LAN name resolved"}
    for host in device.get("lan_hosts", []):
        ip = _resolve(host)
        if not ip:
            continue
        probe = tcp_probe(host, 22, timeout=1.5)
        lan = {"ok": probe["ok"], "host": host, "ip": ip,
               "ms": probe["ms"], "error": probe.get("error"),
               "tunnel": f"ssh -L 8484:127.0.0.1:8484 "
                         f"{device.get('user', '')}@{host}"}
        if probe["ok"]:
            break
    host = tailnet_host(device["id"])
    health = http_probe(f"https://{host}:{SERVE_PORT}/api/health",
                        timeout=4)
    tailnet = {"ok": health["ok"], "host": host, "ms": health["ms"],
               "status": health["status"], "error": health.get("error"),
               "serve_url": f"https://{host}:{SERVE_PORT}"}
    return {"preferred": preferred_route(lan["ok"], tailnet["ok"], False),
            "lan": lan, "tailnet": tailnet}


def peer_detail(device: dict) -> dict:
    """Repos/services/versions from the peer's own MarkSmith build."""
    base = f"https://{tailnet_host(device['id'])}:{SERVE_PORT}"
    probe = http_probe(f"{base}/api/server/network/local", timeout=6)
    if probe["ok"]:
        try:
            detail = json.loads(probe["body"])
            if isinstance(detail, dict) and detail.get("id"):
                detail["detail"] = "peer"
                return detail
        except ValueError:
            pass
    identity = http_probe(f"{base}/api/home-ssh/identity", timeout=4)
    row: dict = {"detail": "legacy" if identity["ok"] else "unreachable",
                 "repos": [], "services": [], "sync_debt": None,
                 "versions": {}}
    if identity["ok"]:
        try:
            payload = json.loads(identity["body"])
            row.update({"user": payload.get("user"),
                        "hostname": payload.get("hostname"),
                        "sshd": payload.get("sshd")})
        except ValueError:
            pass
    row["note"] = (
        "Peer MarkSmith has no Network report yet; sync this build "
        "there for repos, services and versions."
        if identity["ok"] else
        "Peer MarkSmith did not answer over Tailscale Serve.")
    return row


_TAILSCALE_CANDIDATES = (
    "/Applications/Tailscale.app/Contents/MacOS/Tailscale",
    "/usr/local/bin/tailscale",
    "/opt/homebrew/bin/tailscale",
    "/usr/bin/tailscale",
)


def _tailscale_cli() -> str | None:
    found = shutil.which("tailscale")
    if found:
        return found
    for candidate in _TAILSCALE_CANDIDATES:
        if Path(candidate).exists():
            return candidate
    return None


def _run_cli(cli: str, args: list[str]) -> dict | None:
    env = {**os.environ, "TERM": os.environ.get("TERM") or "xterm"}
    try:
        result = subprocess.run(
            [cli, *args], capture_output=True, text=True, timeout=8, env=env,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    if result.returncode != 0:
        return None
    try:
        value = json.loads(result.stdout)
    except ValueError:
        return None
    return value if isinstance(value, dict) else None


def _peer_view(node: dict) -> dict:
    return {
        "hostname": node.get("HostName") or "",
        "dns_name": (node.get("DNSName") or "").rstrip("."),
        "os": node.get("OS") or "",
        "online": bool(node.get("Online")),
        "ips": node.get("TailscaleIPs") or [],
        "last_seen": node.get("LastSeen") or None,
    }


def parse_tailscale_status(status: dict | None) -> dict:
    """Project `tailscale status --json` to self + peers (no secrets)."""
    if not status:
        return {"available": False, "self": None, "peers": [], "magic_dns_suffix": None}
    peers = [_peer_view(node) for node in (status.get("Peer") or {}).values()]
    peers.sort(key=lambda peer: (not peer["online"], peer["hostname"].lower()))
    self_node = status.get("Self") or {}
    return {
        "available": True,
        "backend_state": status.get("BackendState"),
        "self": _peer_view(self_node) if self_node else None,
        "peers": peers,
        "magic_dns_suffix": (status.get("MagicDNSSuffix") or None),
        "tailnet": (status.get("CurrentTailnet") or {}).get("Name"),
    }


def parse_serve_status(serve: dict | None) -> list[dict]:
    """Project `tailscale serve status --json` to flat mappings."""
    mappings = []
    for host_port, config in ((serve or {}).get("Web") or {}).items():
        for path, handler in ((config or {}).get("Handlers") or {}).items():
            mappings.append({
                "host_port": host_port,
                "path": path,
                "proxy": (handler or {}).get("Proxy"),
            })
    mappings.sort(key=lambda row: (row["host_port"], row["path"]))
    return mappings


def _tailscale_view() -> dict:
    try:
        cli = _tailscale_cli()
        status = _run_cli(cli, ["status", "--json"]) if cli else None
        serve = _run_cli(cli, ["serve", "status", "--json"]) if cli else None
        view = parse_tailscale_status(status)
        view["serve"] = parse_serve_status(serve)
        return view
    except Exception:
        return {"available": False, "self": None, "peers": [], "serve": []}


def network_report(fresh: bool = False) -> dict:
    now = time.monotonic()
    if (not fresh and _CACHE["report"] is not None
            and now - _CACHE["at"] < CACHE_SECONDS):
        return _CACHE["report"]
    local = local_report()
    tailnet = _tailscale_view()
    peers_by_host = {}
    for peer in tailnet.get("peers", []):
        name = (peer.get("dns_name") or "").split(".")[0]
        if name:
            peers_by_host[name] = peer
    if tailnet.get("self"):
        name = (tailnet["self"].get("dns_name") or "").split(".")[0]
        if name:
            peers_by_host[name] = tailnet["self"]

    def build(device: dict) -> dict:
        is_self = device["id"] == local["id"]
        detail = local if is_self else peer_detail(device)
        route = route_probe(device, is_self)
        peer = peers_by_host.get(device["id"], {})
        online = bool(peer.get("online")) or route["preferred"] != "unreachable"
        row = {**{k: device.get(k) for k in
                  ("id", "label", "hardware", "role", "space", "mode",
                   "user", "os", "lan_hosts")},
               **detail,
               "id": device["id"],
               "is_self": is_self,
               "online": online,
               "tailnet_ip": (peer.get("ips") or [None])[0],
               "last_seen": peer.get("last_seen"),
               "route": route,
               "health": ("online" if online and route["preferred"]
                          in ("self", "lan-direct") else
                          "degraded" if online else "offline")}
        return row

    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        devices = list(pool.map(build, DEVICES))
    report = {
        "ok": True,
        "generated_at": datetime.now(UTC).isoformat(),
        "this_device": local["id"],
        "routing_policy": (
            "LAN-direct first at home (SSH tunnel over the LAN); "
            "Tailscale Serve/MagicDNS fallback when away."),
        "tailnet": {k: tailnet.get(k) for k in
                    ("available", "backend_state", "magic_dns_suffix",
                     "tailnet", "serve")},
        "devices": devices,
        "summary": {
            "online": sum(1 for d in devices if d["online"]),
            "lan_direct": sum(1 for d in devices
                              if d["route"]["preferred"] == "lan-direct"),
            "tailscale_fallback": sum(
                1 for d in devices
                if d["route"]["preferred"] == "tailscale-fallback"),
            "unreachable": sum(1 for d in devices
                               if d["route"]["preferred"] == "unreachable"),
            "sync_attention": sum(
                len((d.get("sync_debt") or {}).get("attention", []))
                for d in devices),
        },
    }
    _CACHE.update({"at": now, "report": report})
    return report
