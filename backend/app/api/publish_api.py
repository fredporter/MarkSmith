"""Publish API — Local First Library Delivery REST Endpoints.

Provides:
- POST /api/publish/binder — compiles fixture binder into offline Tomb bundle.
"""

from __future__ import annotations

import asyncio
import logging

from aiohttp import web

from app.api.connections_api import profile
from app.services import publish_service
from app.services.identity import get_full_identity

log = logging.getLogger("ucore.publish_api")


async def handle_publish_binder(request: web.Request) -> web.Response:
    """POST /api/publish/binder — compile the shared-vault fixture binder to a Tomb bundle."""
    identity = get_full_identity()
    profile(request, identity=identity)
    role = (identity.get("active_profile") or {}).get("role", "")
    if role not in {"wizard", "owner"}:
        return web.json_response({"error": "The shared publishing fixture requires a Wizard profile."}, status=403)

    try:
        result = await asyncio.to_thread(publish_service.compile_binder_to_tomb)
        return web.json_response(result)
    except FileNotFoundError as fnf:
        log.error("Fixture or file not found: %s", fnf)
        return web.json_response({"error": "Publishing fixture not found."}, status=404)
    except ValueError as ve:
        log.error("Validation error during binder publishing: %s", ve)
        return web.json_response({"error": "Publishing fixture is invalid."}, status=422)
    except Exception as e:
        log.exception("Unexpected error compiling binder to tomb: %s", e)
        return web.json_response({"error": "Could not compile the publishing fixture."}, status=500)


async def handle_publish_pages(request: web.Request) -> web.Response:
    """POST /api/publish/pages — compile a reviewable GitHub Pages tree.

    Fail-closed on local-only or missing tier. Writes a receipt with
    hashes. Does not git-push, schedule, or auto-publish.
    """
    from pathlib import Path
    import tempfile

    from app.services.pages_edition import PagesEditionError, compile_pages_edition

    try:
        body = await request.json() if request.body_exists else {}
    except Exception:
        return web.json_response({"error": "Invalid JSON payload"}, status=400)
    if not isinstance(body, dict):
        return web.json_response({"error": "Expected an object"}, status=400)
    markdown = str(body.get("markdown") or body.get("content") or "")
    title = str(body.get("title") or "").strip() or None
    raw_dest = str(body.get("destination") or "").strip()
    destination = Path(raw_dest) if raw_dest else Path(tempfile.mkdtemp(prefix="marksmith-pages-"))
    try:
        receipt = await asyncio.to_thread(
            compile_pages_edition, markdown, destination, title=title
        )
        return web.json_response(receipt)
    except PagesEditionError as exc:
        return web.json_response({"error": str(exc)}, status=422)


def register_publish_routes(app: web.Application) -> None:
    """Register publishing API routes."""
    app.router.add_post("/api/publish/binder", handle_publish_binder)
    app.router.add_post("/api/publish/media", handle_studio_search)
    app.router.add_post("/api/publish/pages", handle_publish_pages)
    log.debug("Publishing API routes registered")


async def studio_request(request, **params):
    identity = get_full_identity()
    profile(request, identity=identity)
    if (identity.get("active_profile") or {}).get("role") not in {"owner", "wizard"}:
        raise web.HTTPForbidden(text="Owner or Wizard profile required")
    try:
        return await asyncio.to_thread(publish_service.studio_media, **params)
    except (RuntimeError, ImportError):
        raise web.HTTPServiceUnavailable(text="Media Studio connection unavailable") from None
    except (ValueError, TypeError, KeyError, AttributeError):
        raise web.HTTPUnprocessableEntity(text="Unable to verify approved media") from None


async def handle_studio_search(request):
    try:
        body = await request.json()
    except ValueError:
        raise web.HTTPBadRequest() from None
    if not isinstance(body, dict):
        raise web.HTTPBadRequest()
    results = await studio_request(request, term=body.get("term",""), page=body.get("page",1))
    return web.json_response(results, headers={"Cache-Control":"no-store"})
