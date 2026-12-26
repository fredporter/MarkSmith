"""Device schedule text blocks, chip library, and the read-only fleet projection."""
from __future__ import annotations

from aiohttp import web


async def handle_schedule_block(request: web.Request) -> web.Response:
    """GET or PUT /api/host/schedule-block — this device's uCode schedule."""
    from app.services.execution_authority import active_identity
    from app.services.schedule_block import device_id, load_schedule, save_schedule

    identity = active_identity()
    if not identity.get("authenticated", True):
        return web.json_response({"error": "Authenticate a local profile to edit the schedule"}, status=403)

    if request.method == "GET":
        compiled = load_schedule(create=True)
        compiled["host_device"] = device_id()
        return web.json_response(compiled)

    try:
        body = await request.json()
    except Exception:
        return web.json_response({"error": "Invalid JSON body"}, status=400)
    text = str((body or {}).get("source") or "")
    if not text.strip():
        return web.json_response({"error": "source is required"}, status=400)
    compiled = save_schedule(text)
    if not compiled.get("ok"):
        return web.json_response(compiled, status=400)
    from app.services.cronova_schedule import sync_timing_wakeup

    compiled["cronova"] = sync_timing_wakeup()
    return web.json_response(compiled)


async def handle_schedule_compile(request: web.Request) -> web.Response:
    """POST /api/host/schedule-block/compile — validate without saving."""
    from app.services.schedule_block import compile_schedule, device_id

    try:
        body = await request.json()
    except Exception:
        return web.json_response({"error": "Invalid JSON body"}, status=400)
    text = str((body or {}).get("source") or "")
    if not text.strip():
        return web.json_response({"error": "source is required"}, status=400)
    return web.json_response(compile_schedule(text, expect_device=device_id()))


async def handle_chips(request: web.Request) -> web.Response:
    """GET /api/host/chips — snack and script chips."""
    from app.services.chip_library import list_chips

    chips = list_chips()
    return web.json_response({"chips": chips, "count": len(chips)})


async def handle_chip_run(request: web.Request) -> web.Response:
    """POST /api/host/chips/{chip_id}/run — run one snack or script chip once."""
    from app.services.chip_library import run_chip
    from app.services.execution_authority import active_identity

    identity = active_identity()
    if not identity.get("authenticated", True):
        return web.json_response({"error": "Authenticate a local profile to run a chip"}, status=403)
    chip_id = request.match_info.get("chip_id", "")
    try:
        body = await request.json() if request.body_exists else {}
    except Exception:
        return web.json_response({"error": "Invalid JSON body"}, status=400)
    if not isinstance(body, dict):
        body = {}
    result = await run_chip(chip_id, body)
    status = 200 if result.get("success") else 400
    return web.json_response(result, status=status)


async def handle_system_schedule(request: web.Request) -> web.Response:
    """GET /api/system/schedule — this host's Cronova-facing schedule summary."""
    from app.services.schedule_block import schedule_summary

    return web.json_response(schedule_summary())


def register_schedule_block_routes(app: web.Application) -> None:
    app.router.add_get("/api/host/schedule-block", handle_schedule_block)
    app.router.add_put("/api/host/schedule-block", handle_schedule_block)
    app.router.add_post("/api/host/schedule-block/compile", handle_schedule_compile)
    app.router.add_get("/api/host/chips", handle_chips)
    app.router.add_post("/api/host/chips/{chip_id}/run", handle_chip_run)
    app.router.add_get("/api/system/schedule", handle_system_schedule)
