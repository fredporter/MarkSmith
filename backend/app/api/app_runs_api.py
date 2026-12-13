"""App run API — server-owned executor client surface (A02/C05 S4).

``POST /api/catalogue/{id}/runs`` (202) queues a run after fail-closed
preflight; list/get/logs are reads; cancel/retry are the only other writes.
Every mutation requires ``manage_applications`` like the catalogue API.
``mission_id`` is explicit-UUID only, forwarded exactly like install.
"""

from __future__ import annotations

import logging
import uuid
from typing import Any

from aiohttp import web

from app.api.catalogue_api import CAPABILITY, FORBIDDEN, _entry, _has_capability, _unknown
from app.services.app_catalogue.adoption import AdoptionRefused, adopt_run_output
from app.services.app_catalogue.runs import AppRunRefused, get_app_run_queue

log = logging.getLogger("ucore.api.app_runs")


def _queue(request: web.Request) -> Any:
    try:
        queue = request.app.get("app_run_queue")
    except Exception:  # noqa: BLE001 - mocked requests in tests
        queue = None
    return queue or get_app_run_queue()


def _forbidden() -> web.Response:
    return web.json_response({"error": FORBIDDEN}, status=403)


def _validated_mission(body: Any) -> str | None | web.Response:
    if not isinstance(body, dict) or body.get("mission_id") is None:
        return None
    raw = body["mission_id"]
    if not isinstance(raw, str) or not raw.strip():
        return web.json_response({"error": "Invalid mission ID"}, status=400)
    mission_id = raw.strip()
    try:
        uuid.UUID(mission_id)
    except ValueError:
        return web.json_response({"error": "Invalid mission ID"}, status=400)
    return mission_id


def _unknown_run(run_id: str) -> web.Response:
    return web.json_response({"error": f"App run '{run_id}' was not found."}, status=404)


async def _json_body(request: web.Request) -> dict[str, Any]:
    try:
        body = await request.json()
    except Exception:  # noqa: BLE001 - bodyless posts remain valid where allowed
        return {}
    return body if isinstance(body, dict) else {}


async def handle_create_run(request: web.Request) -> web.Response:
    """POST /api/catalogue/{id}/runs — 202 + run, or 409 when not runnable."""
    if not _has_capability():
        return _forbidden()
    app_id = request.match_info.get("id", "").strip()
    body = await _json_body(request)
    mission_id = _validated_mission(body)
    if isinstance(mission_id, web.Response):
        return mission_id
    entry = _entry(app_id)
    if entry is None:
        return _unknown(app_id)
    try:
        job = await _queue(request).enqueue(
            app_id, inputs=body.get("inputs"), mission_id=mission_id
        )
    except AppRunRefused as exc:
        return web.json_response({"error": str(exc)}, status=409)
    except ValueError as exc:
        return web.json_response({"error": str(exc)}, status=409)
    return web.json_response({**job, "run_id": job["id"]}, status=202)


async def handle_list_runs(request: web.Request) -> web.Response:
    """GET /api/catalogue/{id}/runs — runs for one app (newest first)."""
    app_id = request.match_info.get("id", "").strip()
    if _entry(app_id) is None:
        return _unknown(app_id)
    try:
        limit = max(1, min(int(request.query.get("limit", "50")), 500))
    except ValueError:
        return web.json_response({"error": "limit must be an integer"}, status=400)
    jobs = _queue(request).list_jobs(app_id=app_id, limit=limit)
    return web.json_response({"runs": jobs, "jobs": jobs, "count": len(jobs)})


async def handle_get_run(request: web.Request) -> web.Response:
    """GET /api/catalogue/{id}/runs/{run_id} — one run with its receipt."""
    app_id = request.match_info.get("id", "").strip()
    run_id = request.match_info.get("run_id", "").strip()
    if _entry(app_id) is None:
        return _unknown(app_id)
    job = _queue(request).get(run_id)
    if job is None or job.get("app_id") != app_id:
        return _unknown_run(run_id)
    return web.json_response(job)


async def handle_run_logs(request: web.Request) -> web.Response:
    """GET /api/catalogue/{id}/runs/{run_id}/logs?tail=|offset=&wait= — scrubbed logs.

    Plain read: last ``tail`` lines (bounded). Streaming read: ``offset``
    returns every line from that index onward; adding ``wait=<seconds>``
    long-polls until new lines arrive, the run turns terminal, or the wait
    elapses. Responses carry ``total_lines``/``next_offset`` for resume.
    """
    app_id = request.match_info.get("id", "").strip()
    run_id = request.match_info.get("run_id", "").strip()
    if _entry(app_id) is None:
        return _unknown(app_id)
    queue = _queue(request)
    job = queue.get(run_id)
    if job is None or job.get("app_id") != app_id:
        return _unknown_run(run_id)
    try:
        tail = int(request.query.get("tail", "200"))
        offset = int(request.query["offset"]) if "offset" in request.query else None
        wait = float(request.query.get("wait", "0"))
    except ValueError:
        return web.json_response({"error": "tail, offset and wait must be numbers"}, status=400)
    if offset is not None and wait > 0:
        return web.json_response(await queue.follow_logs(run_id, offset=offset, timeout=wait))
    return web.json_response(queue.read_logs(run_id, tail=tail, offset=offset))


async def handle_cancel_run(request: web.Request) -> web.Response:
    """POST /api/catalogue/{id}/runs/{run_id}/cancel — kill TERM then KILL."""
    if not _has_capability():
        return _forbidden()
    app_id = request.match_info.get("id", "").strip()
    run_id = request.match_info.get("run_id", "").strip()
    if _entry(app_id) is None:
        return _unknown(app_id)
    try:
        job = await _queue(request).cancel(run_id)
    except KeyError:
        return _unknown_run(run_id)
    if job.get("app_id") != app_id:
        return _unknown_run(run_id)
    return web.json_response(job)


async def handle_retry_run(request: web.Request) -> web.Response:
    """POST /api/catalogue/{id}/runs/{run_id}/retry — explicit retry only."""
    if not _has_capability():
        return _forbidden()
    app_id = request.match_info.get("id", "").strip()
    run_id = request.match_info.get("run_id", "").strip()
    if _entry(app_id) is None:
        return _unknown(app_id)
    try:
        job = await _queue(request).retry(run_id)
    except KeyError:
        return _unknown_run(run_id)
    except ValueError as exc:
        return web.json_response({"error": str(exc)}, status=409)
    if job.get("app_id") != app_id:
        return _unknown_run(run_id)
    return web.json_response(job)


async def handle_adopt_run(request: web.Request) -> web.Response:
    """POST /api/catalogue/{id}/runs/{run_id}/adopt — link output to a Binder.

    Body: ``{"binder_id": "<id>"}``. Copies the completed run's verified
    outputs into the Binder's documents dir and records provenance; repeating
    the same adoption reports ``already_adopted`` per file instead of
    duplicating bytes.
    """
    if not _has_capability():
        return _forbidden()
    app_id = request.match_info.get("id", "").strip()
    run_id = request.match_info.get("run_id", "").strip()
    if _entry(app_id) is None:
        return _unknown(app_id)
    body = await _json_body(request)
    binder_id = str(body.get("binder_id") or "").strip()
    if not binder_id:
        return web.json_response({"error": "binder_id is required"}, status=400)
    try:
        result = adopt_run_output(
            _queue(request), app_id=app_id, run_id=run_id, binder_id=binder_id
        )
    except AdoptionRefused as exc:
        message = str(exc)
        status = 404 if "was not found" in message else 409
        return web.json_response({"error": message}, status=status)
    except FileNotFoundError as exc:
        return web.json_response({"error": str(exc)}, status=404)
    except ValueError as exc:
        return web.json_response({"error": str(exc)}, status=409)
    return web.json_response(result, status=201)


def register_app_run_routes(app: web.Application) -> None:
    """Register the isolated app executor endpoints (A02/C05)."""
    app.router.add_post("/api/catalogue/{id}/runs", handle_create_run)
    app.router.add_get("/api/catalogue/{id}/runs", handle_list_runs)
    app.router.add_get("/api/catalogue/{id}/runs/{run_id}", handle_get_run)
    app.router.add_get("/api/catalogue/{id}/runs/{run_id}/logs", handle_run_logs)
    app.router.add_post("/api/catalogue/{id}/runs/{run_id}/cancel", handle_cancel_run)
    app.router.add_post("/api/catalogue/{id}/runs/{run_id}/retry", handle_retry_run)
    app.router.add_post("/api/catalogue/{id}/runs/{run_id}/adopt", handle_adopt_run)
    log.info("Registered app run API routes")
