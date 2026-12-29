"""Unified Services API — server services and host tools.

This endpoint presents one typed list so the UI renders infrastructure
processes and installed host runtimes side by side. The local stdio MCP gateway
is launched by external clients and is not an internal service daemon.

GET /api/services — merged services list with summary.
"""

from __future__ import annotations

import logging
import os
import shutil
import socket
import subprocess
from pathlib import Path as _Path
from typing import Any

from aiohttp import web

log = logging.getLogger("ucore.api.services")

# Removed from the Server surface: Ollama belongs to SnackMachine (models);
# Docker/container surfaces were retired, so its CLI probe goes too.
_REMOVED_TOOLS = {"ollama", "docker"}
# Developer Mode only (Fred, 2026-12-18): hidden unless Developer Mode is on.
_DEVELOPER_ONLY_TOOLS = {"git", "github_cli"}
_TOOL_DESCRIPTIONS = {
    "python": "Backend runtime (one .venv)",
    "node": "Frontend and MCP runtime (Depot-pinned)",
    "git": "Vault history and source control",
    "github_cli": "Repository administration",
}
_EXTRA_PATH = "/opt/homebrew/bin:/usr/local/bin:" + os.environ.get("PATH", "")


def _binary_version(name: str) -> str:
    exe = shutil.which(name, path=_EXTRA_PATH)
    if not exe:
        return ""
    try:
        out = subprocess.run([exe, "--version"], capture_output=True, text=True, timeout=3)
        return (out.stdout or out.stderr).strip().splitlines()[0][:60]
    except Exception:
        return ""


def _depot_in_use() -> list[dict[str, Any]]:
    """Depot artifacts actually in use on this host, probed live."""
    rows: list[dict[str, Any]] = []
    for tool_id, name, desc in [
        ("pnpm", "pnpm", "Frontend package manager (Depot)"),
        ("colima", "Colima", "Container runtime host (Depot)"),
    ]:
        version = _binary_version(tool_id)
        if version:
            rows.append({"id": tool_id, "name": name, "kind": "tool",
                         "description": desc, "status": "up", "port": 0,
                         "type": "host",
                         "meta": {"installed": True, "version": version,
                                  "running": tool_id == "colima", "source": "Depot"}})
    depot = _Path.home() / "Code" / "Depot"
    packs = sorted(depot.glob("cogsend-*.pack")) if depot.is_dir() else []
    if packs:
        version = packs[-1].stem.removeprefix("cogsend-")
        rows.append({"id": "cogsend", "name": "CogSend", "kind": "tool",
                     "description": "FeedMaster social scheduler (Depot pack)",
                     "status": "up", "port": 0, "type": "host",
                     "meta": {"installed": True, "version": version,
                              "running": False, "source": "Depot"}})
    # MCP HTTP gateway (Depot udos-mcp bundle), LaunchAgent on 8485.
    try:
        with socket.create_connection(("127.0.0.1", 8485), timeout=1):
            mcp_up = True
    except OSError:
        mcp_up = False
    rows.append({"id": "mcp-http", "name": "MCP HTTP", "kind": "mcp",
                 "description": "MarkSmith MCP gateway (Depot udos-mcp)",
                 "status": "up" if mcp_up else "down", "port": 8485,
                 "type": "system", "actions": [],
                 "meta": {"endpoint": "127.0.0.1:8485", "source": "Depot"}})
    return rows


async def handle_list_services(request: web.Request) -> web.Response:
    """GET /api/services — merged services and host tools."""
    store = request.app.get("_server_store")
    services: list[dict[str, Any]] = []
    # 1. Server services — probed infra processes
    if store is not None:
        try:
            from app.surfaces.server import _probe_all

            for svc in await _probe_all(store):
                services.append(
                    {
                        "id": svc.get("name", ""),
                        "name": svc.get("name", ""),
                        "kind": "service",
                        "description": svc.get("description", ""),
                        "status": svc.get("status", "down"),
                        "port": svc.get("port", 0),
                        "type": svc.get("type", "system"),
                        "actions": svc.get("recoveryActions", []),
                        "meta": {"uptime": svc.get("uptime", 0)},
                    }
                )
        except Exception as exc:
            log.warning("Server services gather failed: %s", exc)

    # 2. Host tools — installed runtimes (git, docker, node, python, ...)
    try:
        from app.tools.registry import list_tools as list_host_tools

        for tool in await list_host_tools():
            ti = tool.model_dump()
            if str(ti.get("id", "")).lower() in _REMOVED_TOOLS:
                continue
            services.append(
                {
                    "id": ti.get("id", ""),
                    "name": ti.get("name", ti.get("id", "")),
                    "kind": "tool",
                    "description": ti.get("description", "") or _TOOL_DESCRIPTIONS.get(str(ti.get("id", "")), ""),
                    "status": "up" if ti.get("installed") else "down",
                    "port": 0,
                    "type": "host",
                    "meta": {
                        "installed": ti.get("installed"),
                        "version": ti.get("version", ""),
                        "running": ti.get("running"),
                        "developer_only": str(ti.get("id", "")) in _DEVELOPER_ONLY_TOOLS,
                        "source": "Depot" if str(ti.get("id", "")) == "node" else "",
                    },
                }
            )
    except Exception as exc:
        log.warning("Host tools gather failed: %s", exc)

    # 3. Depot artifacts in use (pnpm, Colima, CogSend, MCP gateway).
    try:
        known = {s["id"] for s in services}
        services.extend(r for r in _depot_in_use() if r["id"] not in known)
    except Exception as exc:
        log.warning("Depot services gather failed: %s", exc)

    statuses = [s["status"] for s in services]
    kinds: dict[str, int] = {}
    for s in services:
        kinds[s["kind"]] = kinds.get(s["kind"], 0) + 1

    return web.json_response(
        {
            "services": services,
            "count": len(services),
            "summary": {
                "total": len(services),
                "up": statuses.count("up"),
                "degraded": statuses.count("degraded"),
                "down": statuses.count("down"),
            },
            "by_kind": kinds,
        }
    )


def register_services_routes(app: web.Application) -> None:
    """Register unified Services API routes."""
    app.router.add_get("/api/services", handle_list_services)
    log.debug("Services API routes registered")
