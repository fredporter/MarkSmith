"""Governed recurring archive sync — AV-04 policy, run and checkpoint engine.

A policy is a reviewed grant naming owner/profile, local source tree, mode
(``sync`` or ``sync_archive``), destination grant and retry bounds. Runs are
durable records: the maintenance scheduler / TimingStore may wake a policy
many times, and overlapping wakes admit exactly one run.

* ``sync`` reconciles by stable id and never commits history; ``sync_archive``
  also captures exact bytes into Vault history (AV-01) and, when a remote is
  injected, requires remote readback matching the source digest.
* Storage admission (``storage_admission``) is applied at admission and at
  every item checkpoint. Pause/revocation are re-read per item.
* Transient remote failures retry with bounded exponential backoff and resume
  from the durable checkpoint (same policy, ``resumed_from`` run id, completed
  items are not re-captured). Conflicts and pending local git changes are
  preserved as outcomes, never overwritten.
* Cleanup is never part of a sync run. ``space_recovery`` is separate.

No network/provider work happens here: ``remote`` is an injected callable the
local runner / Actions adapters plug into. Spec:
docs/plans/VAULT_PRESERVATION_AND_SYNC_SPRINT_2026-11-29.md (AV-04).
"""
from __future__ import annotations

import hashlib
import json
import logging
import os
import subprocess
import threading
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Callable

log = logging.getLogger("ucore.archive_sync")

POLICY_SCHEMA = "ucore.archive.policy/1"
RUN_SCHEMA = "ucore.archive.run/1"
STORE_SCHEMA = "ucore.archive.store/1"
MODE_SYNC = "sync"
MODE_SYNC_ARCHIVE = "sync_archive"
MODES = frozenset({MODE_SYNC, MODE_SYNC_ARCHIVE})
POLICY_ACTIVE, POLICY_PAUSED, POLICY_REVOKED = "active", "paused", "revoked"
POLICY_STATES = frozenset({POLICY_ACTIVE, POLICY_PAUSED, POLICY_REVOKED})
RUN_RUNNING, RUN_SUCCEEDED, RUN_FAILED = "running", "succeeded", "failed"
RUN_BLOCKED, RUN_PAUSED, RUN_REVOKED, RUN_SUPERSEDED = "blocked", "paused", "revoked", "superseded"
MAX_ATTEMPTS = 5
BACKOFF_BASE_SECONDS, BACKOFF_CAP_SECONDS = 30.0, 3600.0
_LOCK = threading.Lock()


class ArchiveSyncError(ValueError):
    """A policy, run or store record is malformed or unsafe."""


def _iso(seconds: float) -> str:
    return datetime.fromtimestamp(seconds, tz=UTC).isoformat()


def _moment(clock: Callable[[], float] | None, override: float | None = None) -> float:
    if override is not None:
        return float(override)
    return float(clock()) if clock is not None else datetime.now(UTC).timestamp()


def backoff_seconds(attempt: int, *, base: float = BACKOFF_BASE_SECONDS, cap: float = BACKOFF_CAP_SECONDS) -> float:
    return min(float(cap), float(base) * (2.0 ** max(0, int(attempt) - 1)))


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _atomic_write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    temp.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    os.replace(temp, path)


def _read_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ArchiveSyncError(f"unreadable record {path}: {exc}") from exc
    if not isinstance(value, dict):
        raise ArchiveSyncError(f"record is not an object: {path}")
    return value


def _ts(raw: Any) -> float:
    try:
        return datetime.fromisoformat(str(raw)).timestamp() if raw else 0.0
    except ValueError:
        return 0.0


@dataclass(frozen=True)
class SyncPolicy:
    policy_id: str
    owner: str
    mode: str
    source_root: str
    destination: str = ""
    grant_id: str = ""
    schedule_id: str = ""
    state: str = POLICY_ACTIVE
    max_attempts: int = 3
    created_at: float = 0.0

    def __post_init__(self) -> None:
        if not self.policy_id or not self.policy_id.replace("-", "").replace("_", "").isalnum():
            raise ArchiveSyncError("policy_id must be a short stable identifier")
        if not self.owner:
            raise ArchiveSyncError("policy owner (profile) is required")
        if self.mode not in MODES:
            raise ArchiveSyncError(f"mode must be one of {sorted(MODES)}")
        if self.state not in POLICY_STATES:
            raise ArchiveSyncError(f"state must be one of {sorted(POLICY_STATES)}")
        if not (1 <= int(self.max_attempts) <= MAX_ATTEMPTS):
            raise ArchiveSyncError(f"max_attempts must be between 1 and {MAX_ATTEMPTS}")
        if self.mode == MODE_SYNC_ARCHIVE and not self.destination:
            raise ArchiveSyncError("sync_archive requires a destination grant")

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema": POLICY_SCHEMA, "policy_id": self.policy_id, "owner": self.owner,
            "mode": self.mode, "source_root": self.source_root, "destination": self.destination,
            "grant_id": self.grant_id, "schedule_id": self.schedule_id, "state": self.state,
            "max_attempts": int(self.max_attempts),
            "created_at": _iso(self.created_at) if self.created_at else "",
        }

    @classmethod
    def from_dict(cls, value: dict[str, Any]) -> "SyncPolicy":
        if value.get("schema") != POLICY_SCHEMA:
            raise ArchiveSyncError("policy schema mismatch")
        return cls(
            policy_id=str(value.get("policy_id") or ""), owner=str(value.get("owner") or ""),
            mode=str(value.get("mode") or ""), source_root=str(value.get("source_root") or ""),
            destination=str(value.get("destination") or ""), grant_id=str(value.get("grant_id") or ""),
            schedule_id=str(value.get("schedule_id") or ""),
            state=str(value.get("state") or POLICY_ACTIVE),
            max_attempts=int(value.get("max_attempts") or 3), created_at=_ts(value.get("created_at")),
        )

    def with_state(self, state: str) -> "SyncPolicy":
        return SyncPolicy(
            policy_id=self.policy_id, owner=self.owner, mode=self.mode,
            source_root=self.source_root, destination=self.destination,
            grant_id=self.grant_id, schedule_id=self.schedule_id, state=state,
            max_attempts=self.max_attempts, created_at=self.created_at,
        )


@dataclass
class SyncRun:
    run_id: str
    policy_id: str
    owner: str
    mode: str
    status: str = RUN_RUNNING
    attempt: int = 1
    trigger: str = "manual"
    checkpoint: dict[str, Any] = field(default_factory=dict)
    outcomes: list[dict[str, Any]] = field(default_factory=list)
    byte_accounting: dict[str, int] = field(default_factory=dict)
    reason: str = ""
    next_attempt_at: str = ""
    resumed_from: str = ""
    created_at: float = 0.0
    updated_at: float = 0.0

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema": RUN_SCHEMA, "run_id": self.run_id, "policy_id": self.policy_id,
            "owner": self.owner, "mode": self.mode, "status": self.status,
            "attempt": self.attempt, "trigger": self.trigger,
            "checkpoint": dict(self.checkpoint), "outcomes": list(self.outcomes),
            "byte_accounting": dict(self.byte_accounting), "reason": self.reason,
            "next_attempt_at": self.next_attempt_at, "resumed_from": self.resumed_from,
            "created_at": _iso(self.created_at) if self.created_at else "",
            "updated_at": _iso(self.updated_at) if self.updated_at else "",
        }

    @classmethod
    def from_dict(cls, value: dict[str, Any]) -> "SyncRun":
        if value.get("schema") != RUN_SCHEMA:
            raise ArchiveSyncError("run schema mismatch")
        return cls(
            run_id=str(value.get("run_id") or ""), policy_id=str(value.get("policy_id") or ""),
            owner=str(value.get("owner") or ""), mode=str(value.get("mode") or ""),
            status=str(value.get("status") or RUN_RUNNING), attempt=int(value.get("attempt") or 1),
            trigger=str(value.get("trigger") or "manual"),
            checkpoint=dict(value.get("checkpoint") or {}), outcomes=list(value.get("outcomes") or []),
            byte_accounting={k: int(v) for k, v in dict(value.get("byte_accounting") or {}).items()},
            reason=str(value.get("reason") or ""), next_attempt_at=str(value.get("next_attempt_at") or ""),
            resumed_from=str(value.get("resumed_from") or ""),
            created_at=_ts(value.get("created_at")), updated_at=_ts(value.get("updated_at")),
        )


class ArchiveSyncStore:
    """One JSON document per deployment under UDOS_HOME; atomic writes, profile-scoped reads."""

    def __init__(self, path: Path | str | None = None, *, clock: Callable[[], float] | None = None) -> None:
        if path is None:
            from app.core.settings import settings
            path = Path(settings.udos_home) / "runtime" / "archive-sync" / "policies.json"
        self.path = Path(path).expanduser()
        self._clock = clock

    def _load(self) -> dict[str, Any]:
        if not self.path.is_file():
            return {"schema": STORE_SCHEMA, "version": 1, "policies": {}, "runs": {}}
        data = _read_json(self.path)
        if data.get("schema") != STORE_SCHEMA:
            raise ArchiveSyncError("archive sync store schema mismatch")
        if not isinstance(data.get("policies"), dict) or not isinstance(data.get("runs"), dict):
            raise ArchiveSyncError("archive sync store is malformed")
        return data

    def _save(self, data: dict[str, Any]) -> None:
        _atomic_write_json(self.path, data)

    def put_policy(self, policy: SyncPolicy) -> SyncPolicy:
        with _LOCK:
            data = self._load()
            data["policies"][policy.policy_id] = policy.to_dict()
            self._save(data)
        return policy

    def get_policy(self, policy_id: str, *, owner: str | None = None) -> SyncPolicy | None:
        raw = self._load()["policies"].get(policy_id)
        if not raw:
            return None
        policy = SyncPolicy.from_dict(raw)
        return None if owner is not None and policy.owner != owner else policy

    def list_policies(self, *, owner: str | None = None) -> list[SyncPolicy]:
        policies = [SyncPolicy.from_dict(raw) for raw in self._load()["policies"].values()]
        if owner is not None:
            policies = [item for item in policies if item.owner == owner]
        return sorted(policies, key=lambda item: item.policy_id)

    def set_policy_state(self, policy_id: str, state: str, *, owner: str | None = None) -> SyncPolicy:
        policy = self.get_policy(policy_id, owner=owner)
        if policy is None:
            raise ArchiveSyncError(f"policy not found: {policy_id}")
        return self.put_policy(policy.with_state(state))

    def pause(self, policy_id: str, *, owner: str | None = None) -> SyncPolicy:
        return self.set_policy_state(policy_id, POLICY_PAUSED, owner=owner)

    def resume_policy(self, policy_id: str, *, owner: str | None = None) -> SyncPolicy:
        return self.set_policy_state(policy_id, POLICY_ACTIVE, owner=owner)

    def revoke(self, policy_id: str, *, owner: str | None = None) -> SyncPolicy:
        return self.set_policy_state(policy_id, POLICY_REVOKED, owner=owner)

    def put_run(self, run: SyncRun) -> SyncRun:
        with _LOCK:
            data = self._load()
            data["runs"][run.run_id] = run.to_dict()
            self._save(data)
        return run

    def get_run(self, run_id: str, *, owner: str | None = None) -> SyncRun | None:
        raw = self._load()["runs"].get(run_id)
        if not raw:
            return None
        run = SyncRun.from_dict(raw)
        return None if owner is not None and run.owner != owner else run

    def list_runs(self, *, policy_id: str | None = None, owner: str | None = None) -> list[SyncRun]:
        runs = [SyncRun.from_dict(raw) for raw in self._load()["runs"].values()]
        if policy_id is not None:
            runs = [item for item in runs if item.policy_id == policy_id]
        if owner is not None:
            runs = [item for item in runs if item.owner == owner]
        return sorted(runs, key=lambda item: (item.created_at, item.run_id))

    def running_run(self, policy_id: str) -> SyncRun | None:
        for run in self.list_runs(policy_id=policy_id):
            if run.status == RUN_RUNNING:
                return run
        return None

    def due_retry(self, policy: SyncPolicy, *, now: float | None = None) -> SyncRun | None:
        moment = _moment(self._clock, now)
        candidates = [
            run for run in self.list_runs(policy_id=policy.policy_id)
            if run.status in {RUN_FAILED, RUN_PAUSED} and run.attempt < policy.max_attempts
        ]
        if not candidates:
            return None
        latest = candidates[-1]
        if latest.next_attempt_at and moment < _ts(latest.next_attempt_at):
            return None
        return latest


def inventory_tree(root: Path) -> list[dict[str, Any]]:
    """Stable, symlink-free inventory: relative path, sha256, size."""
    root = Path(root).expanduser()
    if root.is_symlink() or not root.exists():
        raise ArchiveSyncError(f"source is missing or a symlink: {root}")
    if root.is_file():
        data = root.read_bytes()
        return [{"path": root.name, "sha256": _sha256(data), "size": len(data)}]
    items: list[dict[str, Any]] = []
    for current_root, dirs, files in os.walk(root, followlinks=False):
        current = Path(current_root)
        if ".git" in dirs:
            dirs.remove(".git")
        for name in list(dirs):
            if (current / name).is_symlink():
                raise ArchiveSyncError(f"symlink in source: {current / name}")
        for name in sorted(files):
            path = current / name
            if path.is_symlink():
                raise ArchiveSyncError(f"symlink in source: {path}")
            data = path.read_bytes()
            items.append({"path": path.relative_to(root).as_posix(), "sha256": _sha256(data), "size": len(data)})
    return sorted(items, key=lambda item: item["path"])


def git_head(repo: Path) -> str:
    """Current git commit of a vault repo, or '' when not a repository."""
    repo = Path(repo).expanduser()
    if not (repo / ".git").exists():
        return ""
    result = subprocess.run(
        ["git", "-C", str(repo), "rev-parse", "HEAD"],
        capture_output=True, text=True, check=False,
    )
    return result.stdout.strip() if result.returncode == 0 else ""


def git_dirty_paths(repo: Path) -> list[str]:
    """Tracked paths with staged/unstaged changes; [] for a clean or non-git tree."""
    repo = Path(repo).expanduser()
    if not (repo / ".git").exists():
        return []
    result = subprocess.run(
        ["git", "-C", str(repo), "status", "--porcelain", "--untracked-files=no"],
        capture_output=True, text=True, check=False,
    )
    if result.returncode != 0:
        return []
    paths: list[str] = []
    for line in result.stdout.splitlines():
        if len(line) > 3:
            paths.append(line[3:].strip())
    return sorted(paths)


RemoteFn = Callable[[str, dict[str, Any], bytes], dict[str, Any]]


class ArchiveSyncEngine:
    """Executes one policy run at a time; overlapping wakes are superseded."""

    def __init__(self, store: ArchiveSyncStore, *, history_store: Any = None, admission: Any = None,
                 remote: RemoteFn | None = None, clock: Callable[[], float] | None = None,
                 notify: Callable[[dict[str, Any]], None] | None = None) -> None:
        self.store = store
        self._history_store = history_store
        self._admission = admission
        self._remote = remote
        self._clock = clock
        self._notify = notify
        self._active: set[str] = set()

    def _check_admission(self, policy: SyncPolicy, projected: int, purpose: str) -> tuple[bool, str]:
        if self._admission is None:
            return True, ""
        try:
            decision = self._admission.admit(
                target=policy.source_root, projected_peak_bytes=max(0, int(projected)),
                staging_bytes=max(0, int(projected)), purpose=purpose)
        except Exception as exc:  # noqa: BLE001 - admission errors block, never guess
            return False, f"admission_error:{exc}"
        if not decision.allowed:
            return False, str(decision.binding_constraint or "storage_blocked")
        for reservation in getattr(decision, "reservations", []) or []:
            try:
                self._admission.release(reservation.id)
            except Exception:  # noqa: BLE001
                pass
        return True, ""

    def _emit(self, run: SyncRun, kind: str) -> None:
        if self._notify is None:
            return
        event = {
            "kind": kind, "profile": run.owner, "workflow": run.policy_id,
            "run_id": run.run_id, "status": run.status, "reason": run.reason,
            "attempt": run.attempt, "next_attempt_at": run.next_attempt_at,
            "outcomes": list(run.outcomes), "byte_accounting": dict(run.byte_accounting),
            "deep_link": f"/api/archive-sync/runs/{run.run_id}",
        }
        try:
            self._notify(event)
        except Exception:  # noqa: BLE001 - notification must never fail a run
            log.warning("archive-sync notification failed for run %s", run.run_id, exc_info=True)

    def _record_item(self, run: SyncRun, item: dict[str, Any], outcome: str, detail: str = "") -> None:
        done: dict[str, Any] = dict(run.checkpoint.get("completed") or {})
        done[item["path"]] = {"sha256": item["sha256"], "size": item["size"], "outcome": outcome}
        run.checkpoint = {**run.checkpoint, "completed": done}
        run.outcomes = [r for r in run.outcomes if r.get("path") != item["path"]]
        run.outcomes.append({"path": item["path"], "sha256": item["sha256"], "size": item["size"], "outcome": outcome, "detail": detail})
        run.updated_at = _moment(self._clock)
        self.store.put_run(run)

    def _is_done(self, run: SyncRun, item: dict[str, Any]) -> bool:
        done = (run.checkpoint.get("completed") or {}).get(item["path"]) or {}
        return done.get("sha256") == item["sha256"] and done.get("outcome") in {"captured", "synced", "unchanged", "remote_verified"}

    def _run_id(self, policy: SyncPolicy, moment: float, trigger: str, attempt: int) -> str:
        stamp = datetime.fromtimestamp(moment, tz=UTC).strftime("%Y%m%dT%H%M%S")
        digest = hashlib.sha256(f"{policy.policy_id}|{moment}|{trigger}|{attempt}".encode()).hexdigest()[:8]
        return f"run-{policy.policy_id}-{stamp}-{digest}"

    def _terminal(self, policy: SyncPolicy, status: str, reason: str, moment: float,
                  *, trigger: str, prior: SyncRun | None = None, attempt: int = 1) -> SyncRun:
        run = SyncRun(
            run_id=self._run_id(policy, moment, trigger, attempt), policy_id=policy.policy_id,
            owner=policy.owner, mode=policy.mode, status=status, attempt=attempt, trigger=trigger,
            checkpoint=dict(prior.checkpoint) if prior else {},
            outcomes=list(prior.outcomes) if prior else [],
            byte_accounting=dict(prior.byte_accounting) if prior else {},
            reason=reason, resumed_from=prior.run_id if prior else "",
            created_at=moment, updated_at=moment)
        self.store.put_run(run)
        return run

    def _finish(self, run: SyncRun, status: str, reason: str = "", *, moment: float) -> SyncRun:
        run.status, run.reason = status, reason
        run.updated_at = moment
        self.store.put_run(run)
        self._emit(run, f"archive_sync.{status}")
        return run

    def run_now(self, policy_id: str, *, owner: str | None = None, trigger: str = "manual",
                resume_from: str | None = None, now: float | None = None) -> SyncRun:
        moment = _moment(self._clock, now)
        policy = self.store.get_policy(policy_id, owner=owner)
        if policy is None:
            raise ArchiveSyncError(f"policy not found: {policy_id}")
        if policy.state == POLICY_REVOKED:
            return self._emit_terminal(policy, RUN_REVOKED, "grant_revoked", moment, trigger)
        if policy.state == POLICY_PAUSED:
            return self._emit_terminal(policy, RUN_PAUSED, "policy_paused", moment, trigger)
        # Single flight is claimed without holding any store lock while the
        # overlap check reads: put_run() takes _LOCK itself, so holding it
        # here would deadlock the running thread's next checkpoint.
        with _LOCK:
            overlap = policy.policy_id in self._active
            if not overlap and self.store.running_run(policy.policy_id) is not None:
                overlap = True
            if not overlap:
                self._active.add(policy.policy_id)
        if overlap:
            run = SyncRun(run_id=self._run_id(policy, moment, trigger, 1), policy_id=policy.policy_id,
                          owner=policy.owner, mode=policy.mode, status=RUN_SUPERSEDED,
                          reason="overlap_superseded", created_at=moment, updated_at=moment)
            self.store.put_run(run)
            return run
        try:
            return self._execute(policy, moment=moment, trigger=trigger, resume_from=resume_from)
        finally:
            with _LOCK:
                self._active.discard(policy.policy_id)

    def _emit_terminal(self, policy: SyncPolicy, status: str, reason: str, moment: float, trigger: str) -> SyncRun:
        run = self._terminal(policy, status, reason, moment, trigger=trigger)
        self._emit(run, f"archive_sync.{status}")
        return run

    def _execute(self, policy: SyncPolicy, *, moment: float, trigger: str, resume_from: str | None) -> SyncRun:
        source = Path(policy.source_root).expanduser()
        try:
            items = inventory_tree(source)
        except ArchiveSyncError as exc:
            return self._emit_terminal(policy, RUN_BLOCKED, str(exc), moment, trigger)
        prior: SyncRun | None = None
        attempt = 1
        if resume_from:
            prior = self.store.get_run(resume_from)
            if prior is None or prior.policy_id != policy.policy_id:
                raise ArchiveSyncError(f"checkpoint run not found for policy: {resume_from}")
            attempt = prior.attempt + 1
        elif trigger in {"retry", "resume"}:
            prior = self.store.due_retry(policy, now=moment)
            if prior is not None:
                attempt = prior.attempt + 1
        projected = sum(item["size"] for item in items) + 4096 * max(1, len(items))
        allowed, constraint = self._check_admission(policy, projected, f"archive-sync:{policy.policy_id}")
        if not allowed:
            run = self._terminal(policy, RUN_BLOCKED, f"storage_blocked:{constraint}", moment,
                                 trigger=trigger, prior=prior, attempt=attempt)
            self._emit(run, "archive_sync.blocked")
            return run
        from app.services.preservation_gate import stable_source_id
        source_id = stable_source_id(source, boundary=policy.owner or "user")
        dirty = git_dirty_paths(source) if source.is_dir() else []
        run = SyncRun(
            run_id=self._run_id(policy, moment, trigger, attempt), policy_id=policy.policy_id,
            owner=policy.owner, mode=policy.mode, status=RUN_RUNNING, attempt=attempt,
            trigger=trigger, checkpoint=dict(prior.checkpoint) if prior else {},
            resumed_from=prior.run_id if prior else "", created_at=moment, updated_at=moment,
            byte_accounting={"original_bytes": sum(i["size"] for i in items), "added_bytes": 0,
                             "reused_bytes": 0, "synced_bytes": 0})
        run.checkpoint.setdefault("git_head", git_head(source) if source.is_dir() else "")
        run.checkpoint.setdefault("git_dirty", dirty)
        self.store.put_run(run)
        conflicts: list[str] = []
        for item in items:
            if item["path"] in dirty:
                self._record_item(run, item, "conflict", "pending_local_changes")
                conflicts.append(item["path"])
                continue
            current = self.store.get_policy(policy.policy_id, owner=policy.owner) or policy
            if current.state == POLICY_REVOKED:
                return self._finish(run, RUN_REVOKED, "grant_revoked", moment=moment)
            if current.state == POLICY_PAUSED:
                return self._finish(run, RUN_PAUSED, "policy_paused", moment=moment)
            if self._is_done(run, item):
                run.outcomes = [r for r in run.outcomes if r.get("path") != item["path"]]
                run.outcomes.append({**item, "outcome": "unchanged", "detail": "checkpoint"})
                continue
            allowed, constraint = self._check_admission(
                policy, item["size"] + 4096, f"archive-sync-checkpoint:{policy.policy_id}")
            if not allowed:
                run.next_attempt_at = _iso(moment + backoff_seconds(run.attempt)) if run.attempt < policy.max_attempts else ""
                return self._finish(run, RUN_BLOCKED, f"storage_blocked:{constraint}", moment=moment)
            result = self._process_item(policy, run, source, item, source_id, moment)
            if result == "retryable":
                run.next_attempt_at = _iso(moment + backoff_seconds(run.attempt)) if run.attempt < policy.max_attempts else ""
                return self._finish(run, RUN_FAILED, "remote_offline", moment=moment)
            if result == "conflict":
                conflicts.append(item["path"])
        if conflicts:
            return self._finish(run, RUN_BLOCKED, "conflicts_present", moment=moment)
        return self._finish(run, RUN_SUCCEEDED, "", moment=moment)

    def _process_item(self, policy: SyncPolicy, run: SyncRun, source: Path,
                      item: dict[str, Any], source_id: str, moment: float) -> str:
        """Return 'ok', 'conflict' or 'retryable' for one inventory item."""
        path = source if source.is_file() else source / item["path"]
        try:
            data = path.read_bytes()
        except OSError as exc:
            self._record_item(run, item, "failed", str(exc))
            return "conflict"
        if _sha256(data) != item["sha256"]:
            self._record_item(run, item, "conflict", "source_changed_during_run")
            return "conflict"
        if policy.mode == MODE_SYNC:
            self._record_item(run, item, "synced", "")
            return "ok"
        if self._history_store is None:
            from app.services.vault_history import VaultHistoryStore
            self._history_store = VaultHistoryStore()
        try:
            receipt = self._history_store.capture(
                source_id, data, path=item["path"],
                provider=policy.destination or "archive-sync", boundary=policy.owner or "user")
        except Exception as exc:  # noqa: BLE001 - recorded; run fails closed via conflict
            self._record_item(run, item, "failed", str(exc))
            return "conflict"
        accounting = receipt.get("byte_accounting") or {}
        run.byte_accounting["added_bytes"] = run.byte_accounting.get("added_bytes", 0) + int(accounting.get("added_bytes", 0))
        run.byte_accounting["reused_bytes"] = run.byte_accounting.get("reused_bytes", 0) + int(accounting.get("reused_bytes", 0))
        if self._remote is not None:
            try:
                remote_receipt = self._remote(policy.destination, item, data)
            except (ConnectionError, TimeoutError, OSError) as exc:
                self._record_item(run, item, "retryable", f"remote_offline:{exc}")
                return "retryable"
            except Exception as exc:  # noqa: BLE001
                self._record_item(run, item, "failed", str(exc))
                return "conflict"
            if str(remote_receipt.get("sha256") or "") != item["sha256"]:
                self._record_item(run, item, "conflict", "remote_readback_mismatch")
                return "conflict"
            run.byte_accounting["synced_bytes"] = run.byte_accounting.get("synced_bytes", 0) + item["size"]
            self._record_item(run, item, "remote_verified", str(remote_receipt.get("receipt_id") or ""))
            return "ok"
        self._record_item(run, item, "captured", str(receipt.get("commit_id") or ""))
        return "ok"

    def run_due(self, policy_id: str, *, owner: str | None = None, now: float | None = None) -> SyncRun:
        """Scheduled wake: resume a due retry, else start a fresh run."""
        policy = self.store.get_policy(policy_id, owner=owner)
        if policy is None:
            raise ArchiveSyncError(f"policy not found: {policy_id}")
        due = self.store.due_retry(policy, now=now)
        if due is not None:
            return self.run_now(policy_id, owner=owner, trigger="retry", resume_from=due.run_id, now=now)
        return self.run_now(policy_id, owner=owner, trigger="schedule", now=now)
