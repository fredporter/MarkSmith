"""Durable System notifications for archive-sync state changes.

Notifications are deduplicated by (profile, workflow, episode). An episode
opens on the first failure/block and stays open across retries until recovery
is *verified* (a succeeded run for the same workflow, or an explicit resolve
carrying verified-recovery evidence). Acknowledge and resolve are distinct:
acknowledging never resolves. Deep links are allowlisted internal routes;
anything else falls back to the System pageroute rather than navigating
somewhere unreviewed during a background run. Notification text never carries
payloads or secrets — only ids, status and reason codes.
"""
from __future__ import annotations

import hashlib
import json
import logging
import os
import threading
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Callable

log = logging.getLogger("ucore.system_notifications")

SCHEMA = "ucore.system.notifications/1"
SYSTEM_ROUTE = "/system"
_LOCK = threading.Lock()

# Internal destinations a notification may deep-link to. Query strings are
# stripped before matching; the stored link is the matched route plus the
# original query only when it decodes to an allowlisted run/policy id.
ALLOWED_LINK_PREFIXES = (
    "/system",
    "/api/archive-sync/runs/",
    "/api/archive-sync/policies/",
    "/api/system/health",
    "/vault",
    "/binder",
)
_OPEN_STATUSES = {"failed", "blocked", "revoked", "paused", "timed_out", "error", "degraded"}


def _iso(seconds: float) -> str:
    return datetime.fromtimestamp(seconds, tz=UTC).isoformat()


def allowlisted_link(candidate: str) -> str:
    """Return the candidate when internal+allowlisted, else the System page."""
    text = str(candidate or "").strip()
    if not text or "://" in text or text.startswith(("//", "javascript:", "data:")):
        return SYSTEM_ROUTE
    path = text.split("?", 1)[0].split("#", 1)[0]
    if any(path == prefix or path.startswith(prefix) for prefix in ALLOWED_LINK_PREFIXES):
        return text
    return SYSTEM_ROUTE


class SystemNotificationStore:
    """Atomic JSON store keyed by dedup episode; survives restart."""

    def __init__(self, path: Path | str | None = None, *, clock: Callable[[], float] | None = None) -> None:
        if path is None:
            from app.core.settings import settings
            path = Path(settings.udos_home) / "runtime" / "system" / "notifications.json"
        self.path = Path(path).expanduser()
        self._clock = clock

    def _moment(self, override: float | None = None) -> float:
        if override is not None:
            return float(override)
        return float(self._clock()) if self._clock is not None else datetime.now(UTC).timestamp()

    def episode_key(self, profile: str, workflow: str, reason: str = "") -> str:
        raw = f"{profile}|{workflow}|{reason}".encode()
        return hashlib.sha256(raw).hexdigest()[:16]

    def _load(self) -> dict[str, Any]:
        if not self.path.is_file():
            return {"schema": SCHEMA, "version": 1, "notifications": {}}
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise ValueError(f"notifications store unreadable: {exc}") from exc
        if not isinstance(data, dict) or data.get("schema") != SCHEMA or not isinstance(data.get("notifications"), dict):
            raise ValueError("notifications store malformed")
        return data

    def _save(self, data: dict[str, Any]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temp = self.path.with_name(f".{self.path.name}.{os.getpid()}.tmp")
        temp.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        os.replace(temp, self.path)

    def notify_event(self, event: dict[str, Any], *, now: float | None = None) -> dict[str, Any] | None:
        """Upsert the notification for one archive-sync event; None for heartbeats."""
        kind = str(event.get("kind") or "")
        status = str(event.get("status") or "")
        profile = str(event.get("profile") or "")
        workflow = str(event.get("workflow") or "")
        if not profile or not workflow:
            return None
        moment = self._moment(now)
        reason = str(event.get("reason") or "")
        link = allowlisted_link(str(event.get("deep_link") or ""))
        if status == "succeeded":
            return self.resolve_verified(profile, workflow, evidence={"run_id": event.get("run_id"), "status": status}, now=moment)
        if status not in _OPEN_STATUSES and kind not in {"archive_sync.failed", "archive_sync.blocked"}:
            return None
        key = self.episode_key(profile, workflow, reason)
        with _LOCK:
            data = self._load()
            existing = data["notifications"].get(key)
            if existing and existing.get("state") == "resolved":
                # A new failure after verified recovery opens a fresh episode.
                existing = None
            now_iso = _iso(moment)
            if existing is None:
                record = {
                    "id": key, "profile": profile, "workflow": workflow, "reason": reason,
                    "title": f"Archive sync {status}: {workflow}",
                    "body": f"Run {event.get('run_id') or ''} ended {status}" + (f" ({reason})" if reason else "") + ".",
                    "state": "open", "acknowledged": False, "attempts": 1,
                    "last_attempt": now_iso, "last_run": str(event.get("run_id") or ""),
                    "next_attempt_at": str(event.get("next_attempt_at") or ""),
                    "deep_link": link, "created_at": now_iso, "updated_at": now_iso,
                    "resolved_at": "", "resolution": {},
                }
            else:
                record = dict(existing)
                record["attempts"] = int(existing.get("attempts") or 0) + 1
                record["last_attempt"] = now_iso
                record["updated_at"] = now_iso
                record["last_run"] = str(event.get("run_id") or existing.get("last_run") or "")
                record["next_attempt_at"] = str(event.get("next_attempt_at") or record.get("next_attempt_at") or "")
                record["deep_link"] = link
                record["state"] = "open" if record.get("state") != "acknowledged" else "acknowledged"
            data["notifications"][key] = record
            self._save(data)
            return record

    def acknowledge(self, notification_id: str, *, profile: str | None = None, now: float | None = None) -> dict[str, Any] | None:
        """Acknowledge is not resolve: the episode stays actionable."""
        moment = self._moment(now)
        with _LOCK:
            data = self._load()
            record = data["notifications"].get(notification_id)
            if record is None or (profile is not None and record.get("profile") != profile):
                return None
            if record.get("state") != "resolved":
                record["state"] = "acknowledged"
                record["acknowledged"] = True
                record["updated_at"] = _iso(moment)
            data["notifications"][notification_id] = record
            self._save(data)
            return record

    def resolve_verified(self, profile: str, workflow: str, *, evidence: dict[str, Any] | None = None,
                         now: float | None = None) -> dict[str, Any] | None:
        """Resolve every open episode for this workflow with verified evidence."""
        moment = self._moment(now)
        resolved: dict[str, Any] | None = None
        with _LOCK:
            data = self._load()
            for key, record in data["notifications"].items():
                if record.get("profile") != profile or record.get("workflow") != workflow:
                    continue
                if record.get("state") == "resolved":
                    continue
                record = dict(record)
                record["state"] = "resolved"
                record["resolved_at"] = _iso(moment)
                record["updated_at"] = _iso(moment)
                record["resolution"] = dict(evidence or {})
                data["notifications"][key] = record
                resolved = record
            self._save(data)
            return resolved

    def list(self, *, profile: str | None = None, state: str | None = None, limit: int = 50) -> list[dict[str, Any]]:
        records = list(self._load()["notifications"].values())
        if profile is not None:
            records = [r for r in records if r.get("profile") == profile]
        if state is not None:
            records = [r for r in records if r.get("state") == state]
        records.sort(key=lambda r: (str(r.get("updated_at") or ""), str(r.get("id") or "")), reverse=True)
        return records[: max(1, min(int(limit), 200))]

    def get(self, notification_id: str, *, profile: str | None = None) -> dict[str, Any] | None:
        record = self._load()["notifications"].get(notification_id)
        if record is None or (profile is not None and record.get("profile") != profile):
            return None
        return record

    def resolve_deep_link(self, notification_id: str, *, profile: str | None = None,
                          run_exists: Callable[[str], bool] | None = None) -> str:
        """Profile-scoped deep link with expired-target fallback (AV-03).

        Returns the stored allowlisted link only when its target still
        exists for this profile; a run/policy link whose target expired
        (or is owned by another profile) falls back to the System page
        instead of navigating to a dead or foreign route.
        """
        record = self.get(notification_id, profile=profile)
        if record is None:
            return SYSTEM_ROUTE
        link = allowlisted_link(str(record.get("deep_link") or ""))
        if link == SYSTEM_ROUTE or run_exists is None:
            return link
        for prefix in ("/api/archive-sync/runs/", "/api/archive-sync/policies/"):
            if link.startswith(prefix):
                target = link[len(prefix):].split("?", 1)[0].split("/", 1)[0]
                return link if target and run_exists(target) else SYSTEM_ROUTE
        return link
