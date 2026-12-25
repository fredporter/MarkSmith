"""Agent shells — MarkSmith driven by other agents (Universal system).

Registry: config/agent-shells.toml. One instruction source
(docs/agent-shells/UNIVERSAL.md) generates AGENTS.md / GEMINI.md /
CLAUDE.md. MCP configs generated per shell; secrets only as
snackbar:// references. Status is live: shutil.which + --version.

Endpoints (registered in app/api/routes.py):
  GET /api/agent-shells                 registry + live status
  GET /api/agent-shells/{id}/mcp-config generated config text
  GET /api/agent-shells/instructions    generated instruction files
"""
from __future__ import annotations

import json
import shutil
import subprocess
import tomllib
from pathlib import Path

from aiohttp import web

ROOT = Path(__file__).resolve().parents[3]
REGISTRY = ROOT / "config" / "agent-shells.toml"
UNIVERSAL = ROOT / "docs" / "agent-shells" / "UNIVERSAL.md"


def load_registry() -> dict:
    with REGISTRY.open("rb") as fh:
        return tomllib.load(fh)


def shell_status(shell: dict) -> dict:
    cmd = shell.get("command") or ""
    path = shutil.which(cmd) if cmd else None
    version = None
    if path:
        try:
            out = subprocess.run([path, "--version"], capture_output=True,
                                 text=True, timeout=10)
            version = (out.stdout or out.stderr).strip().splitlines()[0][:80]
        except Exception:
            version = None
    stub = bool(version and "was not found" in version)
    return {**shell, "installed": bool(path) and not stub, "path": path,
            "version": None if stub else version}


def mcp_config(shell_id: str, reg: dict | None = None) -> str:
    reg = reg or load_registry()
    u = reg["universal"]
    stdio = {"command": u["mcp_stdio_command"], "args": u["mcp_stdio_args"],
             "env": u["mcp_env"]}
    if shell_id in ("gemini", "copilot", "claude-code"):
        return json.dumps({"mcpServers": {"marksmith": stdio}}, indent=2)
    if shell_id in ("codex", "grok"):
        args = ", ".join(json.dumps(a) for a in u["mcp_stdio_args"])
        env = ", ".join(f'{k} = "{v}"' for k, v in u["mcp_env"].items())
        return (f'[mcp_servers.marksmith]\ncommand = "{u["mcp_stdio_command"]}"\n'
                f"args = [{args}]\nenv = {{ {env} }}\n")
    if shell_id == "wizolt":
        args = ", ".join(json.dumps(a) for a in u["mcp_stdio_args"])
        return (f'[mcp.marksmith]\ncommand = "{u["mcp_stdio_command"]}"\n'
                f"args = [{args}]\n")
    if shell_id == "muse-code":
        return "gateway registered as: marksmith (stdio, read-only)"
    return f"# {shell_id}: no verified MCP config — see docs/AGENT-SHELLS.md"


def instructions() -> dict[str, str]:
    body = UNIVERSAL.read_text()
    return {"AGENTS.md": body, "GEMINI.md": body, "CLAUDE.md": body}


async def handle_shells(request):
    reg = load_registry()
    return web.json_response({
        "universal": reg["universal"],
        "shells": [shell_status(s) for s in reg["shell"]],
    })


async def handle_mcp_config(request):
    shell_id = request.match_info["id"]
    reg = load_registry()
    if shell_id not in {s["id"] for s in reg["shell"]}:
        raise web.HTTPNotFound(text=f"unknown shell {shell_id}")
    return web.Response(text=mcp_config(shell_id, reg),
                        content_type="text/plain")


async def handle_instructions(request):
    return web.json_response({"files": instructions()})


def register_agent_shells_routes(app):
    app.router.add_get("/api/agent-shells", handle_shells)
    app.router.add_get("/api/agent-shells/instructions", handle_instructions)
    app.router.add_get("/api/agent-shells/{id}/mcp-config", handle_mcp_config)
