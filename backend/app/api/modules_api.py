"""Settings > Modules: one card per installed repo, on/off toggle.

Separate from uiHub main navigation. Fred toggles modules to confirm how
the ecosystem behaves with each one off. Safe disable only: the toggle
writes modules.toml (text-editable) and an audit line; it never deletes
or moves code and never touches data or secrets. Off is reported as
``disabled`` distinctly from ``down``; re-enabling restores exactly.
MarkSmith itself cannot be toggled off from inside MarkSmith.
"""
from __future__ import annotations

import json
import os
import subprocess
import tomllib
from datetime import datetime, timezone
from pathlib import Path

from aiohttp import web

# Extra installed repos not (yet) in the Sonic registry.
_EXTRA = [
    {"name": "wp-operations", "repo": "fredporter/wp-operations",
     "role": "manual-only WordPress dev engine/dashboard"},
]
# Warnings shown on the card before Fred turns a module off.
_WARNINGS = {
    "snackbar": "Secret broker and device sync unavailable while off.",
    "feedmachine": "Feeds and social (CogSend) unavailable while off.",
    "marksmith": "Core: cannot be turned off from inside MarkSmith.",
}
_CORE = {"marksmith"}


def _code_root() -> Path:
    return Path(os.environ.get("MARKSMITH_CODE_ROOT", Path.home() / "Code"))


def config_path() -> Path:
    override = os.environ.get("MARKSMITH_MODULES_TOML")
    if override:
        return Path(override)
    return Path.home() / "Documents" / "Vault" / "Snackbar" / "modules.toml"


def _slug(name: str) -> str:
    return name.strip().lower().replace(" ", "-")


def _registry() -> list[dict]:
    rows: list[dict] = []
    registry = _code_root() / "SonicScrewdriver" / "registry.toml"
    if registry.is_file():
        try:
            data = tomllib.loads(registry.read_text())
            rows.extend(data.get("product", []))
        except (OSError, tomllib.TOMLDecodeError):
            pass
    known = {_slug(str(r.get("name", ""))) for r in rows}
    rows.extend(r for r in _EXTRA if _slug(r["name"]) not in known)
    return rows


def read_enabled() -> dict[str, bool]:
    path = config_path()
    if not path.is_file():
        return {}
    try:
        data = tomllib.loads(path.read_text())
    except (OSError, tomllib.TOMLDecodeError):
        return {}
    out: dict[str, bool] = {}
    for key, value in (data.get("modules") or {}).items():
        if isinstance(value, bool):
            out[_slug(key)] = value
        elif isinstance(value, dict) and isinstance(value.get("enabled"), bool):
            out[_slug(key)] = value["enabled"]
    return out


def _write_enabled(enabled: dict[str, bool]) -> Path:
    path = config_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "# Modules on/off (Settings > Modules). Text-editable.",
        "# Off never deletes code or data; re-enabling restores exactly.",
        "[modules]",
    ]
    lines += [f"{key} = {str(enabled[key]).lower()}" for key in sorted(enabled)]
    tmp = path.with_suffix(".toml.tmp")
    tmp.write_text("\n".join(lines) + "\n")
    tmp.replace(path)
    return path


def _audit(module_id: str, enabled: bool) -> None:
    path = config_path().with_name("modules-audit.jsonl")
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a") as fh:
            fh.write(json.dumps({
                "at": datetime.now(timezone.utc).isoformat(),
                "module": module_id, "enabled": enabled,
            }) + "\n")
    except OSError:
        pass


def _git(path: Path, *args: str) -> str:
    try:
        out = subprocess.run(["git", "-C", str(path), *args],
                             capture_output=True, text=True, timeout=5)
        return out.stdout.strip() if out.returncode == 0 else ""
    except (OSError, subprocess.TimeoutExpired):
        return ""


def list_modules() -> list[dict]:
    enabled_map = read_enabled()
    modules = []
    for row in _registry():
        name = str(row.get("name", "")).strip()
        if not name:
            continue
        module_id = _slug(name)
        path = _code_root() / name
        installed = (path / ".git").exists()
        if not installed:
            continue
        enabled = enabled_map.get(module_id, True)
        if module_id in _CORE:
            enabled = True
        modules.append({
            "id": module_id,
            "name": name,
            "repo": row.get("repo", ""),
            "role": row.get("role", ""),
            "path": str(path),
            "branch": _git(path, "rev-parse", "--abbrev-ref", "HEAD"),
            "head": _git(path, "rev-parse", "--short", "HEAD"),
            "kind": "core" if module_id in _CORE else "optional",
            "enabled": enabled,
            "toggleable": module_id not in _CORE,
            "status": ("running" if module_id == "marksmith"
                       else "installed" if enabled else "disabled"),
            "warning": _WARNINGS.get(module_id, ""),
        })
    return modules


def is_module_enabled(module_id: str) -> bool:
    module_id = _slug(module_id)
    if module_id in _CORE:
        return True
    return read_enabled().get(module_id, True)


def set_module_enabled(module_id: str, enabled: bool) -> dict:
    module_id = _slug(module_id)
    known = {m["id"] for m in list_modules()}
    if module_id not in known:
        raise KeyError(module_id)
    if module_id in _CORE and not enabled:
        raise ValueError("MarkSmith is core and cannot be turned off "
                         "from inside MarkSmith.")
    enabled_map = read_enabled()
    enabled_map[module_id] = bool(enabled)
    _write_enabled(enabled_map)
    _audit(module_id, bool(enabled))
    return next(m for m in list_modules() if m["id"] == module_id)


async def handle_list_modules(request):
    import asyncio
    modules = await asyncio.to_thread(list_modules)
    return web.json_response({
        "modules": modules, "count": len(modules),
        "config": str(config_path()),
    })


async def handle_patch_module(request):
    try:
        body = await request.json()
    except Exception:
        body = {}
    if not isinstance(body.get("enabled"), bool):
        return web.json_response(
            {"ok": False, "error": "enabled (boolean) is required"}, status=400)
    import asyncio
    try:
        module = await asyncio.to_thread(
            set_module_enabled, request.match_info["module_id"], body["enabled"])
    except KeyError:
        return web.json_response(
            {"ok": False, "error": "unknown module"}, status=404)
    except ValueError as exc:
        return web.json_response({"ok": False, "error": str(exc)}, status=409)
    return web.json_response({"ok": True, "module": module})


def register_modules_routes(app):
    app.router.add_get("/api/modules", handle_list_modules)
    app.router.add_patch("/api/modules/{module_id}", handle_patch_module)
