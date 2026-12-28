"""Space API: Spaces (formerly Workspaces), Tailscale and CogSocial config.

Fred, 2026-12-25: "Workspace becomes Space. update all Space names in
line with new device names: wonderland, everland, agentdigital, add
Space tailscale and cogsocial (if applicable) config tabs to Space."
Mapping confirmed by Fred: wonderland=fredporter,
agentdigital=fitzroysttheatre, everland=wizard (Developer Mode gated).

Stable internal ids and secret namespaces keep the old ids
(``snackbar/feedmachine/<id>/*``); only the user-visible Space names
change. Secret values are never read here — presence only.

Endpoints:
  GET /api/system/space            — Space roster + this device
  GET /api/system/space/tailscale  — this device, peers, Serve, config
  GET /api/system/space/cogsocial  — CogSocial applicability + presence
"""
from __future__ import annotations

import json
import os
import platform
import shutil
import socket
import subprocess
from pathlib import Path

from aiohttp import web

from app.core.settings import settings

# id is the stable internal id (data + secret namespaces); name is the
# user-visible Space name. Aliases resolve old ids/names to the Space.
SPACES = [
    {
        "id": "fredporter",
        "name": "wonderland",
        "mode": "User",
        "note": "Personal social Space, owned by FeedMachine.",
    },
    {
        "id": "fitzroysttheatre",
        "name": "agentdigital",
        "mode": "User",
        "note": "Fitzroy Street Theatre social Space, owned by FeedMachine.",
    },
    {
        "id": "wizard",
        "name": "everland",
        "mode": "Developer Mode",
        "note": "Advanced and dev Space; user and Space secrets stay in separate lists.",
    },
]

_ALIASES = {space["id"]: space for space in SPACES}
_ALIASES.update({space["name"]: space for space in SPACES})


def resolve_space(value: str | None) -> dict | None:
    """Resolve a Space by stable id, display name or legacy alias."""
    if not value:
        return None
    return _ALIASES.get(value.strip().lower())


def space_display_name(value: str | None) -> str:
    space = resolve_space(value)
    return space["name"] if space else (value or "")


def _device_identity() -> dict:
    identity = {}
    path = settings.udos_home / "data" / "identity.json"
    try:
        identity = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        identity = {}
    return {
        "hostname": socket.gethostname(),
        "device_name": identity.get("device_name") or None,
        "platform": platform.system(),
    }


# ─── Tailscale ────────────────────────────────────────────────────────

_TAILSCALE_CANDIDATES = [
    "/Applications/Tailscale.app/Contents/MacOS/Tailscale",
    "/usr/local/bin/tailscale",
    "/opt/homebrew/bin/tailscale",
    "/usr/bin/tailscale",
]

# Editable config-sheet values (variables store preferences). Applying a
# device-name or Serve change to Tailscale itself needs the GUI/sudo
# step the panel names; these values are the recorded intent.
TAILSCALE_CONFIG_KEYS = (
    "tailscale_device_name",
    "tailscale_serve_port",
    "tailscale_bridge_port",
)
TAILSCALE_CONFIG_DEFAULTS = {
    "tailscale_device_name": "",
    "tailscale_serve_port": "8443",
    "tailscale_bridge_port": "8490",
}


def _tailscale_cli() -> str | None:
    found = shutil.which("tailscale")
    if found:
        return found
    for candidate in _TAILSCALE_CANDIDATES:
        if Path(candidate).exists():
            return candidate
    return None


def _run_cli(cli: str, args: list[str]) -> dict | None:
    # TERM set: the macOS Tailscale app binary only enters CLI mode
    # with a terminal type present; without it, it tries the GUI and
    # fails under LaunchAgents (verified live on MacBook 2026-12-25).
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


def _tailscale_config() -> dict:
    from app.api.variables_api import _load_variables

    try:
        values = _load_variables()
    except (OSError, ValueError):
        values = {}
    return {
        key: str(values.get(key) or TAILSCALE_CONFIG_DEFAULTS[key])
        for key in TAILSCALE_CONFIG_KEYS
    }


# ─── CogSocial ────────────────────────────────────────────────────────

# CogSocial is the everland social lane (modules registry: linux-only,
# drafts-only). Social spaces come from FeedMachine's workspaces.toml
# registry (wizard/dev excluded); on macOS the tab still shows each
# space's settings/pending state and secret presence, and create-space
# writes proxy to everland. Secret values are never read here.
_COGSOCIAL_SECRET_KINDS = ("app-encryption-key", "api-token",
                           "cloudflare-api-token")
_SOCIAL_FALLBACK = [
    {"id": "fredporter", "display_name": "Fred Porter"},
    {"id": "fitzroysttheatre", "display_name": "Fitzroy St Theatre"},
    {"id": "grindr-musical", "display_name": "Grindr Musical"},
    {"id": "baby-shark", "display_name": "Baby Shark"},
]


def _social_spaces() -> list[dict]:
    """Registry social spaces (settings only, no secret values)."""
    import tomllib
    path = Path.home() / "Code" / "Feedmachine" / "workspaces.toml"
    try:
        rows = tomllib.loads(path.read_text(encoding="utf-8")).get("workspace", [])
    except (OSError, tomllib.TOMLDecodeError):
        rows = []
    spaces = []
    for row in rows:
        if not isinstance(row, dict) or row.get("kind", "social") != "social":
            continue
        cf = row.get("cloudflare") if isinstance(row.get("cloudflare"), dict) else {}
        feed = row.get("feed") if isinstance(row.get("feed"), dict) else {}
        media = row.get("media") if isinstance(row.get("media"), dict) else {}
        integrations = row.get("integrations") if isinstance(
            row.get("integrations"), dict) else {}
        spaces.append({
            "id": row.get("id", ""),
            "display_name": row.get("display_name") or row.get("id", ""),
            "timezone": row.get("timezone", ""),
            "channels": row.get("channels", []),
            "handles": row.get("handles", {}),
            "cloudflare": {key: cf.get(key, "") for key in (
                "account_label", "profile", "worker_name", "worker_url",
                "zone", "tunnel_name", "status")},
            "feed": {key: feed.get(key, "") for key in (
                "title", "format", "path", "public_url")},
            "feed_publish_enabled": bool(feed.get("publish_enabled")),
            "drafts_only": row.get("drafts_only") is not False,
            "scheduling_enabled": bool(row.get("scheduling_enabled"))
            and row.get("drafts_only") is False,
            "integrations": {key: integrations.get(key, "") for key in (
                "meta_ad_account_id", "binder", "flicket_event",
                "gmail_label", "gmail_query", "wordpress_site")},
            "media": {key: media.get(key, "") for key in (
                "library_path", "staging", "sync_rule", "r2_binding")},
        })
    return spaces or [dict(row) for row in _SOCIAL_FALLBACK]


def _secret_present(namespace: str) -> bool | None:
    try:
        from snackbar import secrets

        return bool(secrets.exists(namespace, "feedmachine"))
    except Exception:
        return None


def cogsocial_status(system: str | None = None, root: Path | None = None) -> dict:
    system = system or platform.system()
    root = root or (settings.udos_root / "CogSocial")
    applicable = system == "Linux"
    spaces = []
    for space in _social_spaces():
        secrets = {
            kind: _secret_present(f"snackbar/feedmachine/{space['id']}/{kind}")
            for kind in _COGSOCIAL_SECRET_KINDS
        }
        cf = space.get("cloudflare") or {}
        pending = []
        if not cf.get("worker_url"):
            pending.append("cloudflare worker pending (own account/zone/worker)")
        pending += [f"secret missing: {kind}"
                    for kind, present in secrets.items() if present is False]
        if not space.get("handles"):
            pending.append("social handles pending")
        spaces.append({**space, "name": space["display_name"],
                       "mode": "User", "secrets": secrets,
                       "pending": pending})
    return {
        "applicable": applicable,
        "hosted_on": "everland",
        "hosted_url": "https://everland.tailc7bdeb.ts.net:8443",
        "reason": None if applicable else (
            "CogSocial runs on everland (Linux FeedMachine host). "
            "This device proxies space settings/feed/media to everland "
            "over tailnet; vaults stay canonical there."
        ),
        "installed": root.exists(),
        "drafts_only": True,
        "spaces": spaces,
    }


# ─── Handlers ─────────────────────────────────────────────────────────

async def handle_get_space(request: web.Request) -> web.Response:
    return web.json_response(
        {"spaces": SPACES, "device": _device_identity()},
        headers={"Cache-Control": "no-store"},
    )


async def handle_get_space_tailscale(request: web.Request) -> web.Response:
    cli = _tailscale_cli()
    status = _run_cli(cli, ["status", "--json"]) if cli else None
    serve = _run_cli(cli, ["serve", "status", "--json"]) if cli else None
    view = parse_tailscale_status(status)
    view.update({
        "cli": cli,
        "device": _device_identity(),
        "serve": parse_serve_status(serve),
        "config": _tailscale_config(),
        "setup_step": (
            "Rename this device or change Serve mappings in the "
            "Tailscale app (GUI) or with sudo: "
            "tailscale set --hostname=<name>, then "
            "tailscale serve --bg --https=<port> http://localhost:5175. "
            "Re-check here afterwards."
        ),
    })
    return web.json_response(view, headers={"Cache-Control": "no-store"})


async def handle_get_space_cogsocial(request: web.Request) -> web.Response:
    return web.json_response(
        cogsocial_status(), headers={"Cache-Control": "no-store"}
    )


def register_space_routes(app) -> None:
    app.router.add_get("/api/system/space", handle_get_space)
    app.router.add_get("/api/system/space/tailscale", handle_get_space_tailscale)
    app.router.add_get("/api/system/space/cogsocial", handle_get_space_cogsocial)
