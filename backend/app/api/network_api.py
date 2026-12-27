"""Server > Network API: home devices, routing health, sync debt.

GET /api/server/network        full report (local + live peer probes)
GET /api/server/network/local  this device only; peers fetch this,
                               so it must never probe onwards.
"""
from __future__ import annotations

import asyncio

from aiohttp import web

from app.services import network_probe


async def handle_network(request: web.Request) -> web.Response:
    fresh = request.query.get("fresh") in ("1", "true")
    report = await asyncio.to_thread(network_probe.network_report, fresh)
    return web.json_response(report, headers={"Cache-Control": "no-store"})


async def handle_network_local(_request: web.Request) -> web.Response:
    report = await asyncio.to_thread(network_probe.local_report)
    return web.json_response(report, headers={"Cache-Control": "no-store"})


def register_network_routes(app) -> None:
    app.router.add_get("/api/server/network", handle_network)
    app.router.add_get("/api/server/network/local", handle_network_local)
