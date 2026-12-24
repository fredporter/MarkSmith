"""Advanced tools / Wizard workspace catalogue API (K13, S2).

``GET /api/advanced-tools`` -- one read-only projection of the reviewed
Google, engineering and surface-recipe workflows plus the A06 skills
and the reviewed app catalogue, each labelled with capability, effect
and status by :mod:`app.services.advanced_tools_catalogue`.

Reads require an authenticated human profile (the K09 canonical-role
gate, shared with the K10 curation API); the per-row ``available`` flag additionally
requires the row's K09 capability, so a Knight sees the labels without
being offered an action the server would refuse. There are no writes:
opening a row means/to its owning surface, which keeps its own gates.
Retired arbitrary development execution is listed as ``retired`` and
is never made runnable here.
"""
from __future__ import annotations

import logging
from typing import Any

from aiohttp import web

from app.services.advanced_tools_catalogue import build_catalogue

log = logging.getLogger("ucore.api.advanced_tools")

FORBIDDEN = "Your active profile does not have this capability."


def _require_authenticated() -> dict[str, Any]:
    """Authenticated non-guest gate on the K09 canonical role matrix.

    Refuses unauthenticated, empty-profile and guest-residue identities.
    The raw stored string is crossed through
    :mod:`app.services.human_roles` (K09, shipped ``a46e5``): wizard,
    sorcerer and knight -- including the ``sorceror`` alias and legacy
    WordPress strings -- resolve to a human role and pass; the ``guest``
    residue, unknown strings and device-profile strings (``crypt``,
    ``drone``, ``tomb``, ...) resolve with needs-attention and are refused.
    Header/display state is never consulted, so no spoofing or
    ``advancedView`` toggle can elevate a caller. Wizard authority is
    deliberately NOT required for the labels: every human role may read
    the catalogue, and the per-row ``available`` flag still gates any
    action the server would refuse.
    """
    from app.services.human_roles import canonical_role
    from app.services.identity import get_full_identity

    identity = get_full_identity()
    profile = identity.get("active_profile") or {}
    role = str(profile.get("role") or "").strip().casefold()
    _canonical, needs_attention, _reason = canonical_role(role)
    if (not identity.get("authenticated")
            or not str(identity.get("active_profile_id") or "").strip()
            or not role
            or role in {"guest", "ghost"}
            or needs_attention):
        raise web.HTTPForbidden(text=FORBIDDEN)
    return identity


def _inventories() -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Live skill registry + resolver-described catalogue applications."""
    from app.services.app_catalogue import resolver
    from app.services.app_catalogue.manifest import catalogue_path, load_catalogue
    from app.skills.registry import list_skills

    skills = list_skills()
    catalogue = load_catalogue(catalogue_path())
    applications: list[dict[str, Any]] = []
    for entry in catalogue.get("entries") or []:
        if entry.get("type") != "application":
            continue
        described = dict(entry)
        try:
            described.update(resolver.evaluate(entry))
        except Exception:  # noqa: BLE001 - a failed probe must not hide the entry
            log.warning("Catalogue resolver failed for %s", entry.get("id"), exc_info=True)
            described.setdefault("state", "")
        applications.append(described)
    return skills, applications


async def handle_get_advanced_tools(request: web.Request) -> web.Response:
    """GET /api/advanced-tools -- labelled catalogue projection (read-only)."""
    identity = _require_authenticated()
    caps = identity.get("human_roles") or {}
    try:
        skills, applications = _inventories()
    except Exception:  # noqa: BLE001 - a broken inventory must not hide the labels
        log.warning("Advanced tools inventory load failed; serving labels only", exc_info=True)
        skills, applications = [], []
    payload = build_catalogue(
        skills=skills, applications=applications, capabilities=caps
    )
    return web.json_response(payload)


def register_advanced_tools_routes(app: web.Application) -> None:
    """Register the Advanced tools catalogue endpoint (K13 pass 1)."""
    app.router.add_get("/api/advanced-tools", handle_get_advanced_tools)
    log.info("Registered advanced tools catalogue API routes")
