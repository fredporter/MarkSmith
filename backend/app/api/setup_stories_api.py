"""Outstanding Setup Steps, completed in-page; secrets in Snackbar.

A step is outstanding while its required Snackbar Secret Store namespace
is absent. Presence is metadata only; values are never returned. The
Feedmachine/CogSend steps run natively here: migrate the existing
encryption key from its legacy MarkSmith namespace into the canonical
Feedmachine namespace (hash-verified, original kept, never rotated), and
save a CogSend API key entered in the page. No terminal, no external
setup page. Secrets live in Snackbar; setups run as Stories.
"""
from __future__ import annotations

import hashlib
import subprocess

from aiohttp import web

# id, title, workspace, required namespaces as
# (namespace, client, step label when missing, step kind).
STORIES = [
    {
        "id": "feedmachine-fitzroysttheatre",
        "title": "Feedmachine / CogSend — Fitzroy St Theatre",
        "workspace": "fitzroysttheatre",
        "requires": [
            ("snackbar/feedmachine/fitzroysttheatre/app-encryption-key",
             "feedmachine", "Step 1: migrate encryption key to Snackbar",
             "migrate-encryption-key"),
            ("snackbar/feedmachine/fitzroysttheatre/api-token",
             "feedmachine", "Step 7: CogSend API key into Snackbar",
             "cogsend-api-key"),
        ],
    },
    {
        "id": "publishsmith-wordpress",
        "title": "PublishSmith — WordPress",
        "workspace": "wizard",
        "requires": [
            ("snackbar/publishsmith/media-studio/user",
             "publishsmith", "WordPress username", "secret"),
            ("snackbar/publishsmith/media-studio/app-password",
             "publishsmith", "WordPress application password", "secret"),
        ],
    },
]

LEGACY_ENCRYPTION_KEY = (
    "snackbar/marksmith/env/usocial-fitzroysttheatre-app-encryption-key")
CANONICAL_ENCRYPTION_KEY = (
    "snackbar/feedmachine/fitzroysttheatre/app-encryption-key")
COGSEND_API_KEY = "snackbar/feedmachine/fitzroysttheatre/api-token"


def _secrets():
    from snackbar import secrets
    return secrets


def _present(namespace: str, client: str) -> bool:
    try:
        return subprocess.run(
            ["security", "find-generic-password", "-a", client,
             "-s", namespace],
            capture_output=True, timeout=10).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def outstanding() -> list[dict]:
    out = []
    for story in STORIES:
        steps = [
            {"label": label, "kind": kind, "namespace": ns}
            for ns, client, label, kind in story["requires"]
            if not _present(ns, client)
        ]
        if steps:
            out.append({k: story[k] for k in ("id", "title", "workspace")}
                       | {"missingSteps": [s["label"] for s in steps],
                          "steps": steps})
    return out


def _store_verified(namespace: str, client: str, value: str) -> None:
    secrets = _secrets()
    secrets.store(namespace, client, value)
    check = secrets.use(namespace, client)
    if hashlib.sha256(check.encode()).digest() != \
            hashlib.sha256(value.encode()).digest():
        raise RuntimeError("Snackbar verification mismatch")


def migrate_encryption_key() -> dict:
    """Legacy MarkSmith namespace -> canonical Feedmachine namespace."""
    secrets = _secrets()
    if secrets.exists(CANONICAL_ENCRYPTION_KEY, "feedmachine"):
        return {"ok": True, "already_in_snackbar": True,
                "stored": CANONICAL_ENCRYPTION_KEY}
    try:
        value = secrets.use(LEGACY_ENCRYPTION_KEY, "marksmith")
    except Exception as exc:
        raise RuntimeError(
            "Existing encryption key not found in Snackbar legacy "
            "namespace; nothing migrated") from exc
    if not value:
        raise RuntimeError("Existing encryption key is empty; nothing migrated")
    _store_verified(CANONICAL_ENCRYPTION_KEY, "feedmachine", value)
    return {"ok": True, "migrated": True, "verified": True,
            "original_kept": True, "stored": CANONICAL_ENCRYPTION_KEY}


def save_cogsend_api_key(value: str) -> dict:
    value = (value or "").strip()
    if not value.startswith("cog_"):
        raise ValueError("CogSend API key must start with cog_")
    _store_verified(COGSEND_API_KEY, "feedmachine", value)
    return {"ok": True, "stored": COGSEND_API_KEY}


def save_story_secret(story_id: str, namespace: str, value: str) -> dict:
    """Generic in-page secret entry, allowlisted to declared steps."""
    value = (value or "").strip()
    if not value:
        raise ValueError("value is required")
    for story in STORIES:
        if story["id"] != story_id:
            continue
        for ns, client, _label, kind in story["requires"]:
            if ns == namespace and kind == "secret":
                _store_verified(ns, client, value)
                return {"ok": True, "stored": ns}
    raise ValueError("namespace is not a declared setup step")


async def handle_setup_stories(request):
    items = outstanding()
    return web.json_response({"outstanding": items, "count": len(items),
                              "stepCount": sum(len(i["missingSteps"])
                                               for i in items)})


async def handle_migrate_encryption_key(request):
    try:
        return web.json_response(migrate_encryption_key())
    except Exception as exc:
        return web.json_response({"ok": False, "error": str(exc)}, status=500)


async def handle_cogsend_api_key(request):
    try:
        body = await request.json()
    except Exception:
        return web.json_response({"ok": False, "error": "Invalid JSON body"},
                                 status=400)
    try:
        return web.json_response(save_cogsend_api_key(body.get("value", "")))
    except ValueError as exc:
        return web.json_response({"ok": False, "error": str(exc)}, status=400)
    except Exception as exc:
        return web.json_response({"ok": False, "error": str(exc)}, status=500)


async def handle_story_secret(request):
    try:
        body = await request.json()
    except Exception:
        return web.json_response({"ok": False, "error": "Invalid JSON body"},
                                 status=400)
    try:
        return web.json_response(save_story_secret(
            request.match_info["story_id"],
            body.get("namespace", ""), body.get("value", "")))
    except ValueError as exc:
        return web.json_response({"ok": False, "error": str(exc)}, status=400)
    except Exception as exc:
        return web.json_response({"ok": False, "error": str(exc)}, status=500)


def register_setup_stories_routes(app):
    app.router.add_get("/api/setup-stories", handle_setup_stories)
    app.router.add_post(
        "/api/setup-stories/feedmachine-fitzroysttheatre/migrate-encryption-key",
        handle_migrate_encryption_key)
    app.router.add_post(
        "/api/setup-stories/feedmachine-fitzroysttheatre/cogsend-api-key",
        handle_cogsend_api_key)
    app.router.add_post("/api/setup-stories/{story_id}/secret",
                        handle_story_secret)
