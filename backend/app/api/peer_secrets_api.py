"""Peer secret fetch API: ciphertext-only serve + local fetch triggers.

POST /api/peer-secrets/serve            peer -> ciphertext (HMAC/Bearer)
POST /api/peer-secrets/fetch            fetch one namespace from a peer
POST /api/peer-secrets/fetch-provider-keys
GET  /api/peer-secrets/status           presence/allowlist/audit metadata

Serve is the only route a peer calls; it returns age ciphertext for
allowlisted namespaces only and fails closed without the shared
bridge token. Fetch routes are local Setup actions (same trust as
the other in-page actions): values land in this device's SnackMachine
store and are never returned.
"""
from __future__ import annotations

import asyncio

from aiohttp import web

from app.services import peer_secrets


async def handle_peer_serve(request: web.Request) -> web.Response:
    try:
        body = await request.json()
    except Exception:
        return web.json_response({"ok": False, "error": "Invalid JSON body"},
                                 status=400)
    namespace = str(body.get("namespace", ""))
    recipient = str(body.get("recipient", ""))
    requester = str(body.get("requester")
                    or request.headers.get("X-Peer-Device", ""))
    status, payload = await asyncio.to_thread(
        peer_secrets.serve, namespace, recipient,
        dict(request.headers), requester)
    return web.json_response(payload, status=status)


async def handle_peer_fetch(request: web.Request) -> web.Response:
    try:
        body = await request.json()
    except Exception:
        body = {}
    namespace = str(body.get("namespace", ""))
    try:
        result = await asyncio.to_thread(
            peer_secrets.fetch, namespace,
            force=bool(body.get("force")))
    except ValueError as exc:
        return web.json_response({"ok": False, "error": str(exc)}, status=400)
    except Exception as exc:
        return web.json_response({"ok": False, "error": str(exc)}, status=502)
    return web.json_response(result)


async def handle_peer_fetch_provider_keys(
        request: web.Request) -> web.Response:
    try:
        body = await request.json()
    except Exception:
        body = {}
    result = await asyncio.to_thread(
        peer_secrets.fetch_provider_keys, force=bool(body.get("force")))
    return web.json_response(result)


async def handle_peer_status(_request: web.Request) -> web.Response:
    return web.json_response(await asyncio.to_thread(peer_secrets.status))


def register_peer_secrets_routes(app: web.Application) -> None:
    app.router.add_post("/api/peer-secrets/serve", handle_peer_serve)
    app.router.add_post("/api/peer-secrets/fetch", handle_peer_fetch)
    app.router.add_post("/api/peer-secrets/fetch-provider-keys",
                        handle_peer_fetch_provider_keys)
    app.router.add_get("/api/peer-secrets/status", handle_peer_status)
