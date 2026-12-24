"""Ollama settings/status: M4+ Mac only (Fred, 2026-12-24).

Eligibility is a device capability, not a display preference: macOS on
Apple silicon M4 or later. Other hosts get an honest ineligible status
and the UI hides the card/tab. Status probes loopback Ollama only;
no model download, no inference, no secrets.
"""
from __future__ import annotations

import asyncio
import json
import platform as _platform
import re
import shutil
import subprocess
import urllib.request
from functools import lru_cache

from aiohttp import web

_CHIP = re.compile(r"Apple M(\d+)")


def chip_generation(brand: str) -> int | None:
    match = _CHIP.search(brand or "")
    return int(match.group(1)) if match else None


def eligible(platform_name: str, brand: str) -> bool:
    generation = chip_generation(brand)
    return platform_name == "Darwin" and generation is not None and generation >= 4


@lru_cache(maxsize=1)
def local_chip() -> str:
    if _platform.system() != "Darwin":
        return ""
    try:
        return subprocess.run(
            ["/usr/sbin/sysctl", "-n", "machdep.cpu.brand_string"],
            capture_output=True, text=True, timeout=3, check=False,
        ).stdout.strip()
    except OSError:
        return ""


def _get_json(url: str) -> dict:
    with urllib.request.urlopen(url, timeout=2) as response:  # loopback only
        return json.loads(response.read().decode("utf-8"))


def ollama_status() -> dict:
    system = _platform.system()
    chip = local_chip()
    is_eligible = eligible(system, chip)
    models: list[dict] = []
    online = False
    if is_eligible:
        try:
            tags = _get_json("http://127.0.0.1:11434/api/tags")
            online = True
            running = set()
            try:
                ps = _get_json("http://127.0.0.1:11434/api/ps")
                running = {m.get("name") for m in ps.get("models", [])}
            except Exception:
                pass
            for model in tags.get("models", []):
                name = model.get("name", "")
                models.append({
                    "name": name,
                    "size_gb": round((model.get("size") or 0) / 1e9, 2),
                    "running": name in running,
                })
        except Exception:
            online = False
    try:
        from app.core.settings import settings
        default_model = settings.ollama_default_model
    except Exception:
        default_model = "llama3.2:3b"
    names = [m["name"] for m in models]
    if names and default_model not in names:
        default_model = "llama3.2:3b" if "llama3.2:3b" in names else names[0]
    return {
        "eligible": is_eligible,
        "requirement": "M4+ Mac",
        "platform": system,
        "chip": chip or None,
        "online": online,
        "installed": online or shutil.which("ollama") is not None,
        "models": models,
        "default_model": default_model,
        "bridge": {
            "route": "Snackbar/MCP bridge (tailnet-only)",
            "host": "this Mac",
            "endpoint": "127.0.0.1:11434 (loopback only)",
        },
        "reason": None if is_eligible else
            "Ollama settings are available on M4+ Macs only.",
    }


async def handle_ollama_status(_request):
    return web.json_response(await asyncio.to_thread(ollama_status))


def register_ollama_settings_routes(app) -> None:
    app.router.add_get("/api/ollama/status", handle_ollama_status)
