"""Home-network SSH identity, authorize, and Linux reconcile."""
from __future__ import annotations

from aiohttp import web

from app.services import home_ssh


async def handle_identity(_request):
    return web.json_response(home_ssh.identity())


async def handle_status(_request):
    import asyncio
    return web.json_response(await asyncio.to_thread(home_ssh.status))


async def handle_reconcile(_request):
    if home_ssh.live_device() != "everland":
        return web.json_response(
            {"ok": False, "error": "Home SSH reconcile runs on everland."},
            status=409)
    import asyncio
    try:
        result = await asyncio.to_thread(home_ssh.reconcile)
    except Exception as exc:
        return web.json_response({"ok": False, "error": str(exc)}, status=409)
    return web.json_response(result, status=200 if result.get("ok") else 409)


def register_home_ssh_routes(app):
    app.router.add_get("/api/home-ssh/identity", handle_identity)
    app.router.add_get("/api/home-ssh/status", handle_status)
    app.router.add_post("/api/home-ssh/reconcile", handle_reconcile)
