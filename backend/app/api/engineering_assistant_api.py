"""uEngineering approval proxy for the embedded assistant surface.

Owner: uCore assistant. Lifecycle: registered with the other API routes;
removal is deleting this module and its registration line.

The assistant-ui engineering toolkit collects a human decision in the
thread; this endpoint forwards it to uEngineering's own form handler,
which re-validates board revision, card column, commit, and CI evidence
before recording anything. uCore never decides approvals itself.

uEngineering rejects posts whose Host/Origin do not match its loopback
authority, so the proxy sets both explicitly. It follows no redirects:
the 303 Location notice is returned to the caller as JSON.
"""
from __future__ import annotations

from urllib.parse import parse_qs, urlparse

import httpx
from aiohttp import web

from app.api.local_assistant_api import active_assistant_profile, read_body
from app.services.kanban_control import ENG_BOARD_ORIGIN

_INTENTS = {"approve", "park"}


async def _forward_decision(payload: dict) -> dict:
    authority = urlparse(ENG_BOARD_ORIGIN).netloc
    form = {
        "board": payload["board"],
        "card": payload["card"],
        "revision": str(payload["revision"]),
        "intent": payload["intent"],
        "commit": payload["commit"],
        "reason": payload["reason"],
        "return_to": "approvals",
    }
    async with httpx.AsyncClient(timeout=30.0, follow_redirects=False) as client:
        response = await client.post(
            f"{ENG_BOARD_ORIGIN}/",
            data=form,
            headers={
                "Host": authority,
                "Origin": ENG_BOARD_ORIGIN,
                "Content-Type": "application/x-www-form-urlencoded",
            },
        )
    if response.status_code not in (303, 302):
        raise web.HTTPBadGateway(
            text=f"uEngineering returned HTTP {response.status_code}."
        )
    location = response.headers.get("Location", "")
    query = parse_qs(urlparse(location).query)
    notice = query.get("notice", [""])[0]
    # uEngineering redirects to the card on success (no notice, or the
    # "Sent back for more work." confirmation) and back with ?notice=<error>
    # on refusal. A refusal notice is anything that is not the confirmation.
    refused = bool(notice) and notice != "Sent back for more work."
    return {"ok": not refused, "notice": notice, "location": location}


async def engineering_decide(request: web.Request) -> web.Response:
    active_assistant_profile(request, "edit_preferences")
    value = await read_body(request)
    board = str(value.get("board") or "").strip()
    card = str(value.get("card") or "").strip()
    intent = str(value.get("intent") or "").strip()
    commit = str(value.get("commit") or "").strip()
    reason = str(value.get("reason") or "").strip()
    revision = value.get("revision")
    if not board or not card or intent not in _INTENTS:
        raise web.HTTPBadRequest(text="Choose a board, a card, and an approve or park decision.")
    if type(revision) is not int:
        raise web.HTTPBadRequest(text="Reload the board before saving.")
    if intent == "approve" and not commit:
        raise web.HTTPBadRequest(text="Approval needs the review commit.")
    if intent == "park" and len(reason) < 8:
        raise web.HTTPBadRequest(text="Sending back needs a reason of at least eight characters.")
    if len(reason) > 2000:
        raise web.HTTPBadRequest(text="Keep the reason within 2,000 characters.")
    try:
        result = await _forward_decision(
            {
                "board": board,
                "card": card,
                "revision": revision,
                "intent": intent,
                "commit": commit,
                "reason": reason,
            }
        )
    except httpx.HTTPError:
        raise web.HTTPServiceUnavailable(
            text="uEngineering is unavailable. Start it before recording a decision."
        ) from None
    return web.json_response(result)


def register(app: web.Application) -> None:
    app.router.add_post("/api/assistant/engineering/decide", engineering_decide)
