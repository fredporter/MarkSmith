#!/usr/bin/env python3
"""Production frontend server: static dist/ + /api proxy. No Node at runtime.

Fred approved 2026-12-28 (ecosystem audit item 5): Vite is a build-time
tool only. `pnpm build` produces frontend-vue/dist/ once; this lean aiohttp
server (canonical backend venv) serves it on the long-standing 5175
contract — Tailscale Serve :8443, the Chrome --app webapp, health probes
and peer setup-marker sync all keep their URLs — and proxies /api and
/snackmachine to the backend, WebSockets included, exactly as the Vite
dev proxy did. `pnpm dev` remains the developer loop (HMR); it is no
longer the production service.

Env: FRONTEND_HOST (127.0.0.1), FRONTEND_PORT/VITE_PORT (5175),
MARKSMITH_API_ORIGIN/VITE_API_ORIGIN (http://127.0.0.1:8484),
MARKSMITH_FRONTEND_DIST (<repo>/frontend-vue/dist).
"""
from __future__ import annotations

import asyncio
import os
from pathlib import Path

from aiohttp import ClientSession, WSMsgType, web

SESSION_KEY = web.AppKey("session", ClientSession)

REPO = Path(__file__).resolve().parent.parent
DIST = Path(os.environ.get("MARKSMITH_FRONTEND_DIST", REPO / "frontend-vue" / "dist"))
API_ORIGIN = (
    os.environ.get("MARKSMITH_API_ORIGIN")
    or os.environ.get("VITE_API_ORIGIN")
    or "http://127.0.0.1:8484"
).rstrip("/")

HOP_HEADERS = {
    "connection", "keep-alive", "proxy-authenticate", "proxy-authorization",
    "te", "trailer", "transfer-encoding", "upgrade", "host", "content-length",
}
NO_CACHE = {"index.html", "sw.js", "manifest.webmanifest"}


def _clean(headers) -> dict:
    return {k: v for k, v in headers.items() if k.lower() not in HOP_HEADERS}


async def _proxy_ws(request: web.Request, upstream_url: str) -> web.WebSocketResponse:
    client_ws = web.WebSocketResponse()
    await client_ws.prepare(request)
    session: ClientSession = request.app[SESSION_KEY]
    async with session.ws_connect(upstream_url, headers=_clean(request.headers)) as upstream:

        async def pump(src, dst):
            async for msg in src:
                if msg.type == WSMsgType.TEXT:
                    await dst.send_str(msg.data)
                elif msg.type == WSMsgType.BINARY:
                    await dst.send_bytes(msg.data)
                elif msg.type in (WSMsgType.CLOSE, WSMsgType.ERROR):
                    break

        tasks = [asyncio.create_task(pump(client_ws, upstream)),
                 asyncio.create_task(pump(upstream, client_ws))]
        _done, pending = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
        for task in pending:
            task.cancel()
    return client_ws


async def proxy(request: web.Request) -> web.StreamResponse:
    upstream_url = API_ORIGIN + request.path_qs
    if request.headers.get("Upgrade", "").lower() == "websocket":
        return await _proxy_ws(request, upstream_url)
    session: ClientSession = request.app[SESSION_KEY]
    body = await request.read()
    try:
        async with session.request(
            request.method, upstream_url, headers=_clean(request.headers),
            data=body or None, allow_redirects=False,
        ) as upstream:
            payload = await upstream.read()
            return web.Response(status=upstream.status, body=payload,
                                headers=_clean(upstream.headers))
    except Exception as exc:  # noqa: BLE001 - proxy must answer 502, never crash static  # backend down: honest 502, static still serves
        return web.Response(status=502, text=f"backend unreachable: {exc}\n")


async def snackmachine(request: web.Request) -> web.StreamResponse:
    # Browser navigation to /snackmachine is the SPA route, not the backend
    # JSON endpoint of the same name (same bypass the Vite proxy carried).
    if "text/html" in request.headers.get("Accept", ""):
        return await static(request)
    return await proxy(request)


async def static(request: web.Request) -> web.StreamResponse:
    index = DIST / "index.html"
    if not index.is_file():
        return web.Response(
            status=503,
            text="MarkSmith frontend dist/ not built. Build once (Node is "
                 "build-time only):  pnpm build\nThen restart marksmith-frontend.\n")
    rel = request.path.lstrip("/") or "index.html"
    target = (DIST / rel).resolve()
    if DIST.resolve() not in target.parents and target != DIST.resolve():
        return web.Response(status=404, text="not found\n")
    if not target.is_file():
        # SPA fallback for navigations; real asset misses stay 404.
        if "text/html" in request.headers.get("Accept", "") or "." not in Path(rel).name:
            target = index
        else:
            return web.Response(status=404, text="not found\n")
    response = web.FileResponse(target)
    if target.name in NO_CACHE:
        response.headers["Cache-Control"] = "no-cache"
    elif "/assets/" in request.path:
        response.headers["Cache-Control"] = "public, max-age=31536000, immutable"
    else:
        response.headers["Cache-Control"] = "public, max-age=3600"
    return response


async def _session_ctx(app: web.Application):
    app[SESSION_KEY] = ClientSession()
    yield
    await app[SESSION_KEY].close()


def create_app() -> web.Application:
    app = web.Application()
    app.cleanup_ctx.append(_session_ctx)
    app.router.add_route("*", "/api/{tail:.*}", proxy)
    app.router.add_route("*", "/snackmachine", snackmachine)
    app.router.add_route("*", "/snackmachine/{tail:.*}", snackmachine)
    app.router.add_get("/{tail:.*}", static)
    return app


def main() -> None:
    host = os.environ.get("FRONTEND_HOST", "127.0.0.1")
    port = int(os.environ.get("FRONTEND_PORT") or os.environ.get("VITE_PORT") or "5175")
    print(f"MarkSmith frontend (static dist) http://{host}:{port} -> api {API_ORIGIN}", flush=True)
    web.run_app(create_app(), host=host, port=port, print=None)


if __name__ == "__main__":
    main()
