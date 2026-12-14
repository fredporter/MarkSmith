"""AV-04 governed archive-sync API — profile-scoped policies and runs.

Routes (all require a signed-in profile via ``connections_api.profile``):
* GET    /api/archive-sync/policies            list for the active profile
* POST   /api/archive-sync/policies            create a reviewed policy
* POST   /api/archive-sync/policies/{id}/pause | /resume | /revoke
* POST   /api/archive-sync/policies/{id}/run-now | /run-due
* GET    /api/archive-sync/runs/{run_id}       one run receipt
* GET    /api/system/notifications             durable System notifications
* POST   /api/system/notifications/{id}/acknowledge | /resolve

Notifications emitted by runs resolve only on verified recovery (a
succeeded run), never on acknowledge alone.
"""
from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from aiohttp import web

from app.api.connections_api import profile
from app.services.archive_sync import (
    ArchiveSyncEngine,
    ArchiveSyncError,
    ArchiveSyncStore,
    SyncPolicy,
)
from app.services.system_notifications import SystemNotificationStore

log = logging.getLogger("ucore.archive_sync_api")

STORE_KEY = "archive_sync_store"
NOTIFY_KEY = "system_notification_store"
ENGINE_KEY = "archive_sync_engine"


def get_store(request: web.Request) -> ArchiveSyncStore:
    if STORE_KEY not in request.app:
        request.app[STORE_KEY] = ArchiveSyncStore()
    return request.app[STORE_KEY]


def get_notifications(request: web.Request) -> SystemNotificationStore:
    if NOTIFY_KEY not in request.app:
        request.app[NOTIFY_KEY] = SystemNotificationStore()
    return request.app[NOTIFY_KEY]


def get_engine(request: web.Request) -> ArchiveSyncEngine:
    if ENGINE_KEY not in request.app:
        notifications = get_notifications(request)
        request.app[ENGINE_KEY] = ArchiveSyncEngine(get_store(request), notify=notifications.notify_event)
    return request.app[ENGINE_KEY]


async def handle_list_policies(request: web.Request) -> web.Response:
    owner = profile(request)
    policies = get_store(request).list_policies(owner=owner)
    return web.json_response({"policies": [p.to_dict() for p in policies]})


async def handle_create_policy(request: web.Request) -> web.Response:
    owner = profile(request)
    try:
        body = await request.json()
    except Exception:
        return web.json_response({"error": "Invalid JSON"}, status=400)
    if not isinstance(body, dict):
        return web.json_response({"error": "Expected a policy object"}, status=400)
    try:
        policy = SyncPolicy(
            policy_id=str(body.get("policy_id") or ""), owner=owner,
            mode=str(body.get("mode") or ""), source_root=str(body.get("source_root") or ""),
            destination=str(body.get("destination") or ""), grant_id=str(body.get("grant_id") or ""),
            schedule_id=str(body.get("schedule_id") or ""),
            max_attempts=int(body.get("max_attempts") or 3))
    except (ArchiveSyncError, TypeError, ValueError) as exc:
        return web.json_response({"error": str(exc)}, status=400)
    if not Path(policy.source_root).expanduser().exists():
        return web.json_response({"error": "source_root does not exist"}, status=400)
    get_store(request).put_policy(policy)
    return web.json_response({"policy": policy.to_dict()}, status=201)


async def _policy_action(request: web.Request, action: str) -> web.Response:
    owner = profile(request)
    policy_id = request.match_info.get("policy_id", "").strip()
    store = get_store(request)
    if store.get_policy(policy_id, owner=owner) is None:
        return web.json_response({"error": "Policy not found"}, status=404)
    if action == "pause":
        updated = store.pause(policy_id, owner=owner)
    elif action == "resume":
        updated = store.resume_policy(policy_id, owner=owner)
    elif action == "revoke":
        updated = store.revoke(policy_id, owner=owner)
    else:
        return web.json_response({"error": "unknown action"}, status=400)
    return web.json_response({"policy": updated.to_dict()})


async def handle_pause_policy(request: web.Request) -> web.Response:
    return await _policy_action(request, "pause")


async def handle_resume_policy(request: web.Request) -> web.Response:
    return await _policy_action(request, "resume")


async def handle_revoke_policy(request: web.Request) -> web.Response:
    return await _policy_action(request, "revoke")


async def handle_run_now(request: web.Request) -> web.Response:
    owner = profile(request)
    policy_id = request.match_info.get("policy_id", "").strip()
    try:
        body = await request.json()
    except Exception:
        body = {}
    resume_from = str(body.get("resume_from") or "") if isinstance(body, dict) else ""
    try:
        run = get_engine(request).run_now(
            policy_id, owner=owner, trigger="manual", resume_from=resume_from or None)
    except ArchiveSyncError as exc:
        return web.json_response({"error": str(exc)}, status=404)
    return web.json_response({"run": run.to_dict()})


async def handle_run_due(request: web.Request) -> web.Response:
    owner = profile(request)
    policy_id = request.match_info.get("policy_id", "").strip()
    try:
        run = get_engine(request).run_due(policy_id, owner=owner)
    except ArchiveSyncError as exc:
        return web.json_response({"error": str(exc)}, status=404)
    return web.json_response({"run": run.to_dict()})


async def handle_get_run(request: web.Request) -> web.Response:
    owner = profile(request)
    run_id = request.match_info.get("run_id", "").strip()
    run = get_store(request).get_run(run_id, owner=owner)
    if run is None:
        return web.json_response({"error": "Run not found"}, status=404)
    return web.json_response({"run": run.to_dict()})


async def handle_list_notifications(request: web.Request) -> web.Response:
    owner = profile(request)
    state = request.query.get("state") or None
    raw_limit = request.query.get("limit", "50")
    try:
        limit = int(raw_limit)
    except ValueError:
        limit = 50
    notifications = get_notifications(request).list(profile=owner, state=state, limit=limit)
    return web.json_response({"notifications": notifications})


async def handle_acknowledge_notification(request: web.Request) -> web.Response:
    owner = profile(request)
    nid = request.match_info.get("notification_id", "").strip()
    record = get_notifications(request).acknowledge(nid, profile=owner)
    if record is None:
        return web.json_response({"error": "Notification not found"}, status=404)
    return web.json_response({"notification": record})


async def handle_resolve_notification(request: web.Request) -> web.Response:
    owner = profile(request)
    nid = request.match_info.get("notification_id", "").strip()
    store = get_notifications(request)
    record = store.get(nid, profile=owner)
    if record is None:
        return web.json_response({"error": "Notification not found"}, status=404)
    try:
        body = await request.json()
    except Exception:
        body = {}
    evidence = dict(body.get("evidence") or {}) if isinstance(body, dict) else {}
    if not evidence.get("verified"):
        return web.json_response(
            {"error": "resolve requires verified recovery evidence"}, status=400)
    resolved = store.resolve_verified(
        record["profile"], record["workflow"], evidence=evidence)
    return web.json_response({"notification": resolved})


async def handle_platform_contract(request: web.Request) -> web.Response:
    """AV-03 shared connector contract + onboarding for the active profile."""
    from app.services.platform_sync import OnboardingState, connector_contract, evaluate_onboarding
    owner = profile(request)
    state = OnboardingState(gmail_account=str(request.query.get("gmail_account") or ""), github_account=str(request.query.get("github_account") or ""), github_remote_url=str(request.query.get("github_remote_url") or ""), github_remote_private=str(request.query.get("github_remote_private") or "").lower() in {"1", "true", "yes"}, github_remote_owner=str(request.query.get("github_remote_owner") or ""), icloud_available=str(request.query.get("icloud_available") or "").lower() in {"1", "true", "yes"}, icloud_plan=str(request.query.get("icloud_plan") or ""), google_drive_available=str(request.query.get("google_drive_available") or "").lower() in {"1", "true", "yes"}, offline=str(request.query.get("offline") or "").lower() in {"1", "true", "yes"}, quota_exceeded=str(request.query.get("quota_exceeded") or "").lower() in {"1", "true", "yes"})
    return web.json_response({"contract": connector_contract(), "profile": owner, "onboarding": evaluate_onboarding(state)})


async def handle_notification_link(request: web.Request) -> web.Response:
    """Resolve a notification deep link; expired targets fall back to /system."""
    owner = profile(request)
    nid = request.match_info.get("notification_id", "").strip()
    store = get_notifications(request)
    sync_store = get_store(request)
    def exists(target: str) -> bool:
        return sync_store.get_run(target, owner=owner) is not None or sync_store.get_policy(target, owner=owner) is not None
    link = store.resolve_deep_link(nid, profile=owner, run_exists=exists)
    return web.json_response({"notification_id": nid, "deep_link": link})


def register_archive_sync_routes(app: web.Application) -> None:
    app.router.add_get("/api/archive-sync/policies", handle_list_policies)
    app.router.add_post("/api/archive-sync/policies", handle_create_policy)
    app.router.add_post("/api/archive-sync/policies/{policy_id}/pause", handle_pause_policy)
    app.router.add_post("/api/archive-sync/policies/{policy_id}/resume", handle_resume_policy)
    app.router.add_post("/api/archive-sync/policies/{policy_id}/revoke", handle_revoke_policy)
    app.router.add_post("/api/archive-sync/policies/{policy_id}/run-now", handle_run_now)
    app.router.add_post("/api/archive-sync/policies/{policy_id}/run-due", handle_run_due)
    app.router.add_get("/api/archive-sync/runs/{run_id}", handle_get_run)
    app.router.add_get("/api/system/notifications", handle_list_notifications)
    app.router.add_post("/api/system/notifications/{notification_id}/acknowledge", handle_acknowledge_notification)
    app.router.add_post("/api/system/notifications/{notification_id}/resolve", handle_resolve_notification)
    app.router.add_get("/api/system/notifications/{notification_id}/link", handle_notification_link)
    app.router.add_get("/api/platform/connector-contract", handle_platform_contract)
    log.debug("Archive-sync routes registered")
