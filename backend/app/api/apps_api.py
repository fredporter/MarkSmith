"""SnackMachine-owned local exchange endpoints (/api/apps lives in catalogue)."""

import asyncio

from aiohttp import web

try:
    from snackbar.connections.store import CollectionStore
except ImportError:
    CollectionStore = None


def _collection_store():
    if CollectionStore is None:
        raise web.HTTPServiceUnavailable(text="SnackMachine is not installed")
    return CollectionStore


def owner(request):
    from app.api.connections_api import profile

    return profile(request)


def _sync_status_payload(profile):
    """SnackMachine status with the same plan/capability view Connections already has.

    Additive over the previous payload: plans come from ``sync_plan`` (local state
    only, no adapter constructed), capabilities from the declared contract, and
    counts/conflicts/pending mirror ``connections_api.state``.
    """
    import platform

    from snackbar.connections.capabilities import provider_capabilities
    from snackbar.connections.engine import sync_plan

    store = _collection_store()()
    connections = store.connections(profile)
    host = platform.system()
    # One capability summary per provider present, computed once per request.
    capabilities = {
        provider: provider_capabilities(provider, host_platform=host)
        for provider in sorted({c["provider"] for c in connections})
    }
    conf = [c for c in store.conflicts(profile)]
    pending = [
        p for p in store.pending_exports(profile)
        if any(c["id"] == p["connection"] for c in connections)
    ]
    return {
        "coordinator": "snackbar",
        "connections": connections,
        "browser_mode": "manual-file-exchange",
        "plans": {c["id"]: sync_plan(store, c) for c in connections},
        "capabilities": capabilities,
        "counts": {
            kind: sum(1 for r in store.records(profile, kind) if not r["data"].get("merged_into"))
            for kind in ("tasks", "contacts", "notes", "calendar", "mail", "messages")
        },
        "conflicts": len(conf),
        "pending_exports": len(pending),
    }


async def sync_status(request):
    profile = owner(request)
    return web.json_response(_sync_status_payload(profile))


async def sync_run(request):
    profile = owner(request)
    body = await request.json()
    if not isinstance(body, dict):
        raise web.HTTPBadRequest(text="Expected an object")
    from snackbar.snackbar_sync import sync_connection

    # F10/A07: an explicit Mission may tag *this run only*; omitted means
    # mission-free. The engine UUID-validates and raises ValueError.
    try:
        return web.json_response(
            await sync_connection(
                profile, body.get("connection", ""), manual=True,
                mission_id=body.get("mission_id"),
            )
        )
    except ValueError as exc:
        raise web.HTTPBadRequest(text=str(exc)) from None


async def browser_import(request):
    profile = owner(request)
    body = await request.json()
    if not isinstance(body, dict):
        raise web.HTTPBadRequest(text="Expected an object")
    import asyncio

    from app.services.browser_library import import_html

    try:
        result = await asyncio.to_thread(
            import_html,
            _collection_store()(),
            profile,
            body.get("html"),
            body.get("source", "browser"),
            body.get("selection", "all"),
        )
        from snackbar.connections.engine import SyncEngine

        await asyncio.to_thread(SyncEngine().project_feed, profile)
        return web.json_response(result)
    except (ValueError, TypeError) as exc:
        raise web.HTTPBadRequest(text=str(exc)) from None


async def thunderbird_import(request):
    profile_id = owner(request)
    import asyncio
    import platform

    from app.services.local_mail_intake import import_eml

    if platform.system() != "Linux":
        return web.json_response({"error": "Betterbird intake is available on Linux"}, status=404)
    if request.content_type != "message/rfc822":
        return web.json_response({"error": "Choose a saved Betterbird .eml message"}, status=415)
    content = bytearray()
    async for chunk in request.content.iter_chunked(128 * 1024):
        content.extend(chunk)
        if len(content) > 5_000_000:
            return web.json_response({"error": "Choose an .eml message under 5 MB"}, status=413)
    try:
        return web.json_response(await asyncio.to_thread(import_eml, profile_id, bytes(content)))
    except (OSError, ValueError) as exc:
        return web.json_response({"error": str(exc)}, status=400)


async def standard_import(request):
    """Import a .vcf/.ics file exported by a stable local app (Linux handoff).

    Bounded raw body like the Thunderbird intake; import-only — no export, no
    writeback, no live adapter. Host-agnostic (a file import, not app access),
    so unlike Thunderbird intake this is not Linux-gated.
    """
    profile_id = owner(request)
    import asyncio

    from app.services.standard_handoff import MAX_BYTES, import_standard

    content_length = request.content_length
    if content_length is not None and content_length > MAX_BYTES:
        return web.json_response({"error": "Choose a standards export under 2 MB"}, status=413)
    content = bytearray()
    async for chunk in request.content.iter_chunked(128 * 1024):
        content.extend(chunk)
        if len(content) > MAX_BYTES:
            return web.json_response({"error": "Choose a standards export under 2 MB"}, status=413)
    if not content:
        return web.json_response({"error": "Choose a .vcf or .ics file"}, status=400)
    source = (request.query.get("source") or "auto").lower()
    filename = request.query.get("filename", "")
    try:
        result = await asyncio.to_thread(
            import_standard,
            _collection_store()(),
            profile_id,
            bytes(content),
            source=source,
            filename=filename,
        )
    except ValueError as exc:
        return web.json_response({"error": str(exc)}, status=400)
    from snackbar.connections.engine import SyncEngine

    await asyncio.to_thread(SyncEngine().project_feed, profile_id)
    return web.json_response(result)


async def browser_export(request):
    profile = owner(request)
    from app.services.browser_library import export_html

    return web.Response(
        text=export_html(_collection_store()().records(profile)),
        content_type="text/html",
        headers={
            "Content-Disposition": 'attachment; filename="udos-bookmarks.html"',
            "Content-Security-Policy": "default-src 'none'",
        },
    )


async def device_sync_points(request):
    from app.services.device_sync_points import sync_points
    return web.json_response(sync_points(owner(request)))


async def device_records(request):
    from app.services.device_sync_points import records_page
    try:
        limit = min(max(int(request.query.get("limit", "60")), 1), 200)
        return web.json_response(records_page(
            owner(request), request.query.get("kind", "tasks"),
            request.query.get("binder", ""), limit))
    except ValueError as exc:
        raise web.HTTPBadRequest(text=str(exc)) from None


async def collections_update(request):
    from app.services.device_sync_points import update_collection
    body = await request.json()
    if not isinstance(body, dict):
        raise web.HTTPBadRequest(text="Expected an object")
    try:
        row = update_collection(str(body.get("slug", "")), body)
        wired = None
        if row["enabled"]:
            from app.services.device_sync_points import ensure_apple_scopes
            wired = await asyncio.to_thread(ensure_apple_scopes, owner(request), row["slug"])
    except ValueError as exc:
        raise web.HTTPBadRequest(text=str(exc)) from None
    return web.json_response({"collection": row, "apple_scopes": wired})


async def messages_import(request):
    """Normalised WhatsApp/Messenger/Instagram import (Muse connectors/export).

    Allowlist-filtered per binder, read-only records, replies stay drafts:
    this endpoint cannot send anything anywhere.
    """
    body = await request.json()
    if not isinstance(body, dict):
        raise web.HTTPBadRequest(text="Expected an object")
    from snackbar.connections.messages import is_allowlisted, normalise, record_key

    from app.services.device_sync_points import MESSAGE_FIELDS, read_collections
    source, binder = str(body.get("source", "")), str(body.get("binder", ""))
    if source not in MESSAGE_FIELDS or source == "imessage":
        raise web.HTTPBadRequest(text="Source must be whatsapp, messenger or instagram")
    row = next((r for r in read_collections() if r["slug"] == binder), None)
    if not row or not row["enabled"]:
        raise web.HTTPBadRequest(text="Binder collection is not enabled")
    store, imported, skipped = _collection_store()(), 0, 0
    for raw in (body.get("records") or [])[:200]:
        if not isinstance(raw, dict):
            skipped += 1
            continue
        data = normalise(source, raw, binder)
        if not is_allowlisted(source, data["chat_id"], data["chat_name"],
                              row[MESSAGE_FIELDS[source]]):
            skipped += 1
            continue
        store.save(owner(request), "messages", data,
                   record_key(source, data["chat_id"], data["chat_name"]))
        imported += 1
    return web.json_response({"imported": imported, "skipped": skipped,
                              "read_only": True, "sent": False})


async def secret_store_metadata(request):
    from app.services.secret_store_metadata import metadata
    try:
        limit = min(max(int(request.query.get("limit", "20")), 1), 100)
    except ValueError:
        limit = 20
    return web.json_response(await asyncio.to_thread(metadata, limit=limit))


def register(app):
    app.router.add_get("/api/snackbar/device-sync-points", device_sync_points)
    app.router.add_get("/api/snackbar/device-records", device_records)
    app.router.add_post("/api/snackbar/collections", collections_update)
    app.router.add_post("/api/snackbar/messages/import", messages_import)
    app.router.add_get("/api/snackbar/secret-store", secret_store_metadata)
    app.router.add_post("/api/snackbar/sync/betterbird/import", thunderbird_import)
    app.router.add_post("/api/snackbar/sync/thunderbird/import", thunderbird_import)
    app.router.add_post("/api/snackbar/sync/standard/import", standard_import)
    app.router.add_get("/api/snackbar/sync", sync_status)
    app.router.add_post("/api/snackbar/sync", sync_run)
    app.router.add_post("/api/snackbar/sync/browser/import", browser_import)
    app.router.add_get("/api/snackbar/sync/browser/export", browser_export)
