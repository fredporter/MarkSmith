"""MarkSmith host adapter for FeedMachine-owned dispatch/interests/social.

FeedMachine owns the HTTP routes and domain logic. MarkSmith only supplies
host paths/integrations (vault locations, identity, research queue, task
promotion, activity pod, canon guard) and registers the extension routes.
"""
from __future__ import annotations

import importlib
import logging
import os
import sys
from pathlib import Path
from typing import Any

from app.core.settings import settings

log = logging.getLogger("marksmith.feedmachine_adapter")
_feedmachine: Any | None = None
_host: Any | None = None


def feedmachine_root() -> Path:
    configured = os.environ.get("FEEDMACHINE_PATH", "").strip()
    return Path(configured).expanduser() if configured else settings.udos_root / "Feedmachine"


def load_feedmachine():
    global _feedmachine
    if _feedmachine is not None:
        return _feedmachine
    root = feedmachine_root()
    if root.exists() and str(root) not in sys.path:
        sys.path.insert(0, str(root))
    _feedmachine = importlib.import_module("feedmachine.routes")
    return _feedmachine


def _ingest_activity(**kwargs):
    from app.services.feed_store import FeedServer
    return FeedServer().ingest_activity_sync(**kwargs)


def _promote_activity_to_task(activity, **kwargs):
    from app.services.feed_workflow import promote_activity_to_task
    return promote_activity_to_task(activity, **kwargs)


def _link_task_activity(task_id: str, dispatch_id: str, rsvp_index: int) -> None:
    from app.services.feed_store import FeedServer
    feed = FeedServer()
    ext_id = f"{dispatch_id}_rsvp_{rsvp_index + 1}"
    rows = feed._conn.execute(
        "SELECT id FROM user_activity WHERE source = 'dispatch' AND external_id = ?",
        (ext_id,),
    ).fetchall()
    if rows:
        act_id = rows[0]["id"]
        feed._conn.execute(
            "INSERT INTO task_activity_links (task_id, activity_id, link_type) VALUES (?, ?, 'dispatch_rsvp')",
            (task_id, act_id),
        )
        feed._conn.execute("UPDATE user_activity SET processed = 1 WHERE id = ?", (act_id,))
        feed._conn.commit()


def _generated_asset_path(asset_name: str) -> Path:
    from app.core.canon_guard import assert_writable, generated_elements_dir
    return assert_writable(generated_elements_dir() / asset_name)


def _motif_presets() -> dict:
    try:
        from app.services.uvector_bob import MOTIF_PRESETS
        return MOTIF_PRESETS
    except Exception as exc:
        log.warning("Could not load BOB motifs: %s", exc)
        return {}


def _generate_bob(*, motif: str, palette_id: str, steps: int, delay_ms: int, bob_id: str, bob_name: str):
    from app.services.uvector_bob import (
        compile_svg_to_bob,
        compile_svgs_to_gif,
        generate_vector_motif,
    )
    frames = generate_vector_motif(motif, palette_id=palette_id, steps=steps)
    gif_bytes = compile_svgs_to_gif(frames, delay_ms=delay_ms, palette_id=palette_id)
    bob_def = compile_svg_to_bob(frames[0], id=bob_id, name=bob_name, palette_id=palette_id)
    return gif_bytes, bob_def


def _profile_owner(request) -> str:
    from app.api.connections_api import profile
    return profile(request)


def _interest_store_factory(owner: str):
    from app.identity.story_store import IdentityStoryStore
    return IdentityStoryStore(profile_id=owner)


def _binder_exists(binder_id: str) -> bool:
    try:
        from app.flow import binder_engine
        binder_engine._existing_binder_dir(binder_id)
        return True
    except Exception:
        return False


def _research_queue():
    from app.api.research_api import get_queue
    return get_queue()


def _profile_ids() -> list[str]:
    from app.services.identity import load_identity
    return [profile.id for profile in load_identity().profiles]


def _secret_use(namespace: str, client: str):
    from snackbar import secrets
    return secrets.use(namespace, client)


def _secret_store(namespace: str, client: str, value: str) -> None:
    from snackbar import secrets
    secrets.store(namespace, client, value)


def _secret_exists(namespace: str, client: str) -> bool:
    from snackbar import secrets
    return secrets.exists(namespace, client)


def _secret_delete(namespace: str, client: str) -> bool:
    from snackbar import secrets
    return secrets.delete(namespace, client)


def _record_evidence(task_id: str, *, title: str, detail: str, refs: list) -> None:
    from app.flow.task_evidence import append
    append(task_id, kind="run", title=title, detail=detail,
           actor="cogsend-schedule", refs=refs,
           capabilities=["social.schedule"])


def _create_social_task(*, title, workspace, feed_id, run_at,
                        connection_ids, board="inbox") -> dict:
    from app.flow.task_store import write_task_markdown
    from app.services.social_task_template import render_social_task
    rendered = render_social_task(
        title=title, workspace=workspace, feed_id=feed_id, run_at=run_at,
        connection_ids=connection_ids)
    written = write_task_markdown(
        title=title, board=board, status="todo",
        body=rendered.split("---\n", 2)[-1].strip(),
        source="usocial", source_id=feed_id,
        metadata={
            "workspace": workspace, "feed_id": feed_id, "run_at": run_at,
            "connection_ids": ", ".join(connection_ids), "due": run_at,
            "tags": ["social", workspace], "capability": "social.schedule",
        })
    return {**written, "run_at": run_at}


def _assert_writable(path: Path) -> Path:
    from app.core.canon_guard import assert_writable
    return assert_writable(path)


def build_host():
    global _host
    if _host is not None:
        return _host
    load_feedmachine()
    from feedmachine.host import FeedmachineHost

    from app.core.canon_guard import CanonWriteDenied, find_element_asset
    from app.services.device_calc import calc_display_capability, calc_storage_capacity
    from app.services.email_dispatch import compile_prose_email

    sonic = settings.udos_root / "SonicScrewdriver" / ".venv" / "bin" / "sonic"
    _host = FeedmachineHost(
        dispatch_root=settings.vault_root / "Memory" / "Activity" / "Transport",
        token_index_path=settings.data_dir / "dispatch_tokens.json",
        feeds_dir=settings.vault_root / "Memory" / "Activity" / "feeds",
        catalog_path=settings.public_vault_root / "global-knowledge" / "elements" / "catalog.json",
        shared_vault_root=settings.shared_vault_root,
        sonic_executable=sonic if sonic.exists() else None,
        ingest_activity=_ingest_activity,
        promote_activity_to_task=_promote_activity_to_task,
        link_task_activity=_link_task_activity,
        find_element_asset=find_element_asset,
        generated_asset_path=_generated_asset_path,
        compile_prose_email=compile_prose_email,
        calc_display_capability=calc_display_capability,
        calc_storage_capacity=calc_storage_capacity,
        motif_presets=_motif_presets,
        generate_bob=_generate_bob,
        profile_owner=_profile_owner,
        interest_store_factory=_interest_store_factory,
        binder_exists=_binder_exists,
        research_queue=_research_queue,
        profile_ids=_profile_ids,
        assert_writable=_assert_writable,
        social_workspaces_root=settings.udos_home / "usocialfeed" / "workspaces",
        social_registry_path=feedmachine_root() / "workspaces.toml",
        social_root=feedmachine_root() / "social",
        data_db_path=settings.data_dir / "feedmachine-data.sqlite",
        binder_root=settings.vault_root.parent / "Binder"
        if settings.vault_root else Path.home() / "Documents" / "Binder",
        udos_home=settings.udos_home,
        vault_root=settings.vault_root,
        secret_use=_secret_use,
        secret_store=_secret_store,
        secret_exists=_secret_exists,
        secret_delete=_secret_delete,
        record_evidence=_record_evidence,
        create_social_task=_create_social_task,
        write_denied_exceptions=(CanonWriteDenied,),
    )
    return _host


FEEDMACHINE_HOST = "everland"
FEEDMACHINE_TAILNET_URL = "https://everland.tailc7bdeb.ts.net:8443"
_HOST_ALIASES = {"everland", "dell-mint", "linux"}
# Mac -> everland proxy allowlist: reads plus Setup Story writes only.
# Deploy/schedule/publish actions never proxy (drafts only).
_PROXY_POST_ACTIONS = {"secrets", "settings", "feed-settings",
                       "feed-item", "materialise", "save-api-key",
                       "cloudflare-verify", "provision-dry-run"}
# Data/snack API proxy (Mac tailnet access): reads + configure/run
# pulls proxy; Flicket webhook ingress and WordPress writes never do.
_PROXY_DATA_POST_PREFIXES = ("/meta/sync", "/meta/import", "/gmail/import",
                             "/snacks/", "/runs")


def is_feedmachine_host() -> bool:
    """Everland is the canonical FeedMachine host (2026-12-24).

    FEEDMACHINE_HOST_DEVICE overrides for tests/dev; otherwise Linux
    home-network host runs routes, macOS hosts (iMac/MacBook) proxy
    social-space reads/Setup Story writes to everland over tailnet.
    """
    import platform
    override = os.environ.get("FEEDMACHINE_HOST_DEVICE", "").strip()
    if override:
        return override in _HOST_ALIASES
    return platform.system() == "Linux"


def register_feedmachine_routes(app) -> None:
    if is_feedmachine_host():
        routes = load_feedmachine()
        routes.register_routes(app, build_host())
        return
    # Macs: proxy to everland (tailnet-only Serve -> vite -> backend,
    # so everland sees a loopback request). Media/feed/settings and
    # create-space work from the Mac UI; vaults stay canonical on
    # everland, never duplicated. Falls back to an honest hosted
    # stub when everland is unreachable.
    from aiohttp import ClientSession, ClientTimeout, web

    async def proxy(request):
        action = request.match_info.get("action", "")
        if "/data/" in request.path and request.method == "POST" and (
                request.path.endswith("/flicket/webhook")
                or request.path.endswith("/wordpress/write")):
            return web.json_response(
                {"error": "Webhook ingress / WordPress writes never "
                          "proxy via Mac."}, status=403)
        if request.method == "POST" and action and action not in _PROXY_POST_ACTIONS:
            return web.json_response(
                {"error": "Drafts only: this action runs on everland, "
                          "not via the Mac proxy."}, status=403)
        url = FEEDMACHINE_TAILNET_URL + request.path_qs
        body = await request.read()
        headers = {"Content-Type": request.content_type} if body else {}
        try:
            async with ClientSession(timeout=ClientTimeout(total=20)) as session:
                async with session.request(request.method, url, data=body or None,
                                           headers=headers) as upstream:
                    payload = await upstream.read()
                    return web.Response(
                        body=payload, status=upstream.status,
                        content_type=upstream.content_type,
                        headers={"Cache-Control": "no-store"})
        except Exception:
            if request.method == "GET" and request.path.endswith("/workspaces"):
                return web.json_response({
                    "workspaces": [], "hosted_on": FEEDMACHINE_HOST,
                    "url": FEEDMACHINE_TAILNET_URL,
                    "message": "FeedMachine is hosted on everland (home "
                               "network); it is unreachable right now.",
                }, headers={"Cache-Control": "no-store"})
            return web.json_response(
                {"error": "everland unreachable over tailnet."}, status=502)

    for prefix in ("/api/feedmachine/social", "/api/system/social"):
        app.router.add_get(f"{prefix}/workspaces", proxy)
        app.router.add_get(f"{prefix}/workspaces/{{tail:.*}}", proxy)
        app.router.add_post(f"{prefix}/workspaces", proxy)
        app.router.add_post(f"{prefix}/workspaces/{{name}}/{{action}}", proxy)
    app.router.add_get("/api/feedmachine/data/{tail:.*}", proxy)
    app.router.add_post("/api/feedmachine/data/{tail:.*}", proxy)
    log.info("FeedMachine hosted on %s; Mac proxy on", FEEDMACHINE_HOST)


async def run_due_interest_digests(**kwargs):
    routes = load_feedmachine()
    return await routes.run_due_interest_digests(build_host(), **kwargs)
