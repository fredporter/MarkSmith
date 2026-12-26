"""Home-network SSH identity, authorize, and Linux reconcile."""
from __future__ import annotations

from aiohttp import web

from app.services import home_ssh


async def handle_identity(_request):
    return web.json_response(home_ssh.identity())


async def handle_status(_request):
    import asyncio
    return web.json_response(await asyncio.to_thread(home_ssh.status))


async def handle_authorize(request):
    try:
        body = await request.json()
    except Exception:
        body = {}
    keys = body.get("keys") or []
    if not isinstance(keys, list) or not keys:
        return web.json_response(
            {"ok": False, "error": "keys must be a non-empty list of public keys"},
            status=400)
    try:
        import asyncio
        result = await asyncio.to_thread(home_ssh.authorize_keys, [str(k) for k in keys])
        return web.json_response(result)
    except ValueError as exc:
        return web.json_response({"ok": False, "error": str(exc)}, status=400)
    except Exception as exc:
        return web.json_response({"ok": False, "error": str(exc)}, status=500)


async def handle_reconcile(_request):
    import asyncio
    result = await asyncio.to_thread(home_ssh.reconcile)
    return web.json_response(result, status=200 if result.get("ok") else 409)


def register_home_ssh_routes(app):
    app.router.add_get("/api/home-ssh/identity", handle_identity)
    app.router.add_get("/api/home-ssh/status", handle_status)
    app.router.add_post("/api/home-ssh/authorize", handle_authorize)
    app.router.add_post("/api/home-ssh/reconcile", handle_reconcile)
