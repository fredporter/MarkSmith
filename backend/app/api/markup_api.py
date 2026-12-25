"""Markup notes: Fred right-clicks a view, note lands for Muse.

Schema v3 stores a human-readable summary line followed by a fenced JSON
diagnostics block (browser UA/client hints, viewport/screen, click point
with offset inside the element, element identity incl. role/accessible
name/component/selector/size/computed styles, point stack, ancestors, and
icon-font ligature-vs-glyph evidence). Every note carries an automatic
annotated viewport screenshot; the image is saved under the MarkSmith
data dir (never Vault/git — no binaries in Vault) and referenced by path
from the summary line and the JSON. A failed capture is recorded with
its reason in both places; the note still saves.
"""
from __future__ import annotations

import base64
import binascii
import json
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from aiohttp import web

NOTES = Path.home() / "Documents/Vault/index/markup-notes.md"


def _screenshot_dir() -> Path:
    """Local non-git home for markup screenshots (data dir, like captures).

    Resolved live so tests/hosts can redirect settings.data_dir.
    """
    from app.core.settings import settings

    return Path(settings.data_dir).expanduser() / "markup-screenshots"


# Back-compat name for tests/tools that monkeypatch a fixed directory.
SCREENSHOT_DIR: Path | None = None
MAX_DIAGNOSTICS_BYTES = 100_000
MAX_SCREENSHOT_BYTES = 3_000_000

_IMAGE_TYPES = {
    "image/jpeg": (".jpg", b"\xff\xd8\xff"),
    "image/png": (".png", b"\x89PNG\r\n\x1a\n"),
}


def _one_line(value: Any, limit: int = 500) -> str:
    return " ".join(str(value or "").split())[:limit]


def _save_screenshot(screenshot: Any) -> dict[str, Any]:
    """Validate and save an opt-in screenshot; return metadata, never bytes."""
    if not isinstance(screenshot, dict):
        return {"status": "not-requested", "path": None}
    status = str(screenshot.get("status") or "not-requested")
    metadata: dict[str, Any] = {
        "status": status,
        "path": None,
        "mimeType": screenshot.get("mimeType"),
        "width": screenshot.get("width"),
        "height": screenshot.get("height"),
        "annotated": screenshot.get("annotated"),
        "method": screenshot.get("method"),
    }
    if screenshot.get("error"):
        metadata["error"] = _one_line(screenshot["error"], 300)
    if status != "captured":
        return metadata

    data_url = screenshot.get("dataUrl")
    if not isinstance(data_url, str) or "," not in data_url:
        return {**metadata, "status": "error", "error": "missing screenshot data URL"}
    header, encoded = data_url.split(",", 1)
    mime_type = header.removeprefix("data:").removesuffix(";base64")
    image_type = _IMAGE_TYPES.get(mime_type)
    if image_type is None or not header.endswith(";base64"):
        return {**metadata, "status": "error", "error": f"unsupported screenshot type: {mime_type}"}
    suffix, magic = image_type
    try:
        raw = base64.b64decode(encoded, validate=True)
    except (binascii.Error, ValueError):
        return {**metadata, "status": "error", "error": "screenshot is not valid base64"}
    if len(raw) > MAX_SCREENSHOT_BYTES:
        return {**metadata, "status": "error", "error": "screenshot exceeds size limit"}
    if not raw.startswith(magic):
        return {**metadata, "status": "error", "error": "screenshot bytes do not match declared type"}

    directory = SCREENSHOT_DIR if SCREENSHOT_DIR is not None else _screenshot_dir()
    directory.mkdir(parents=True, exist_ok=True)
    filename = f"{time.strftime('%Y%m%d-%H%M%S')}-{uuid.uuid4().hex[:8]}{suffix}"
    path = directory / filename
    path.write_bytes(raw)
    return {
        **metadata,
        "status": "saved",
        "mimeType": mime_type,
        "path": str(path),
        "bytes": len(raw),
    }


def _bounded_diagnostics(diagnostics: Any) -> Any:
    if not isinstance(diagnostics, dict):
        return None
    encoded = json.dumps(diagnostics, ensure_ascii=False)
    if len(encoded.encode("utf-8")) <= MAX_DIAGNOSTICS_BYTES:
        return diagnostics
    return {
        "truncated": True,
        "reason": f"diagnostics exceeded {MAX_DIAGNOSTICS_BYTES} bytes",
        "keys": sorted(diagnostics.keys()),
    }


def build_record(data: dict[str, Any], request_headers: Any) -> dict[str, Any]:
    diagnostics = _bounded_diagnostics(data.get("diagnostics"))
    screenshot = _save_screenshot(data.get("screenshot"))
    if isinstance(diagnostics, dict):
        # The saved path replaces the placeholder captured in the browser.
        diagnostics = {**diagnostics, "screenshot": screenshot}
    route = _one_line(
        data.get("path")
        or (diagnostics.get("route") if isinstance(diagnostics, dict) else ""),
        500,
    )
    diag_click = diagnostics.get("click") if isinstance(diagnostics, dict) else None
    if isinstance(diag_click, dict) and diag_click.get("clientX") is not None:
        click = {
            "x": diag_click.get("clientX"),
            "y": diag_click.get("clientY"),
            "pageX": diag_click.get("pageX"),
            "pageY": diag_click.get("pageY"),
            "offsetInElement": diag_click.get("offsetInElement"),
        }
    else:
        click = {"x": data.get("x"), "y": data.get("y")}
    return {
        "schemaVersion": 3,
        "receivedAt": datetime.now(timezone.utc).isoformat(),
        "capturedAt": diagnostics.get("capturedAt") if isinstance(diagnostics, dict) else None,
        "route": route,
        "note": str(data.get("note") or ""),
        "target": str(data.get("target") or "")[:300],
        "click": click,
        # Fallback so even an old cached frontend still records the browser.
        "requestUserAgent": request_headers.get("User-Agent"),
        "diagnostics": diagnostics,
        "screenshot": screenshot,
    }


def format_record(record: dict[str, Any]) -> str:
    click = record.get("click") or {}
    shot = record.get("screenshot") or {}
    if shot.get("status") == "saved" and shot.get("path"):
        shot_text = f"screenshot: {shot['path']}"
    elif shot.get("status") in ("error", "unavailable"):
        shot_text = (
            f"screenshot: FAILED ({_one_line(shot.get('error') or shot['status'], 200)})"
        )
    else:
        shot_text = f"screenshot: {shot.get('status') or 'missing'}"
    summary = (
        f"- {time.strftime('%Y-%m-%d %H:%M')} `{record.get('route', '')}` "
        f"@({click.get('x')},{click.get('y')}) "
        f"target: {_one_line(record.get('target'), 120)!r} "
        f"note: {_one_line(record.get('note'))} "
        f"[{shot_text}]\n"
    )
    structured = json.dumps(record, ensure_ascii=False, indent=2)
    indented = "\n".join(f"  {line}" for line in structured.splitlines())
    return f"{summary}  ```json\n{indented}\n  ```\n"


async def handle_markup_note(request: web.Request) -> web.Response:
    try:
        data = await request.json()
    except (json.JSONDecodeError, ValueError):
        return web.json_response({"ok": False, "error": "invalid JSON"}, status=400)
    if not isinstance(data, dict):
        return web.json_response({"ok": False, "error": "expected a JSON object"}, status=400)
    record = build_record(data, request.headers)
    NOTES.parent.mkdir(parents=True, exist_ok=True)
    with NOTES.open("a", encoding="utf-8") as f:
        f.write(format_record(record))
    return web.json_response(
        {
            "ok": True,
            "screenshotStatus": record["screenshot"].get("status"),
            "screenshotPath": record["screenshot"].get("path"),
            "screenshotError": record["screenshot"].get("error"),
        }
    )


async def handle_health(request: web.Request) -> web.Response:
    return web.json_response({"status": "ok"})


def register_markup_routes(app: web.Application) -> None:
    app.router.add_post("/api/markup-note", handle_markup_note)
    app.router.add_get("/api/health", handle_health)
