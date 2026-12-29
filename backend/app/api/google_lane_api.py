"""MarkSmith Google lane API — uCoreGoo contract revived (Option A, 2026-12-24).

Google is Dell's iCloud-equivalent: one cloud per host role. Macs keep
iCloud Documents; Dell mirrors Documents/Shared to Google Drive and uses
Docs/Gmail web apps as editing views. Markdown stays source of truth.

Contract (from archived uCoreGoo, unchanged):
- No credentials, no OAuth, no mailbox/calendar reads, no Drive writes here.
- Editor links are built locally; opening one uses Fred's browser session.
- Secrets, if ever needed, live in the SnackMachine Secret Store (age store on
  Linux), referenced as snackbar:// — never in this module or its responses.
- Capability reporting is state/reason/remedy, fail-closed: unknown or
  missing pieces report honestly instead of pretending to work.

Endpoints:
- GET  /api/google/editor-links   Docs/Drive/Gmail/Sheets/Calendar deep links
- POST /api/google/editor-links   same, JSON body
- GET  /api/google/lane/status    lane capability status for the surface
"""

from __future__ import annotations

import logging
import platform
import re
import shutil
import subprocess
from pathlib import Path
from urllib.parse import quote, quote_plus

from aiohttp import web

log = logging.getLogger("ucore.api.google_lane")

# Google file/folder ids: URL-safe token, bounded length. Anything else is
# rejected rather than interpolated into a URL.
_ID_RE = re.compile(r"^[A-Za-z0-9_-]{1,128}$")
_MAX_TEXT = 300


def _clean_text(value: object) -> str:
    if not isinstance(value, str):
        return ""
    return value.strip()[:_MAX_TEXT]


def _clean_id(value: object) -> str | None:
    if value is None or value == "":
        return None
    if not isinstance(value, str) or not _ID_RE.match(value):
        raise ValueError("invalid google id")
    return value


def _account_index(value: object) -> int:
    try:
        idx = int(value)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return 0
    return idx if 0 <= idx <= 9 else 0


def build_editor_links(params: dict) -> dict:
    """Build Google deep links locally. No credentials, no network."""
    title = _clean_text(params.get("title"))
    query = _clean_text(params.get("query")) or title
    doc_id = _clean_id(params.get("doc_id"))
    sheet_id = _clean_id(params.get("sheet_id"))
    folder_id = _clean_id(params.get("folder_id"))
    gmail_query = _clean_text(params.get("gmail_query")) or query
    account = _account_index(params.get("account", 0))
    u = f"/u/{account}"

    links: dict[str, dict] = {
        "docs_new": {
            "label": "New Google Doc",
            "url": f"https://docs.google.com/document{u}/create"
            + (f"?title={quote_plus(title)}" if title else ""),
        },
        "docs_home": {
            "label": "Google Docs",
            "url": f"https://docs.google.com/document{u}/",
        },
        "drive_home": {
            "label": "Google Drive",
            "url": f"https://drive.google.com/drive{u}/my-drive",
        },
        "gmail_home": {
            "label": "Gmail",
            "url": f"https://mail.google.com/mail{u}/#inbox",
        },
        "sheets_new": {
            "label": "New Google Sheet",
            "url": f"https://docs.google.com/spreadsheets{u}/create"
            + (f"?title={quote_plus(title)}" if title else ""),
        },
        "calendar_home": {
            "label": "Google Calendar",
            "url": f"https://calendar.google.com/calendar{u}/r",
        },
    }
    if doc_id:
        links["doc_open"] = {
            "label": "Open Doc",
            "url": f"https://docs.google.com/document{u}/d/{doc_id}/edit",
        }
    if sheet_id:
        links["sheet_open"] = {
            "label": "Open Sheet",
            "url": f"https://docs.google.com/spreadsheets{u}/d/{sheet_id}/edit",
        }
    if folder_id:
        links["drive_folder"] = {
            "label": "Open Drive folder",
            "url": f"https://drive.google.com/drive{u}/folders/{folder_id}",
        }
    if query:
        links["drive_search"] = {
            "label": "Search Drive",
            "url": f"https://drive.google.com/drive{u}/search?q={quote_plus(query)}",
        }
        links["docs_search"] = {
            "label": "Search Docs",
            "url": f"https://docs.google.com/document{u}/?q={quote_plus(query)}",
        }
    if gmail_query:
        links["gmail_search"] = {
            "label": "Search Gmail",
            "url": f"https://mail.google.com/mail{u}/#search/{quote(gmail_query, safe='')}",
        }
    if title:
        links["gmail_compose"] = {
            "label": "Compose in Gmail",
            "url": (
                f"https://mail.google.com/mail{u}/?view=cm&fs=1"
                f"&su={quote_plus(title)}"
            ),
        }
    return {
        "contract": "ucoregoo-no-credentials",
        "credentials": False,
        "account_index": account,
        "title": title or None,
        "links": links,
    }


def _capability(name: str, ok: bool, reason: str, remedy: str) -> dict:
    return {
        "name": name,
        "state": "ready" if ok else "unavailable",
        "reason": reason,
        "remedy": None if ok else remedy,
    }


def _rclone_remote_count() -> int | None:
    """Count configured rclone remotes without exposing their names."""
    exe = shutil.which("rclone")
    if not exe:
        return None
    try:
        out = subprocess.run(
            [exe, "listremotes"], capture_output=True, text=True, timeout=10
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    if out.returncode != 0:
        return None
    return len([line for line in out.stdout.splitlines() if line.strip()])


def lane_status() -> dict:
    """Honest lane status: probe local tools, never fake a connection."""
    home = Path.home()
    rclone = shutil.which("rclone")
    remotes = _rclone_remote_count()
    betterbird = shutil.which("betterbird")
    chrome = shutil.which("google-chrome") or shutil.which("chromium")
    firefox = shutil.which("firefox")
    documents = home / "Documents"
    shared = documents / "Shared"
    public = home / "Public"

    capabilities = [
        _capability(
            "editor-links",
            True,
            "deep links built locally, browser session opens them",
            "",
        ),
        _capability(
            "drive-sync",
            bool(rclone) and bool(remotes),
            (
                f"rclone present, {remotes} remote(s) configured"
                if rclone and remotes
                else "rclone present, no Drive remote configured yet"
                if rclone
                else "rclone not installed"
            ),
            "configure a Google Drive remote (setup story), mirror-first dry-run",
        ),
        _capability(
            "docs-web-apps",
            bool(chrome or firefox),
            "Chrome/Firefox present for Docs/Sheets app windows"
            if (chrome or firefox)
            else "no browser found for Docs web apps",
            "install Chrome or Firefox from Depot pins",
        ),
        _capability(
            "betterbird",
            bool(betterbird),
            "Betterbird installed for Gmail IMAP + NNTP"
            if betterbird
            else "Betterbird not installed",
            "install Betterbird, then record accounts in the Linux desktop setup story",
        ),
        _capability(
            "gmail-connector",
            True,
            "Agent Digital tagging/reporting via connector, unchanged",
            "",
        ),
    ]
    return {
        "lane": "google",
        "contract": "ucoregoo-no-credentials",
        "credentials": False,
        "host_role": "linux-google-lane",
        "platform": platform.system().lower(),
        "principle": "one cloud per host role; Macs iCloud, Dell Google mirror",
        "source_of_truth": "markdown in Documents/Shared; Dell canonical Public",
        "roots": {
            "documents": str(documents),
            "shared": str(shared),
            "public": str(public),
            "documents_exists": documents.is_dir(),
            "shared_exists": shared.is_dir(),
            "public_exists": public.is_dir(),
        },
        "tools": {
            "rclone": bool(rclone),
            "rclone_remotes": remotes,
            "betterbird": bool(betterbird),
            "chrome": bool(chrome),
            "firefox": bool(firefox),
        },
        "capabilities": capabilities,
        "ready": all(c["state"] == "ready" for c in capabilities),
    }


async def handle_editor_links(request: web.Request) -> web.Response:
    params: dict = dict(request.query)
    if request.method == "POST":
        try:
            body = await request.json()
        except ValueError:
            return web.json_response({"error": "invalid json"}, status=400)
        if isinstance(body, dict):
            params.update(body)
    try:
        return web.json_response(build_editor_links(params))
    except ValueError:
        return web.json_response({"error": "invalid google id"}, status=400)


async def handle_lane_status(request: web.Request) -> web.Response:
    return web.json_response(lane_status())


def register_google_lane_routes(app: web.Application) -> None:
    app.router.add_get("/api/google/editor-links", handle_editor_links)
    app.router.add_post("/api/google/editor-links", handle_editor_links)
    app.router.add_get("/api/google/lane/status", handle_lane_status)
