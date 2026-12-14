"""Snackbar sync coordination over the existing scoped connection engine.

No extra scheduler, process, environment or state store. Health remains in the
profile-owned connection store; the existing Snackbar maintenance loop owns polls.
"""

from app.services.connections.engine import SyncEngine


async def sync_connection(profile, connection_id, *, manual=False, store=None, mission_id=None, binder_id=None):
    """Run one profile-owned connection through the shared engine.

    ``mission_id`` is explicit-only (F10/A07): forwarded to the engine's
    per-run record when a caller names it; scheduled intake passes none.
    """
    engine = SyncEngine(store)
    connection = engine.store.connection(profile, connection_id)
    if connection and connection["provider"] == "google" and not manual:
        return {"state": "manual_only"}
    return await engine.sync(
        profile, connection_id, manual=manual, mission_id=mission_id,
        **({"binder_id": binder_id} if binder_id is not None else {})
    )
