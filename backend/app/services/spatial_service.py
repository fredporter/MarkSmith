"""Spatial Service — NFC marker resolution, waypoint tracking, and peer handshake.

Fulfills LOCAL_FIRST_LIBRARY_DELIVERY specifications for offline spatial awareness:
- MarkerEnvelope { version, marker_id }
- TapObservation { event_id, marker_payload, observed_at, simulated_position? }
- TapReceipt { event_id, outcome, waypoint_ref?, authorised_resource_refs? }
- PeerHandshake { challenge, response, nonce, peer_id, audience, expiry }
- Replay-safe receipt store keyed by profile_id + event_id
"""
from __future__ import annotations

import hashlib
import hmac
import json
import logging
import secrets
import sqlite3
import time
from contextlib import closing
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from app.core.settings import settings

log = logging.getLogger("ucore.spatial_service")

class SpatialService:
    """Fixture-backed spatial lookup and durable tap receipts."""

    def __init__(
        self,
        fixture_path: Path | None = None,
        receipt_path: Path | None = None,
        *,
        catalogue_db_path: Path | None = None,
    ) -> None:
        self.fixture_path = fixture_path or settings.shared_vault_root / "fixtures" / "fixture.json"
        self.receipt_path = receipt_path or settings.udos_home / "data" / "spatial_taps.sqlite3"
        # Reference catalogue used for the tap → library join (plan S3).
        # None means the settings-resolved default catalogue.
        self.catalogue_db_path = catalogue_db_path
        # Issued challenges stay in-memory (60 s TTL, single service) — the
        # plan accepts this; consumed nonces and revocations are durable
        # in the receipts SQLite below so a restart cannot replay them.
        self._issued_challenges: dict[str, tuple[str, str, float]] = {}

    def load_fixture(self) -> dict[str, Any]:
        if not self.fixture_path.is_file():
            return {}
        try:
            data = json.loads(self.fixture_path.read_text(encoding="utf-8"))
            return data if isinstance(data, dict) else {}
        except Exception as exc:
            log.warning("Could not read spatial fixture: %s", exc)
            return {}

    def resolve_tap(
        self,
        profile_id: str,
        event_id: str,
        marker_payload: dict[str, Any],
        simulated_position: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Process a simulated NFC tap observation idempotently."""
        fixture = self.load_fixture()
        tap = fixture.get("tap", {})
        waypoint = fixture.get("fictional_place", {})
        binder = fixture.get("binder", {})
        denied = {
            "event_id": event_id,
            "outcome": "unauthorised",
            "waypoint_ref": None,
            "authorised_resource_refs": None,
        }
        if (
            not all(isinstance(record, dict) for record in (tap, waypoint, binder))
            or not profile_id or profile_id in {"anonymous", "signed-out"}
            or not self._visible(fixture, profile_id)
            or not self._visible(waypoint, profile_id, inherit=fixture)
            or tap.get("marker_envelope") != marker_payload
            or not tap.get("waypoint_ref")
            or tap["waypoint_ref"] != waypoint.get("waypoint_ref")
        ):
            return denied

        # Authorised resources (plan S3): prefer the reference catalogue —
        # entries linked to this waypoint within the caller's entitlement —
        # and fall back to the fixture-declared Binder URN so the
        # fixture-only simulator keeps working without a catalogue.
        binder_id = binder.get("binder_id")
        binder_ref = f"urn:uds:fixture:generic:{binder_id}" if isinstance(binder_id, str) and binder_id else None
        declared_refs = tap.get("authorised_resources")
        fixture_resources = (
            [binder_ref] if binder_ref and isinstance(declared_refs, list) and binder_ref in declared_refs
            and self._visible(binder, profile_id, inherit=fixture) else []
        )
        resources = self._catalogue_resources(tap["waypoint_ref"], profile_id) or fixture_resources

        processed_at = datetime.now(UTC).isoformat()
        self.receipt_path.parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(self.receipt_path)) as db, db:
            db.execute("""
                CREATE TABLE IF NOT EXISTS tap_receipts (
                    profile TEXT NOT NULL, event TEXT NOT NULL, marker TEXT NOT NULL,
                    processed_at TEXT NOT NULL, PRIMARY KEY (profile, event)
                )
            """)
            marker = marker_payload["marker_id"]
            result = db.execute(
                "INSERT OR IGNORE INTO tap_receipts VALUES (?, ?, ?, ?)",
                (profile_id, event_id, marker, processed_at),
            )
            replayed = result.rowcount == 0
            if replayed:
                prior_marker, processed_at = db.execute(
                    "SELECT marker, processed_at FROM tap_receipts WHERE profile = ? AND event = ?",
                    (profile_id, event_id),
                ).fetchone()
                if prior_marker != marker:
                    return denied

        # Spool evidence (plan S3/Q6): exactly one entry per first-accepted
        # tap; denied taps and replays are never spooled. The receipt token
        # is deterministic so ``read_spool(search=...)`` finds the tap.
        receipt_token: str | None = None
        if not replayed:
            receipt_token = "tap-receipt-" + hashlib.sha256(
                f"{profile_id}:{event_id}".encode("utf-8")
            ).hexdigest()[:16]
            try:
                from app.services.spool_writer import write_spool

                write_spool(
                    level="INFO",
                    module="spatial",
                    message=(
                        f"Accepted simulated tap for waypoint {tap['waypoint_ref']} "
                        f"({receipt_token})"
                    ),
                    tags=["spatial", "tap", receipt_token],
                )
            except Exception as exc:  # noqa: BLE001 - Spool is evidence, not the decision
                log.warning("Could not spool spatial tap %s: %s", event_id, exc)

        result = {
            "event_id": event_id,
            "outcome": "success",
            "waypoint_ref": tap["waypoint_ref"],
            "authorised_resource_refs": resources,
            "claimed_position": simulated_position,
            "registered_position": waypoint.get("coordinates"),
            "processed_at": processed_at,
            "replayed": replayed,
        }
        if receipt_token:
            result["spool_receipt"] = receipt_token
        return result

    def _catalogue_resources(self, waypoint_ref: str, profile_id: str) -> list[str]:
        """Catalogue references linked to a waypoint, within entitlement.

        Fail-closed (plan S3): any catalogue error yields no resources —
        the caller then falls back to fixture visibility, never wider.
        """
        try:
            from app.services import reference_catalogue

            rows = reference_catalogue.search_references(
                "",
                db_path=self.catalogue_db_path,
                scopes=(f"profile:{profile_id}", "public", "user"),
                waypoint=waypoint_ref,
                limit=50,
            )
            return sorted({row["reference_id"] for row in rows if row.get("reference_id")})
        except Exception as exc:  # noqa: BLE001 - catalogue absence must not widen access
            log.debug("Spatial catalogue join unavailable: %s", exc)
            return []

    @staticmethod
    def _visible(record: dict[str, Any], profile_id: str, *, inherit: dict | None = None) -> bool:
        parent = inherit or {}
        visibility = record.get("visibility", parent.get("visibility"))
        owner = record.get("owner_profile_id", parent.get("owner_profile_id"))
        return visibility == "public" or (visibility == "private" and owner == profile_id)

    # ── Peer Handshake ──────────────────────────────────────────────────

    # ── durable handshake state (plan S3) ─────────────────────────────
    # Consumed nonces and revoked peers live in the receipts SQLite next to
    # the tap receipts, so a restart cannot replay a nonce or resurrect a
    # revoked peer. Issued challenges stay in-memory (60 s TTL).

    def _handshake_db(self) -> sqlite3.Connection:
        self.receipt_path.parent.mkdir(parents=True, exist_ok=True)
        db = sqlite3.connect(self.receipt_path)
        db.execute(
            "CREATE TABLE IF NOT EXISTS consumed_nonces "
            "(nonce TEXT PRIMARY KEY, expiry REAL NOT NULL)"
        )
        db.execute(
            "CREATE TABLE IF NOT EXISTS revoked_peers (peer_id TEXT PRIMARY KEY)"
        )
        return db

    def _is_revoked(self, peer_id: str) -> bool:
        with closing(self._handshake_db()) as db:
            row = db.execute(
                "SELECT 1 FROM revoked_peers WHERE peer_id = ?", (peer_id,)
            ).fetchone()
        return row is not None

    def _is_consumed(self, nonce: str) -> bool:
        with closing(self._handshake_db()) as db:
            row = db.execute(
                "SELECT expiry FROM consumed_nonces WHERE nonce = ?", (nonce,)
            ).fetchone()
            if row is None:
                return False
            if row[0] < time.time():
                # Expired consumed nonces are pruned lazily; an expired
                # response is denied on expiry grounds before this check.
                db.execute("DELETE FROM consumed_nonces WHERE nonce = ?", (nonce,))
                db.commit()
                return False
        return True

    def _consume_nonce(self, nonce: str, expiry: float) -> None:
        with closing(self._handshake_db()) as db, db:
            db.execute(
                "INSERT OR IGNORE INTO consumed_nonces VALUES (?, ?)", (nonce, expiry)
            )

    def generate_handshake_challenge(self, peer_id: str, audience: str = "ucore-spatial-service") -> dict[str, Any]:
        """Generate a fresh nonced challenge with 60s TTL."""
        now = time.time()
        self._issued_challenges = {
            token: issued for token, issued in self._issued_challenges.items() if issued[2] >= now
        }
        nonce = secrets.token_hex(16)
        expiry = now + 60.0
        self._issued_challenges[nonce] = (peer_id, audience, expiry)
        return {
            "peer_id": peer_id,
            "audience": audience,
            "nonce": nonce,
            "expiry": expiry,
            "protocol_version": "1.0",
        }

    def verify_handshake_response(
        self,
        peer_id: str,
        audience: str,
        nonce: str,
        expiry: float,
        signature: str,
        protocol_version: str = "1.0",
    ) -> dict[str, Any]:
        """Verify peer response challenge, single-use nonce, audience, expiry, and revocation."""
        if self._is_revoked(peer_id):
            return {"outcome": "denied", "reason": "peer_revoked"}

        if time.time() > expiry:
            return {"outcome": "denied", "reason": "expired"}

        if self._is_consumed(nonce):
            return {"outcome": "denied", "reason": "nonce_replayed"}

        fixture = self.load_fixture()
        peer_cfg = fixture.get("peer_handshake", {})
        if not isinstance(peer_cfg, dict):
            return {"outcome": "denied", "reason": "unsupported_peer"}
        expected_peer = peer_cfg.get("test_peer_id")
        expected_audience = peer_cfg.get("audience", "ucore-spatial-service")
        secret = peer_cfg.get("pre_enrolled_secret")

        if peer_id != expected_peer or audience != expected_audience:
            return {"outcome": "denied", "reason": "wrong_audience_or_peer"}

        if not isinstance(secret, str) or not secret or protocol_version != peer_cfg.get("protocol_version", "1.0"):
            return {"outcome": "denied", "reason": "unsupported_peer"}

        if self._issued_challenges.get(nonce) != (peer_id, audience, expiry):
            return {"outcome": "denied", "reason": "unknown_challenge"}

        # Expected signature: HMAC-SHA256(secret, f"{protocol_version}:{peer_id}:{audience}:{nonce}:{int(expiry)}")
        expected_msg = f"{protocol_version}:{peer_id}:{audience}:{nonce}:{int(expiry)}".encode("utf-8")
        expected_sig = hmac.new(secret.encode("utf-8"), expected_msg, hashlib.sha256).hexdigest()

        if not hmac.compare_digest(signature, expected_sig):
            return {"outcome": "denied", "reason": "invalid_signature"}

        # Consume nonce durably so replay after restart is still denied.
        del self._issued_challenges[nonce]
        self._consume_nonce(nonce, expiry)

        return {
            "outcome": "accepted",
            "peer_id": peer_id,
            "audience": audience,
            "nonce": nonce,
        }

    def revoke_peer(self, peer_id: str) -> None:
        with closing(self._handshake_db()) as db, db:
            db.execute("INSERT OR IGNORE INTO revoked_peers VALUES (?)", (peer_id,))


_spatial_service: SpatialService | None = None


def get_spatial_service() -> SpatialService:
    global _spatial_service
    if _spatial_service is None:
        _spatial_service = SpatialService()
    return _spatial_service
