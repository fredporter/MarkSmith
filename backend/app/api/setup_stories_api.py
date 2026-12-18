"""Outstanding Setup Stories: badge count for the toolbar, Setup tab list.

A story is outstanding while any of its required Snackbar Secret Store
namespaces is absent. Presence is metadata only (Keychain
find-generic-password without -w): values are never read here.
Secrets live in Snackbar; setups run as Stories, never terminal dances.
"""
from __future__ import annotations

import subprocess

from aiohttp import web

# id, title, workspace, start command, story URL, required namespaces
# as (namespace, client, step label when missing).
STORIES = [
    {
        "id": "feedmachine-fitzroysttheatre",
        "title": "Feedmachine / CogSend — Fitzroy St Theatre",
        "workspace": "fitzroysttheatre",
        "start": "cd ~/Code/Feedmachine/social && python3 scripts/setup_story.py",
        "url": "http://127.0.0.1:8489",
        "requires": [
            ("snackbar/feedmachine/fitzroysttheatre/app-encryption-key",
             "feedmachine", "Step 1: migrate encryption key to Snackbar"),
            ("snackbar/feedmachine/fitzroysttheatre/api-token",
             "feedmachine", "Step 7: CogSend API key into Snackbar"),
        ],
    },
    {
        "id": "publishsmith-wordpress",
        "title": "PublishSmith — WordPress",
        "workspace": "wizard",
        "start": "cd ~/Code/PublishSmith && python3 scripts/setup_story.py",
        "url": "http://127.0.0.1:8488",
        "requires": [
            ("snackbar/publishsmith/media-studio/user",
             "publishsmith", "WordPress username"),
            ("snackbar/publishsmith/media-studio/app-password",
             "publishsmith", "WordPress application password"),
        ],
    },
]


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
        missing = [label for ns, client, label in story["requires"]
                   if not _present(ns, client)]
        if missing:
            out.append({k: story[k] for k in
                        ("id", "title", "workspace", "start", "url")}
                       | {"missingSteps": missing})
    return out


async def handle_setup_stories(request):
    items = outstanding()
    return web.json_response({"outstanding": items, "count": len(items)})


def register_setup_stories_routes(app):
    app.router.add_get("/api/setup-stories", handle_setup_stories)
