"""Settings > Modules: per-device module cards, on/off toggle.

Modules are configurable per home-network device. Catalogue entries carry
platform tags (linux/macos) and capabilities: Linux-only modules (Google
plugin, HomeNook, SonicScrewdriver, WordPress, FeedMaster) never appear
for Macs. Apple snacks and Groovebox never appear for Linux. Product
roles: docs/PRODUCT_ROLES.md. Device config sheets live in modules.toml under
[device.<id>.modules], text-editable, layered over the global [modules]
defaults. Safe disable only: toggles write config + audit, never delete
code/data/secrets. MarkSmith core cannot be toggled off.
"""
from __future__ import annotations

import json
import os
import platform as _platform
import shutil
import socket
import subprocess
import tomllib
from datetime import datetime, timezone
from pathlib import Path

from aiohttp import web

DEVICES = {
    "everland": {"name": "everland", "platform": "linux",
                 "role": "always-on Linux server / vault publisher",
                 "capabilities": ["linux", "docker", "steam", "beacon",
                                  "vault-publisher", "google-lane"]},
    "agentdigital": {"name": "agentdigital", "platform": "macos",
                     "role": "always-on Apple host",
                     "capabilities": ["macos", "apple-intelligence", "icloud",
                                      "apple-snacks", "ollama", "apple-m4-plus"]},
    "wonderland": {"name": "wonderland", "platform": "macos",
                   "role": "workstation",
                   "capabilities": ["macos", "icloud", "apple-snacks"]},
}
_ALIASES = {"freddy-imac": "agentdigital", "freds-imac": "agentdigital",
            "dell": "everland", "linux": "everland", "mac": "wonderland",
            "macbook": "wonderland", "imac": "agentdigital",
            "dell-mint": "everland", "forge": "everland",
            "cmmint": "everland"}
_LEGACY_DEVICE_SECTIONS = {"wonderland": "macbook", "agentdigital": "imac",
                           "everland": "dell-mint"}

# Platform/capability catalogue overrides by module slug.
_CATALOGUE = {
    "marksmith": (["linux", "macos"], ["vault", "binder"]),
    "snackbar": (["linux", "macos"], ["secrets", "sync", "mcp"]),
    "feedmachine": (["linux"], ["feeds", "social"]),  # canonical host dell-mint (2026-12-24); not offered on macOS
    "snackmachine": (["linux", "macos"], ["snack-catalogue"]),
    "publishsmith": (["linux", "macos"], ["publishing"]),
    "ucode": (["linux", "macos"], ["grid-algebra"]),
    "groovebox": (["macos"], ["music"]),
    "homenook": (["linux"], ["home-server-heart", "steam", "beacon"]),
    "sonicscrewdriver": (["linux"], ["distribution"]),
    "wp-operations": (["linux"], ["wordpress-ops"]),
    "global-knowledge": (["linux", "macos"], ["knowledge-bank"]),
    "google-plugin": (["linux"], ["google-lane", "drive", "gmail"]),
    "cogsocial": (["linux"], ["social", "cogsend", "drafts-only"]),
    "usocial": (["linux"], ["social", "feedmachine"]),
    "social-vault": (["linux"], ["social-vault", "vault-publisher"]),
    "apple-snacks": (["macos"], ["apple-snacks", "shortcuts",
                                 "apple-intelligence"]),
    "ollama-addon": (["macos"], ["ollama", "local-model", "apple-m4-plus"]),
}
_EXTRA = [
    {"name": "wp-operations", "repo": "fredporter/wp-operations",
     "role": "manual-only WordPress dev engine/dashboard"},
    {"name": "global-knowledge", "repo": "fredporter/global-knowledge",
     "role": "knowledge bank"},
    {"name": "google-plugin", "repo": "fredporter/uCoreGoo (revived lane)",
     "role": "MarkSmith Google plugin for Linux: Drive/Docs/Gmail lane"},
    {"name": "cogsocial", "repo": "fredporter/CogSocial (local)",
     "role": "CogSocial/uSocial social lane, Linux FeedMaster/Dell only"},
    {"name": "usocial", "repo": "fredporter/uSocial (merged FeedMaster)",
     "role": "uSocial social module, Linux FeedMaster/Dell only"},
    {"name": "social-vault", "repo": "Dell vault",
     "role": "Social vault, Dell canonical, Macs mirror/view only"},
    {"name": "apple-snacks", "repo": "fredporter/Snackbar (Apple)",
     "role": "Apple snacks: Shortcuts, Apple Intelligence, PIM sync"},
    {"name": "ollama-addon", "repo": "fredporter/OllamaAddon (planned)",
     "role": "Ollama local model addon, M4+ Mac only, via Snackbar/MCP"},
]
_WARNINGS = {
    "snackbar": "Secret broker and device sync unavailable while off.",
    "feedmachine": "Hosted on dell-mint (home network). Feeds and social (CogSend) unavailable while off.",
    "marksmith": "Core: cannot be turned off from inside MarkSmith.",
    "ollama-addon": "Local model calls route via Snackbar/MCP while on.",
}
_CORE = {"marksmith"}
# Module slug -> actual checkout directory under ~/Code (name differs).
_PATH_ALIASES = {"ollama-addon": "OllamaAddon", "cogsocial": "CogSocial",
                 "apple-snacks": "SnackMachine"}
_VIRTUAL = {"google-plugin", "cogsocial", "usocial", "social-vault",
            "apple-snacks", "ollama-addon"}


def _code_root() -> Path:
    return Path(os.environ.get("MARKSMITH_CODE_ROOT", Path.home() / "Code"))


def vault_root(system: str | None = None) -> Path:
    """User vault root for this host.

    An explicit vault root wins, using the same env names as
    ``app.knowledge.config.user_vault_root``. Otherwise the default is
    platform-correct: the Dell/Linux vault is ``~/Vaults/User`` while
    macOS keeps ``~/Documents/Vault``. (``settings.vault_root`` still
    defaults to the Mac layout on every host, so it cannot be reused
    for this default yet.)
    """
    explicit = os.environ.get("UDOS_VAULT_ROOT") or os.environ.get(
        "UDOS_USER_VAULT_ROOT")
    if explicit:
        return Path(explicit).expanduser()
    if (system or _platform.system()) == "Linux":
        return Path.home() / "Vaults" / "User"
    return Path.home() / "Documents" / "Vault"


def config_path() -> Path:
    override = os.environ.get("MARKSMITH_MODULES_TOML")
    if override:
        return Path(override)
    return vault_root() / "SnackMachine" / "modules.toml"


def _slug(name: str) -> str:
    return name.strip().lower().replace(" ", "-")


def normalise_device(device: str | None) -> str:
    if not device:
        return local_device()
    key = _slug(device)
    key = _ALIASES.get(key, key)
    if key not in DEVICES:
        raise KeyError(f"unknown device: {device}")
    return key


def local_device() -> str:
    env = os.environ.get("MARKSMITH_DEVICE")
    if env:
        try:
            return normalise_device(env)
        except KeyError:
            pass
    if _platform.system() == "Linux":
        return "everland"
    host = socket.gethostname().lower().split(".")[0]
    if host in {"agentdigital", "imac", "freddyimac"} or "imac" in host:
        return "agentdigital"
    return "wonderland"


def _registry() -> list[dict]:
    rows: list[dict] = []
    for cand in ("SonicScrewdriver-current", "SonicScrewdriver"):
        registry = _code_root() / cand / "registry.toml"
        if registry.is_file():
            try:
                rows.extend(tomllib.loads(registry.read_text()).get("product", []))
                break
            except (OSError, tomllib.TOMLDecodeError):
                pass
    known = {_slug(str(r.get("name", ""))) for r in rows}
    rows.extend(r for r in _EXTRA if _slug(r["name"]) not in known)
    return rows


_MANIFEST_ALIASES = {"sonicscrewdriver": "sonic"}


def _manifest() -> dict[str, dict]:
    """Canonical module manifest (Sonic manifest/modules.toml), if present.

    The catalogue literals above are a fallback view; tier/deps/offline/
    min-RAM/exit-path come from the one manifest when it can be read.
    """
    candidates = []
    env = os.environ.get("SONIC_MODULE_MANIFEST")
    if env:
        candidates.append(Path(env).expanduser())
    for cand in ("SonicScrewdriver", "SonicScrewdriver-current"):
        candidates.append(_code_root() / cand / "manifest" / "modules.toml")
    for path in candidates:
        if path.is_file():
            try:
                rows = tomllib.loads(path.read_text()).get("module", [])
                return {str(r["id"]): r for r in rows if r.get("id")}
            except (OSError, tomllib.TOMLDecodeError, KeyError):
                return {}
    return {}


def _read_config() -> dict:
    path = config_path()
    if not path.is_file():
        return {}
    try:
        return tomllib.loads(path.read_text())
    except (OSError, tomllib.TOMLDecodeError):
        return {}


def _bool_map(table) -> dict[str, bool]:
    out = {}
    for k, v in (table or {}).items():
        if isinstance(v, bool):
            out[_slug(k)] = v
        elif isinstance(v, dict) and isinstance(v.get("enabled"), bool):
            out[_slug(k)] = v["enabled"]
    return out


def read_enabled(device: str | None = None) -> dict[str, bool]:
    data = _read_config()
    out = _bool_map(data.get("modules"))
    if device:
        ident = normalise_device(device)
        sections = data.get("device") or {}
        legacy = _LEGACY_DEVICE_SECTIONS.get(ident)
        if legacy:
            out.update(_bool_map((sections.get(legacy) or {}).get("modules")))
        out.update(_bool_map((sections.get(ident) or {}).get("modules")))
    return out


def _write_config(global_map: dict, device_maps: dict) -> Path:
    path = config_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = ["# Modules per device (Settings > Modules). Text-editable.",
             "# Off never deletes code or data; re-enabling restores exactly.",
             "# Linux-only modules never show on Macs; Apple snacks never on Linux.",
             "[modules]"]
    lines += [f"{k} = {str(global_map[k]).lower()}" for k in sorted(global_map)]
    for dev in sorted(device_maps):
        if dev not in DEVICES:
            continue
        lines += ["", f"[device.{dev}.modules]"]
        lines += [f"{k} = {str(device_maps[dev][k]).lower()}"
                  for k in sorted(device_maps[dev])]
    tmp = path.with_suffix(".toml.tmp")
    tmp.write_text("\n".join(lines) + "\n")
    tmp.replace(path)
    return path


def _device_maps() -> dict[str, dict[str, bool]]:
    data = _read_config()
    sections = data.get("device") or {}
    maps = {}
    for dev in DEVICES:
        merged = {}
        legacy = _LEGACY_DEVICE_SECTIONS.get(dev)
        if legacy:
            merged.update(_bool_map((sections.get(legacy) or {}).get("modules")))
        merged.update(_bool_map((sections.get(dev) or {}).get("modules")))
        maps[dev] = merged
    return maps


def _audit(module_id: str, enabled: bool, device: str) -> None:
    path = config_path().with_name("modules-audit.jsonl")
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a") as fh:
            fh.write(json.dumps({"at": datetime.now(timezone.utc).isoformat(),
                                 "module": module_id, "enabled": enabled,
                                 "device": device}) + "\n")
    except OSError:
        pass


def _git(path: Path, *args: str) -> str:
    try:
        out = subprocess.run(["git", "-C", str(path), *args],
                             capture_output=True, text=True, timeout=5)
        return out.stdout.strip() if out.returncode == 0 else ""
    except (OSError, subprocess.TimeoutExpired):
        return ""


def list_devices() -> list[dict]:
    local = local_device()
    return [{"id": k, **v, "local": k == local,
             "config_section": f"[device.{k}.modules]"}
            for k, v in DEVICES.items()]


def list_modules(device: str | None = None) -> list[dict]:
    dev_id = normalise_device(device)
    dev = DEVICES[dev_id]
    enabled_map = read_enabled(dev_id)
    manifest = _manifest()
    modules = []
    for row in _registry():
        name = str(row.get("name", "")).strip()
        if not name:
            continue
        module_id = _slug(name)
        platforms, capabilities = _CATALOGUE.get(
            module_id, (["linux", "macos"], []))
        # Registry rows may declare platforms explicitly; catalogue wins
        # only when row is silent.
        if row.get("platforms"):
            platforms = [str(p).lower() for p in row["platforms"]]
        if dev["platform"] not in platforms:
            continue
        # Device capability gate: ollama only where capability present.
        if module_id in {"google-plugin", "cogsocial", "usocial",
                         "social-vault"} and "google-lane" not in dev["capabilities"]:
            continue
        if module_id == "ollama-addon" and not (
                {"ollama", "apple-m4-plus"} <= set(dev["capabilities"])):
            continue
        path = _code_root() / _PATH_ALIASES.get(module_id, name)
        # Dell checkout is SonicScrewdriver-current; the registry name is
        # SonicScrewdriver. Resolve the alias so an installed module is
        # not silently dropped from its own device's presentation.
        if not (path / ".git").exists() and (_code_root() / f"{name}-current" / ".git").exists():
            path = _code_root() / f"{name}-current"
        installed_local = (path / ".git").exists()
        is_local = dev_id == normalise_device(local_device())
        # Virtual catalogue entries show for their platform even without
        # a repo checkout, but honestly: declared, not installed/enabled.
        virtual = module_id in _VIRTUAL
        if is_local and not installed_local and not virtual:
            continue
        enabled = enabled_map.get(module_id, True)
        if module_id in _CORE:
            enabled = True
        # Declared-only: no checkout here, or the Ollama addon whose
        # binary is not installed (iMac sheet only, 2026-12-24).
        # Enabled+installed must agree.
        declared_only = bool(is_local and (not installed_local or (
            module_id == "ollama-addon" and shutil.which("ollama") is None)))
        if declared_only:
            enabled = False
        status = ("running" if module_id == "marksmith" and is_local
                  else "declared" if declared_only
                  else "installed" if enabled else "disabled")
        modules.append({
            "id": module_id, "name": name, "repo": row.get("repo", ""),
            "role": row.get("role", ""), "path": str(path) if is_local else "",
            "branch": _git(path, "rev-parse", "--abbrev-ref", "HEAD") if is_local and installed_local else "",
            "head": _git(path, "rev-parse", "--short", "HEAD") if is_local and installed_local else "",
            "kind": "core" if module_id in _CORE else "optional",
            "enabled": enabled, "toggleable": module_id not in _CORE,
            "declared_only": declared_only, "status": status,
            "warning": _WARNINGS.get(module_id, ""),
            "platforms": platforms, "capabilities": capabilities,
            "device": dev_id, "platform": dev["platform"],
            "installed": installed_local if is_local else None,
            **({"manifest_id": entry["id"], "tier": entry.get("tier"),
                "deps": entry.get("deps", []), "offline": entry.get("offline"),
                "min_ram_mb": entry.get("min_ram_mb"),
                "exit_path": entry.get("exit_path", ""),
                "surfaces": entry.get("surfaces", [])}
               if (entry := manifest.get(_MANIFEST_ALIASES.get(module_id, module_id)))
               else {}),
        })
    return modules


def is_module_enabled(module_id: str, device: str | None = None) -> bool:
    module_id = _slug(module_id)
    if module_id in _CORE:
        return True
    if module_id == "ollama-addon" and shutil.which("ollama") is None:
        return False  # declared-only until Fred installs it on the iMac
    # No device named means this device: per-device config must be read,
    # or a toggle written to [device.<id>.modules] would never be seen.
    return read_enabled(device or local_device()).get(module_id, True)


def set_module_enabled(module_id: str, enabled: bool,
                       device: str | None = None) -> dict:
    dev_id = normalise_device(device)
    module_id = _slug(module_id)
    known = {m["id"] for m in list_modules(dev_id)}
    if module_id not in known:
        raise KeyError(module_id)
    if module_id in _CORE and not enabled:
        raise ValueError("MarkSmith is core and cannot be turned off "
                         "from inside MarkSmith.")
    device_maps = _device_maps()
    device_maps.setdefault(dev_id, {})[module_id] = bool(enabled)
    _write_config(_bool_map(_read_config().get("modules")), device_maps)
    _audit(module_id, bool(enabled), dev_id)
    return next(m for m in list_modules(dev_id) if m["id"] == module_id)


def put_device_config(device: str, modules: dict) -> list[dict]:
    dev_id = normalise_device(device)
    known = {m["id"] for m in list_modules(dev_id)}
    device_maps = _device_maps()
    for key, value in (modules or {}).items():
        module_id = _slug(str(key))
        if module_id not in known:
            raise KeyError(module_id)
        if not isinstance(value, bool):
            raise ValueError(f"{module_id}: enabled must be boolean")
        if module_id in _CORE and not value:
            raise ValueError("MarkSmith is core and cannot be turned off.")
        device_maps.setdefault(dev_id, {})[module_id] = value
        _audit(module_id, value, dev_id)
    _write_config(_bool_map(_read_config().get("modules")), device_maps)
    return list_modules(dev_id)


async def handle_list_modules(request):
    import asyncio
    try:
        device = normalise_device(request.query.get("device"))
    except KeyError as exc:
        return web.json_response({"ok": False, "error": str(exc)}, status=400)
    modules = await asyncio.to_thread(list_modules, device)
    return web.json_response({
        "modules": modules, "count": len(modules), "device": device,
        "platform": DEVICES[device]["platform"], "devices": list_devices(),
        "config": str(config_path()),
    })


async def handle_list_devices(request):
    return web.json_response({"devices": list_devices(),
                              "local_device": local_device()})


async def handle_put_config(request):
    try:
        body = await request.json()
    except Exception:
        body = {}
    import asyncio
    try:
        modules = await asyncio.to_thread(
            put_device_config, body.get("device"), body.get("modules") or {})
    except KeyError as exc:
        return web.json_response({"ok": False, "error": str(exc)}, status=400)
    except ValueError as exc:
        return web.json_response({"ok": False, "error": str(exc)}, status=409)
    return web.json_response({"ok": True, "device": normalise_device(body.get("device")),
                              "modules": modules, "count": len(modules)})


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
            set_module_enabled, request.match_info["module_id"],
            body["enabled"], body.get("device") or request.query.get("device"))
    except KeyError:
        return web.json_response(
            {"ok": False, "error": "unknown module for device"}, status=404)
    except ValueError as exc:
        return web.json_response({"ok": False, "error": str(exc)}, status=409)
    return web.json_response({"ok": True, "module": module})


async def handle_product_role(request):
    from app.product_roles import snapshot
    role = request.query.get("role")
    try:
        payload = snapshot(role) if role else snapshot()
    except KeyError as exc:
        return web.json_response({"ok": False, "error": str(exc)}, status=404)
    return web.json_response({"ok": True, **payload})


def register_modules_routes(app):
    app.router.add_get("/api/modules", handle_list_modules)
    app.router.add_get("/api/modules/devices", handle_list_devices)
    app.router.add_get("/api/product-role", handle_product_role)
    app.router.add_put("/api/modules/config", handle_put_config)
    app.router.add_patch("/api/modules/{module_id}", handle_patch_module)
