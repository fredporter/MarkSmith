"""Depot API: what is installed on this device via Depot, and its status.

Reads the Depot receipts (PIN.md per artifact directory, the same files
``sonic depot manifest`` scans) and probes this device for installed
state. Read-only: never downloads, installs, or modifies artifacts.
"""
from __future__ import annotations

import os
import platform
import re
import shutil
import socket
import subprocess
from pathlib import Path

from aiohttp import web

_SHA = re.compile(r"\b([0-9a-f]{64})\b")
_VERSION = re.compile(r"\b(\d+\.\d+(?:\.\d+)?(?:[-+~][0-9][0-9A-Za-z.-]*)?)\b")
_SOURCE = re.compile(r"https?://\S+")

# Known Depot items: id -> (label, kind, probe)
# probe kinds: binary:<name>, file:<relpath>, docker:<name-substr>, none
_KNOWN = {
    "browsers": ("Browsers", "apt", "binary:google-chrome"),
    "iso": ("Classic Modern Mint ISO", "iso", "file:linuxmint-22.3-cinnamon-64bit.iso"),
    "sonic": ("SonicScrewdriver", "package", "binary:sonic"),
    "ventoy": ("Ventoy", "tool", "file:ventoy-1.1.19/Ventoy2Disk.sh"),
    "cmmint": ("Classic Modern Mint capsule", "capsule", "glob:*.tar.gz"),
    "wordpress-home": ("WordPress home", "container", "docker:wordpress"),
}


def depot_root() -> Path:
    return Path(os.environ.get("MARKSMITH_DEPOT_ROOT", Path.home() / "Code" / "Depot"))


def _parse_pin(pin: Path) -> dict:
    text = pin.read_text(encoding="utf-8", errors="replace")
    sha = _SHA.search(text)
    version = None
    for line in text.splitlines():
        m = _VERSION.search(line)
        if m:
            version = m.group(1)
            break
    source = _SOURCE.search(text)
    title = next((l.lstrip("# ").strip() for l in text.splitlines() if l.startswith("#")), "")
    return {
        "version": version,
        "sha256": sha.group(1) if sha else None,
        "source": source.group(0).rstrip(").,") if source else None,
        "pin_title": title or None,
        "pin": pin.name,
    }


def _probe(kind: str, item_dir: Path) -> tuple[str, str]:
    """Return (status, detail): installed | present | missing | unknown."""
    if kind.startswith("binary:"):
        name = kind.split(":", 1)[1]
        path = shutil.which(name)
        if not path:
            return "missing", f"{name} not on PATH"
        return "installed", path
    if kind.startswith("file:"):
        rel = kind.split(":", 1)[1]
        return ("present", rel) if (item_dir / rel).exists() else ("missing", f"{rel} absent")
    if kind.startswith("glob:"):
        hits = sorted(item_dir.glob(kind.split(":", 1)[1]))
        return ("present", hits[0].name) if hits else ("missing", "no capsule archive")
    if kind.startswith("docker:"):
        needle = kind.split(":", 1)[1]
        if not shutil.which("docker"):
            return "unknown", "docker not on PATH"
        try:
            out = subprocess.run(
                ["docker", "ps", "--format", "{{.Names}}\t{{.Status}}"],
                capture_output=True, text=True, timeout=5,
            ).stdout
        except (OSError, subprocess.TimeoutExpired):
            return "unknown", "docker probe failed"
        for line in out.splitlines():
            if needle in line.lower():
                return "installed", line.replace("\t", " · ")
        return "present", "pinned in Depot, container not running"
    return "unknown", ""


def depot_items(root: Path | None = None) -> dict:
    root = Path(root) if root else depot_root()
    items = []
    if root.is_dir():
        for item_dir in sorted(p for p in root.iterdir() if p.is_dir()):
            item_id = item_dir.name
            label, kind, probe = _KNOWN.get(item_id, (item_id, "artifact", "none"))
            pin_path = item_dir / "PIN.md"
            pin = _parse_pin(pin_path) if pin_path.exists() else {
                "version": None, "sha256": None, "source": None,
                "pin_title": None, "pin": None,
            }
            files = [
                {"name": f.name, "bytes": f.stat().st_size}
                for f in sorted(item_dir.iterdir()) if f.is_file()
            ]
            status, detail = _probe(probe, item_dir)
            if status == "unknown" and files:
                status = "present"
            items.append({
                "id": item_id,
                "name": label,
                "kind": kind,
                "status": status,
                "detail": detail,
                "path": str(item_dir),
                "files": files,
                "bytes": sum(f["bytes"] for f in files),
                **pin,
            })
    from app.api.modules_api import local_device

    return {
        "device": socket.gethostname(),
        "device_id": local_device(),
        "platform": platform.system().lower(),
        "depot": str(root),
        "depot_present": root.is_dir(),
        "items": items,
        "count": len(items),
        "installed": sum(1 for i in items if i["status"] in ("installed", "present")),
    }


async def handle_depot_items(request: web.Request) -> web.Response:
    return web.json_response(depot_items())


def register_depot_routes(app: web.Application) -> None:
    app.router.add_get("/api/depot/items", handle_depot_items)
