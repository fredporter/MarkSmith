"""Server-owned execution authority for skill entry points.

Every entry point derives the profile and scope from uCore's session identity.
Callers may request an operation; they never choose their own authority.

Developer gate (Fred, 2026-12-24): developer scope — the Muse Code
backend-update lane — opens only when the active local profile name is
exactly ``Wizard`` AND its canonical role is ``wizard``. A Wizard-role
profile with any other name does not open the gate. Accounts are tied to
this device/installation, local only; see docs/THEME-PACKS-AND-ACCOUNTS.md.
"""
from __future__ import annotations

from app.core.execution_context import ExecutionContext
from app.services.human_roles import canonical_role

DEVELOPER_GATE_NAME = "Wizard"
# Kept for import compatibility; role alone no longer grants developer scope.
DEVELOPER_ROLES = {"wizard"}
GUEST_ROLES = {"guest", "ghost", ""}


def active_identity() -> dict:
    from app.services.identity import get_full_identity

    return get_full_identity() or {}


def active_profile(identity: dict | None = None) -> tuple[str, str]:
    """Return the server-resolved (profile_id, role) for this request."""
    identity = identity if identity is not None else active_identity()
    profile = identity.get("active_profile") or {}
    owner = str(identity.get("active_profile_id") or "default")
    role = str(profile.get("role") or "").lower()
    return owner, role


def active_profile_name(identity: dict | None = None) -> str:
    identity = identity if identity is not None else active_identity()
    profile = identity.get("active_profile") or {}
    return str(profile.get("name") or "")


def developer_gate_open(name: object, role: object) -> bool:
    """True only for profile name exactly ``Wizard`` + canonical wizard role."""
    return str(name or "") == DEVELOPER_GATE_NAME and canonical_role(role)[0] == "wizard"


def scope_for_role(role: str, name: str | None = None) -> str:
    """Developer scope requires the gate; role alone never grants it."""
    return "developer" if developer_gate_open(name, role) else "user"


def is_guest_role(role: str) -> bool:
    """Guest/Ghost/unknown/empty: refused mutating execution, never a grant."""
    raw = str(role or "").strip().casefold()
    if raw in GUEST_ROLES:
        return True
    _canonical, needs_attention, _reason = canonical_role(raw)
    return needs_attention


def build_context(
    *,
    lane: str,
    surface: str,
    owner: str | None = None,
    role: str | None = None,
    name: str | None = None,
) -> ExecutionContext:
    """Build the context for a run; unresolved values come from server identity."""
    if owner is None or role is None or name is None:
        identity = active_identity()
        resolved_owner, resolved_role = active_profile(identity)
        owner = resolved_owner if owner is None else owner
        role = resolved_role if role is None else role
        name = active_profile_name(identity) if name is None else name
    scope = scope_for_role(role, name)
    return ExecutionContext(
        task_id=f"{surface}:{owner}",
        scope=scope,
        lane=lane,
        network_policy="local_only",
        provider_eligibility=(
            ["ollama"] if scope == "user" else ["ollama", "openrouter"]
        ),
        metadata={"profile": owner, "role": role, "name": name, "surface": surface},
    )
