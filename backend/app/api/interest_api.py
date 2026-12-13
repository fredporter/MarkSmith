"""Interest Digest API — opt-in personal interest preferences (K01/C13).

GET  /api/profile/interests            — load validated prefs + live plan
PUT  /api/profile/interests            — validate + persist prefs
POST /api/profile/interests/pause      — {"paused": true|false} (pause all)
POST /api/profile/interests/run        — plan + enqueue bounded ResearchQueue jobs
GET  /api/binder/{binder_id}/interests — same prefs projected for one Binder

Profile gate is the shared connections ``profile()`` helper (signed-in
profile, local Origin on writes) — no new identity path. The run route
re-plans server-side from stored prefs, refuses paused/disabled/empty,
checks the optional Binder exists server-side, and enqueues through
ResearchQueue (K02 intake owns dedupe/citations/layers).

CP3 cadence: HTTP runs and the maintenance tick share ``run_digest_for_owner``
with the same server-side guards. The tick (``run_due_interest_digests``)
enumerates profiles from the identity file and runs only profiles whose
``digest_due`` predicate holds (enabled, not paused, rolling daily/weekly
period elapsed since ``last_run_at``; manual never runs unattended). A run
is still bounded by the stored budgets — the time budget is enforced as
an enqueue-loop deadline (CP2), network/storage are planner estimates
(CP1). No crawling: enqueue only, into ResearchQueue.
"""
from __future__ import annotations

import logging
import time

from aiohttp import web

from app.api.connections_api import profile
from app.services import interest_profile

log = logging.getLogger("ucore.interest_api")

def register(app: web.Application) -> None:
    app.router.add_get("/api/profile/interests", handle_get)
    app.router.add_put("/api/profile/interests", handle_put)
    app.router.add_post("/api/profile/interests/pause", handle_pause)
    app.router.add_post("/api/profile/interests/run", handle_run)
    app.router.add_get("/api/binder/{binder_id}/interests", handle_binder_interests)

def _owner(request) -> str:
    return profile(request)

def _monotonic() -> float:
    # Module-level so tests can drive the CP2 deadline deterministically
    # without sleeping; production reads the real monotonic clock.
    return time.monotonic()

def _plan(prefs: dict) -> dict:
    return interest_profile.plan_digest(prefs)

async def handle_get(request: web.Request) -> web.Response:
    prefs = interest_profile.load_preferences(_owner(request))
    return web.json_response({"preferences": prefs, "plan": _plan(prefs), "limits": _limits()})

def _limits() -> dict:
    return {
        "cadences": list(interest_profile.CADENCES),
        "max_sources": interest_profile.MAX_SOURCES,
        "max_keywords": interest_profile.MAX_KEYWORDS,
        "budgets": {
            "max_items_per_run": interest_profile.MAX_ITEMS_PER_RUN,
            "max_time_seconds_per_run": interest_profile.MAX_TIME_SECONDS_PER_RUN,
            "max_storage_bytes": interest_profile.MAX_STORAGE_BYTES,
            "max_network_bytes_per_run": interest_profile.MAX_NETWORK_BYTES_PER_RUN,
        },
        # Network/storage budgets are planner ESTIMATES at this many bytes
        # per item; ResearchQueue fetches up to research_fetch_cap_bytes
        # per job, so actuals can exceed the estimates (K02-owned cap).
        "estimated_bytes_per_item": interest_profile.ESTIMATED_BYTES_PER_ITEM,
        "research_fetch_cap_bytes": interest_profile.RESEARCH_FETCH_CAP_BYTES,
    }

async def _read_prefs_body(request: web.Request) -> dict:
    try:
        body = await request.json()
    except Exception:
        raise web.HTTPBadRequest(text="Expected JSON") from None
    if not isinstance(body, dict):
        raise web.HTTPBadRequest(text="Expected an object")
    return body.get("preferences", body) if isinstance(body.get("preferences", body), dict) else body

async def handle_put(request: web.Request) -> web.Response:
    owner = _owner(request)
    body = await _read_prefs_body(request)
    try:
        saved = interest_profile.save_preferences(owner, body)
    except interest_profile.PreferenceError as exc:
        raise web.HTTPBadRequest(text=str(exc)) from None
    return web.json_response({"preferences": saved, "plan": _plan(saved)})

async def handle_pause(request: web.Request) -> web.Response:
    owner = _owner(request)
    try:
        body = await request.json()
    except Exception:
        raise web.HTTPBadRequest(text="Expected JSON") from None
    if not isinstance(body, dict) or not isinstance(body.get("paused"), bool):
        raise web.HTTPBadRequest(text="Expected {\"paused\": true|false}")
    saved = interest_profile.set_paused(owner, body["paused"])
    return web.json_response({"preferences": saved, "plan": _plan(saved)})

def _binder_exists(binder_id: str) -> bool:
    try:
        from app.flow import binder_engine
        binder_engine._existing_binder_dir(binder_id)
        return True
    except Exception:
        return False

class DigestRunRefused(Exception):
    """Server-side guard refusal for a digest run; HTTP maps it to a status."""

    def __init__(self, status: int, text: str) -> None:
        super().__init__(text)
        self.status = status
        self.text = text


async def run_digest_for_owner(owner: str, queue, *, store_factory=None, now=None) -> dict:
    """Plan + enqueue one owner's digest. Shared by HTTP and the tick.

    Re-plans server-side from stored prefs; paused/disabled/empty and a
    missing result Binder refuse BEFORE any enqueue (``DigestRunRefused``).
    The enqueue loop enforces ``max_time_seconds_per_run`` as a deadline
    (CP2): items still pending at the deadline join ``plan["skipped"]``
    with a named reason. On success records the watermark (``now`` when
    given) and returns ``{"enqueued", "plan", "preferences"}``.
    """
    from datetime import UTC, datetime

    prefs = interest_profile.load_preferences(owner, store_factory=store_factory)
    plan = _plan(prefs)
    if plan["state"] == "paused":
        raise DigestRunRefused(409, "Interest digest is paused. Resume it before running.")
    if plan["state"] == "disabled":
        raise DigestRunRefused(409, "Interest digest is off. Turn it on in Settings first.")
    if plan["state"] == "empty":
        raise DigestRunRefused(409, "Nothing to fetch: no enabled sources meet the relevance threshold within the budgets.")
    binder = (prefs.get("binder") or "").strip() or None
    from app.core.canon_guard import CanonWriteDenied
    if binder and not _binder_exists(binder):
        raise DigestRunRefused(400, f"Binder '{binder}' was not found. Choose an existing Binder or clear the field.")
    job_ids: list[str] = []
    # CP2: enforce max_time_seconds_per_run as an enqueue-loop deadline.
    # The budget bounds the queueing phase only; items still pending when
    # the deadline passes are recorded in the returned plan's skipped[]
    # with a named reason instead of being enqueued past the budget.
    deadline = _monotonic() + float(prefs.get("budgets", {}).get("max_time_seconds_per_run", interest_profile.MAX_TIME_SECONDS_PER_RUN))
    try:
        for item in plan["items"]:
            if job_ids and _monotonic() >= deadline:
                plan["skipped"] = list(plan.get("skipped") or []) + [
                    {"url": pending["url"], "reason": "per-run time budget reached while queueing"}
                    for pending in plan["items"][len(job_ids):]
                ]
                break
            job_id = await queue.enqueue(url=item["url"], binder=binder, tags=item.get("tags") or [], mode="summarise", vault_layer=prefs.get("vault_layer", "user"))
            job_ids.append(job_id)
    except CanonWriteDenied as exc:
        raise DigestRunRefused(403, str(exc)) from None
    except ValueError as exc:
        raise DigestRunRefused(400, str(exc)) from None
    if not job_ids:
        raise DigestRunRefused(409, "Nothing was enqueued.")
    saved = interest_profile.record_run(owner, job_ids, store_factory=store_factory, now=now or datetime.now(UTC))
    return {"enqueued": job_ids, "plan": plan, "preferences": saved}


async def run_due_interest_digests(*, queue=None, store_factory=None, now=None, profile_ids=None) -> list[dict]:
    """Maintenance-tick leg (CP3): run every due profile digest once.

    Enumerates profiles via ``load_identity().profiles`` (overridable in
    tests through ``profile_ids``), applies the pure ``digest_due``
    predicate, and runs each due profile through the same guarded
    routine as HTTP. One profile's failure never blocks the others —
    refusals and errors are recorded in the returned list, like the
    ``sync_due_connections`` guard in the tick. Missed runs catch up
    once on wake because only the elapsed period matters.
    """
    from datetime import UTC, datetime

    moment = now or datetime.now(UTC)
    if queue is None:
        from app.api.research_api import get_queue

        queue = get_queue()
    if profile_ids is None:
        from app.services.identity import load_identity

        profile_ids = [p.id for p in load_identity().profiles]
    results: list[dict] = []
    for owner in profile_ids:
        try:
            prefs = interest_profile.load_preferences(owner, store_factory=store_factory)
            if not interest_profile.digest_due(prefs, moment):
                continue
            outcome = await run_digest_for_owner(owner, queue, store_factory=store_factory, now=moment)
            results.append({"owner": owner, "state": "ran", "enqueued": outcome["enqueued"]})
        except DigestRunRefused as exc:
            results.append({"owner": owner, "state": "refused", "reason": exc.text})
        except Exception as exc:  # one profile must not block the tick for others
            log.warning("Interest cadence run failed for profile %s: %s", owner, exc)
            results.append({"owner": owner, "state": "failed", "reason": str(exc)})
    return results


async def handle_run(request: web.Request) -> web.Response:
    owner = _owner(request)
    try:
        body = await request.json() if request.body_exists else {}
    except Exception:
        raise web.HTTPBadRequest(text="Expected JSON") from None
    if body is None:
        body = {}
    if not isinstance(body, dict):
        raise web.HTTPBadRequest(text="Expected an object")
    from app.api.research_api import get_queue

    try:
        outcome = await run_digest_for_owner(owner, get_queue())
    except DigestRunRefused as exc:
        raise {400: web.HTTPBadRequest, 403: web.HTTPForbidden, 409: web.HTTPConflict}[exc.status](text=exc.text) from None
    return web.json_response(outcome, status=202)

async def handle_binder_interests(request: web.Request) -> web.Response:
    owner = _owner(request)
    binder_id = request.match_info["binder_id"]
    prefs = interest_profile.load_preferences(owner)
    projection = {
        "binder": binder_id,
        "is_digest_binder": (prefs.get("binder") or "") == binder_id,
        "enabled": prefs["enabled"],
        "paused": prefs["paused"],
        "cadence": prefs["cadence"],
        "keywords": prefs["keywords"],
        "vault_layer": prefs["vault_layer"],
        "source_count": len(prefs["sources"]),
        "last_run_at": prefs["last_run_at"],
    }
    return web.json_response({"interests": projection, "plan": _plan(prefs)})
