"""Markup notes: Fred right-clicks a view, note lands for Muse."""
from __future__ import annotations
import json, time
from pathlib import Path
from aiohttp import web

NOTES = Path.home() / "Documents/Vault/index/markup-notes.md"

async def handle_markup_note(request: web.Request) -> web.Response:
    data = await request.json()
    NOTES.parent.mkdir(parents=True, exist_ok=True)
    line = (f"- {time.strftime('%Y-%m-%d %H:%M')} `{data.get('path','')}` "
            f"@({data.get('x')},{data.get('y')}) target: {str(data.get('target',''))[:120]!r} "
            f"note: {data.get('note','')}\n")
    with NOTES.open("a") as f:
        f.write(line)
    return web.json_response({"ok": True})

async def handle_health(request: web.Request) -> web.Response:
    return web.json_response({"status": "ok"})

def register_markup_routes(app: web.Application) -> None:
    app.router.add_post("/api/markup-note", handle_markup_note)
    app.router.add_get("/api/health", handle_health)
