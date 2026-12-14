"""AV-03 shared platform connector contract (uCore side).

One contract for uCoreMac, uCoreLinux and uCoreGoo adapters: stable
account/profile-scoped source ids, capability gaps exposed explicitly,
merge/conflict handling, both modes (sync / sync_archive),
observation-vs-verification discipline, and the Mac-first account +
destination onboarding checks. Adapters stay in their owning repos; this
module owns the shapes, the merge rules and fixture-proven semantics.
No provider network work happens here.

Spec: docs/plans/VAULT_PRESERVATION_AND_SYNC_SPRINT_2026-11-29.md (AV-03)
and docs/plans/UNIVERSAL_COMPATIBILITY_AND_MAC_FILE_MONITOR.md.
"""
from __future__ import annotations

import hashlib
import logging
import os
import re
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from email.parser import BytesParser
from email.policy import default as email_default_policy
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Callable, Iterable

log = logging.getLogger("ucore.platform_sync")

CONTRACT_SCHEMA = "ucore.platform.connector/1"
CAPABILITY_SCHEMA = "ucore.platform.capabilities/1"
RECORD_SCHEMA = "ucore.platform.record/1"
MERGE_SCHEMA = "ucore.platform.merge/1"
ONBOARDING_SCHEMA = "ucore.platform.onboarding/1"

MODE_SYNC = "sync"
MODE_SYNC_ARCHIVE = "sync_archive"
MODES = frozenset({MODE_SYNC, MODE_SYNC_ARCHIVE})

CAP_IMPLEMENTED = "implemented"
CAP_SIMULATED = "simulated"
CAP_UNSUPPORTED = "unsupported"
CAPABILITY_STATES = frozenset({CAP_IMPLEMENTED, CAP_SIMULATED, CAP_UNSUPPORTED})

# Observation states describe LOCAL availability only; never provider sync.
OBS_OBSERVED = "observed"
OBS_PLACEHOLDER = "placeholder"
OBS_UNAVAILABLE = "unavailable"
OBS_MISSING = "missing"
OBS_REMOTE_VERIFIED = "remote_verified"

OUT_CREATED = "created"
OUT_UNCHANGED = "unchanged"
OUT_UPDATED = "updated"
OUT_CONFLICT = "conflict"
OUT_HELD = "held"
OUT_UNSUPPORTED = "unsupported"
OUT_OFFLINE_QUEUED = "offline_queued"

PACKAGE_SUFFIXES = frozenset({".app", ".bundle", ".framework", ".key", ".numbers", ".pages", ".photoslibrary", ".pkg", ".rtfd", ".sparsebundle"})
BINDER_SUPPORTED_SUFFIXES = frozenset({".md", ".markdown", ".txt", ".text", ".html", ".htm", ".pdf", ".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg", ".csv", ".json"})
PLACEHOLDER_SUFFIX = ".icloud"

OWNER_MAC = "ucoremac"
OWNER_LINUX = "ucorelinux"
OWNER_GOO = "ucoregoo"
OWNERS = frozenset({OWNER_MAC, OWNER_LINUX, OWNER_GOO})


class PlatformSyncError(ValueError):
    pass


def _iso(seconds: float) -> str:
    return datetime.fromtimestamp(seconds, tz=UTC).isoformat()


def _moment(clock, override=None) -> float:
    if override is not None:
        return float(override)
    return float(clock()) if clock is not None else datetime.now(UTC).timestamp()


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def scoped_source_id(owner: str, profile: str, provider_id: str) -> str:
    owner = str(owner or "").strip().lower()
    profile = str(profile or "").strip()
    provider_id = str(provider_id or "").strip()
    if owner not in OWNERS:
        raise PlatformSyncError(f"owner must be one of {sorted(OWNERS)}")
    if not profile:
        raise PlatformSyncError("profile is required for a scoped source id")
    if not provider_id:
        raise PlatformSyncError("provider_id is required for a scoped source id")
    digest = hashlib.sha256(f"{owner}\x1f{profile}\x1f{provider_id}".encode()).hexdigest()[:16]
    slug = re.sub(r"[^a-z0-9]+", "-", provider_id.lower()).strip("-")[:24] or "record"
    return f"{owner}-{slug}-{digest}"


@dataclass(frozen=True)
class ConnectorCapability:
    connector: str
    capability: str
    state: str
    reason: str = ""
    remedy: str = ""

    def __post_init__(self) -> None:
        if self.state not in CAPABILITY_STATES:
            raise PlatformSyncError(f"capability state must be one of {sorted(CAPABILITY_STATES)}")
        if self.state != CAP_IMPLEMENTED and not self.remedy:
            raise PlatformSyncError(f"non-implemented capability {self.capability!r} requires a remedy")

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class ConnectorRecord:
    source_id: str
    owner: str
    profile: str
    connector: str
    provider_id: str
    kind: str
    locator: str = ""
    sha256: str = ""
    size: int = 0
    revision: int = 1
    observed_state: str = OBS_OBSERVED
    observed_at: float = 0.0
    complete_scan: bool = True
    fields: dict[str, Any] = field(default_factory=dict)
    remote_readback_sha256: str = ""
    remote_receipt_id: str = ""

    def to_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        payload["schema"] = RECORD_SCHEMA
        payload["observed_at"] = _iso(self.observed_at) if self.observed_at else ""
        payload["remote_verified"] = bool(self.remote_readback_sha256 and self.sha256 and self.remote_readback_sha256 == self.sha256)
        return payload

    @classmethod
    def from_dict(cls, value):
        if value.get("schema") not in (RECORD_SCHEMA, ""):
            raise PlatformSyncError("record schema mismatch")
        observed = value.get("observed_at") or ""
        try:
            ts = datetime.fromisoformat(str(observed)).timestamp() if observed else 0.0
        except ValueError:
            ts = 0.0
        return cls(source_id=str(value.get("source_id") or ""), owner=str(value.get("owner") or ""), profile=str(value.get("profile") or ""), connector=str(value.get("connector") or ""), provider_id=str(value.get("provider_id") or ""), kind=str(value.get("kind") or ""), locator=str(value.get("locator") or ""), sha256=str(value.get("sha256") or ""), size=int(value.get("size") or 0), revision=int(value.get("revision") or 1), observed_state=str(value.get("observed_state") or OBS_OBSERVED), observed_at=ts, complete_scan=bool(value.get("complete_scan", True)), fields=dict(value.get("fields") or {}), remote_readback_sha256=str(value.get("remote_readback_sha256") or ""), remote_receipt_id=str(value.get("remote_receipt_id") or ""))

def new_record(*, owner, profile, connector, provider_id, kind, locator="", data=None, sha256="", size=None, revision=1, observed_state=OBS_OBSERVED, complete_scan=True, fields=None, now=None, clock=None) -> ConnectorRecord:
    if data is not None:
        sha256 = _sha(data)
        size = len(data)
    return ConnectorRecord(source_id=scoped_source_id(owner, profile, provider_id), owner=owner, profile=profile, connector=connector, provider_id=provider_id, kind=kind, locator=locator, sha256=sha256, size=int(size or 0), revision=max(1, int(revision)), observed_state=observed_state, observed_at=_moment(clock, now), complete_scan=complete_scan, fields=dict(fields or {}))


def verify_remote_readback(record, readback_sha256, receipt_id="") -> ConnectorRecord:
    record.remote_readback_sha256 = str(readback_sha256 or "")
    record.remote_receipt_id = str(receipt_id or "")
    if record.remote_readback_sha256 and record.remote_readback_sha256 == record.sha256:
        record.observed_state = OBS_REMOTE_VERIFIED
    return record


def is_remote_verified(record) -> bool:
    return bool(record.sha256 and record.remote_readback_sha256 == record.sha256)


@dataclass
class MergeResult:
    source_id: str
    outcome: str
    detail: str = ""
    record: Any = None
    conflicts: list = field(default_factory=list)

    def to_dict(self):
        return {"schema": MERGE_SCHEMA, "source_id": self.source_id, "outcome": self.outcome, "detail": self.detail, "conflicts": list(self.conflicts), "record": self.record.to_dict() if self.record else None}


def merge_record(existing, incoming, *, mode=MODE_SYNC, capabilities=(), offline=False, now=None, clock=None) -> MergeResult:
    if mode not in MODES:
        raise PlatformSyncError(f"mode must be one of {sorted(MODES)}")
    moment = _moment(clock, now)
    caps = {c.capability: c for c in capabilities}
    cap = caps.get(incoming.kind) or caps.get(incoming.connector)
    if cap is not None and cap.state == CAP_UNSUPPORTED:
        return MergeResult(incoming.source_id, OUT_UNSUPPORTED, f"{cap.capability}: {cap.reason}", record=incoming)
    if incoming.observed_state == OBS_UNAVAILABLE or not incoming.complete_scan:
        return MergeResult(incoming.source_id, OUT_HELD, "incomplete_observation", record=existing or incoming)
    if offline:
        return MergeResult(incoming.source_id, OUT_OFFLINE_QUEUED, "offline", record=incoming)
    if existing is None:
        incoming.observed_at = incoming.observed_at or moment
        return MergeResult(incoming.source_id, OUT_CREATED, "", record=incoming)
    if existing.sha256 and incoming.sha256 and existing.sha256 == incoming.sha256:
        return MergeResult(incoming.source_id, OUT_UNCHANGED, "digest_match", record=existing)
    if incoming.revision > existing.revision:
        incoming.observed_at = incoming.observed_at or moment
        return MergeResult(incoming.source_id, OUT_UPDATED, mode, record=incoming)
    conflicts = []
    if existing.sha256 != incoming.sha256:
        conflicts.append("digest_diverged_same_or_older_revision")
    if existing.locator and incoming.locator and existing.locator != incoming.locator:
        conflicts.append("locator_diverged")
    return MergeResult(incoming.source_id, OUT_CONFLICT, ";".join(conflicts) or "diverged", record=existing, conflicts=conflicts)


def absent_record(existing, *, complete_scan) -> MergeResult:
    if not complete_scan:
        return MergeResult(existing.source_id, OUT_HELD, "incomplete_scan", record=existing)
    return MergeResult(existing.source_id, OBS_MISSING, "complete_scan_absence", record=existing)


def placeholder_record(record):
    record.observed_state = OBS_PLACEHOLDER
    return record

def qualify_mac_observation(root) -> dict[str, Any]:
    root_path = Path(root).expanduser()
    if root_path.is_symlink() or not root_path.is_dir():
        return {"schema": CAPABILITY_SCHEMA, "owner": OWNER_MAC, "root": str(root_path), "state": OBS_UNAVAILABLE, "complete_scan": False, "reason": "root_unavailable", "entries": [], "allocated_bytes": 0, "provider_sync": "unknown"}
    entries, allocated, complete = [], 0, True
    for current_root, dirs, files in os.walk(root_path, followlinks=False):
        current = Path(current_root)
        for name in sorted(list(dirs)):
            path = current / name
            rel = path.relative_to(root_path).as_posix()
            if path.is_symlink():
                complete = False
                entries.append({"path": rel, "kind": "symlink", "state": OBS_UNAVAILABLE})
                dirs.remove(name)
            elif Path(name).suffix.lower() in PACKAGE_SUFFIXES:
                info = path.lstat()
                size = int(getattr(info, "st_blocks", 0) or 0) * 512
                allocated += size
                entries.append({"path": rel, "kind": "package", "state": OBS_OBSERVED, "allocated_bytes": size})
                dirs.remove(name)
        for name in sorted(files):
            path = current / name
            rel = path.relative_to(root_path).as_posix()
            if name.startswith(".") and name.endswith(PLACEHOLDER_SUFFIX):
                target = (current / name[1:-len(PLACEHOLDER_SUFFIX)]).relative_to(root_path).as_posix()
                entries.append({"path": rel, "kind": "placeholder", "state": OBS_PLACEHOLDER, "target": target})
                continue
            if path.is_symlink():
                complete = False
                entries.append({"path": rel, "kind": "symlink", "state": OBS_UNAVAILABLE})
                continue
            info = path.lstat()
            size = int(getattr(info, "st_blocks", 0) or 0) * 512
            allocated += size
            entries.append({"path": rel, "kind": "file", "state": OBS_OBSERVED, "size": int(info.st_size), "allocated_bytes": size})
    return {"schema": CAPABILITY_SCHEMA, "owner": OWNER_MAC, "root": str(root_path), "state": OBS_OBSERVED, "complete_scan": complete, "entries": entries, "allocated_bytes": allocated, "provider_sync": "unknown", "note": "observation is local metadata, not provider sync confirmation"}


def preview_documents_to_binders(root, *, profile="", max_batches=3, batch_size=50) -> dict[str, Any]:
    root_path = Path(root).expanduser()
    base = {"schema": CAPABILITY_SCHEMA, "owner": OWNER_MAC, "root": str(root_path), "profile": profile, "preview_only": True}
    if root_path.is_symlink() or not root_path.is_dir():
        return {**base, "state": OBS_UNAVAILABLE, "complete_scan": False, "reason": "root_unavailable", "counts": {}, "entries": [], "duplicate_candidates": [], "batches": []}
    entries, digests = [], {}
    counts = {"supported": 0, "package": 0, "placeholder": 0, "unsupported": 0, "symlink": 0}
    for current_root, dirs, files in os.walk(root_path, followlinks=False):
        current = Path(current_root)
        for name in sorted(list(dirs)):
            path = current / name
            rel = path.relative_to(root_path).as_posix()
            if path.is_symlink():
                counts["symlink"] += 1
                entries.append({"path": rel, "kind": "symlink", "state": OBS_UNAVAILABLE})
                dirs.remove(name)
            elif Path(name).suffix.lower() in PACKAGE_SUFFIXES:
                counts["package"] += 1
                entries.append({"path": rel, "kind": "package", "state": OBS_OBSERVED})
                dirs.remove(name)
        for name in sorted(files):
            path = current / name
            rel = path.relative_to(root_path).as_posix()
            if name.startswith(".") and name.endswith(PLACEHOLDER_SUFFIX):
                counts["placeholder"] += 1
                entries.append({"path": rel, "kind": "placeholder", "state": OBS_PLACEHOLDER})
                continue
            if path.is_symlink():
                counts["symlink"] += 1
                entries.append({"path": rel, "kind": "symlink", "state": OBS_UNAVAILABLE})
                continue
            data = path.read_bytes()
            digest = _sha(data)
            digests.setdefault(digest, []).append(rel)
            kind = "supported" if Path(name).suffix.lower() in BINDER_SUPPORTED_SUFFIXES else "unsupported"
            counts[kind] += 1
            entries.append({"path": rel, "kind": kind, "state": OBS_OBSERVED, "sha256": digest, "size": len(data)})
    duplicates = [{"sha256": d, "paths": p} for d, p in sorted(digests.items()) if len(p) > 1]
    supported = [e["path"] for e in entries if e["kind"] == "supported"]
    batches = [supported[i:i + batch_size] for i in range(0, len(supported), batch_size)][:max_batches]
    return {**base, "state": OBS_OBSERVED, "complete_scan": True, "counts": counts, "entries": entries, "duplicate_candidates": duplicates, "batches": batches, "note": "preview only; originals move to Vault history at intake, placeholders need hydration"}

class _FirefoxBookmarkParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.bookmarks, self._href, self._text = [], "", ""
    def handle_starttag(self, tag, attrs):
        if tag.lower() == "a":
            self._href = dict(attrs).get("href") or ""
            self._text = ""
    def handle_data(self, data):
        self._text += data
    def handle_endtag(self, tag):
        if tag.lower() == "a" and self._href:
            self.bookmarks.append({"url": self._href, "title": self._text.strip()})
            self._href = ""


def parse_firefox_bookmarks_html(text):
    parser = _FirefoxBookmarkParser()
    parser.feed(text or "")
    return [b for b in parser.bookmarks if b["url"]]


def parse_thunderbird_eml(data):
    message = BytesParser(policy=email_default_policy).parsebytes(data or b"")
    body = ""
    try:
        part = message.get_body(preferencelist=("plain",))
        if part is not None:
            body = str(part.get_content() or "")
    except Exception:
        body = ""
    return {"message_id": str(message.get("Message-ID") or ""), "subject": str(message.get("Subject") or ""), "from": str(message.get("From") or ""), "to": str(message.get("To") or ""), "date": str(message.get("Date") or ""), "body_sha256": _sha(body.encode("utf-8", errors="replace")), "body": body[:2000]}


def linux_parity_checks(root, *, profile="") -> dict[str, Any]:
    root_path = Path(root).expanduser()
    prof = profile or "local"
    checks, records = [], []
    drive = root_path / "drive"
    if drive.is_dir():
        files = sorted(p for p in drive.rglob("*") if p.is_file() and not p.is_symlink())
        checks.append({"check": "drive_folder", "state": CAP_IMPLEMENTED, "files": len(files), "remedy": ""})
        for path in files:
            rel = path.relative_to(root_path).as_posix()
            records.append(new_record(owner=OWNER_LINUX, profile=prof, connector="drive_folder", provider_id=rel, kind="file", locator=rel, data=path.read_bytes()).to_dict())
    else:
        checks.append({"check": "drive_folder", "state": CAP_UNSUPPORTED, "files": 0, "remedy": "Configure a Drive sync folder and stage its exports under drive/"})
    bookmarks = []
    seen = set()
    for path in sorted(root_path.glob("*.html")) + sorted(root_path.glob("bookmarks*.html")):
        if path in seen:
            continue
        seen.add(path)
        bookmarks.extend(parse_firefox_bookmarks_html(path.read_text(encoding="utf-8", errors="replace")))
    if bookmarks:
        checks.append({"check": "firefox_bookmarks", "state": CAP_IMPLEMENTED, "bookmarks": len(bookmarks), "remedy": ""})
        for b in bookmarks:
            records.append(new_record(owner=OWNER_LINUX, profile=prof, connector="firefox_bookmarks", provider_id=b["url"], kind="bookmark", locator=b["url"], fields={"title": b["title"]}).to_dict())
    else:
        checks.append({"check": "firefox_bookmarks", "state": CAP_UNSUPPORTED, "bookmarks": 0, "remedy": "Export Firefox/Zen bookmarks as HTML beside the fixture root"})
    tb = root_path / "thunderbird"
    eml_files = sorted(root_path.glob("*.eml")) + (sorted(tb.glob("*.eml")) if tb.is_dir() else [])
    eml_files = sorted(set(eml_files))
    if eml_files:
        checks.append({"check": "thunderbird_mail", "state": CAP_IMPLEMENTED, "messages": len(eml_files), "remedy": ""})
        for path in eml_files:
            parsed = parse_thunderbird_eml(path.read_bytes())
            pid = parsed["message_id"] or path.name
            records.append(new_record(owner=OWNER_LINUX, profile=prof, connector="thunderbird_mail", provider_id=pid, kind="mail", locator=path.name, fields={k: parsed[k] for k in ("subject", "from", "to", "date")}).to_dict())
    else:
        checks.append({"check": "thunderbird_mail", "state": CAP_UNSUPPORTED, "messages": 0, "remedy": "Export Thunderbird mail as .eml beside the fixture root or under thunderbird/"})
    return {"schema": CAPABILITY_SCHEMA, "owner": OWNER_LINUX, "root": str(root_path), "profile": profile, "checks": checks, "records": records, "gaps": [c["check"] for c in checks if c["state"] != CAP_IMPLEMENTED]}

@dataclass
class OnboardingState:
    gmail_account: str = ""
    github_account: str = ""
    github_remote_url: str = ""
    github_remote_private: bool = False
    github_remote_owner: str = ""
    icloud_available: bool = False
    icloud_plan: str = ""
    google_drive_available: bool = False
    offline: bool = False
    quota_exceeded: bool = False

    def to_dict(self):
        return asdict(self)


def evaluate_onboarding(state: OnboardingState) -> dict[str, Any]:
    gaps, archive_gaps = [], []
    if not state.gmail_account:
        gaps.append({"gap": "gmail_account", "remedy": "Sign in with one free Gmail account (uCore Connections)"})
    if not state.github_account:
        gaps.append({"gap": "github_account", "remedy": "Sign in with one free GitHub account (uCore Connections)"})
    if not state.github_remote_url:
        archive_gaps.append({"gap": "github_vault_remote", "remedy": "Create a user-owned private GitHub vault remote"})
    elif not state.github_remote_private:
        archive_gaps.append({"gap": "github_remote_not_private", "remedy": "Make the vault remote private; recorded remotes stay blocked until then"})
    elif state.github_remote_owner and state.github_account and state.github_remote_owner != state.github_account:
        archive_gaps.append({"gap": "github_remote_not_user_owned", "remedy": "Use a vault remote owned by the signed-in GitHub account"})
    if not (state.icloud_available or state.google_drive_available):
        archive_gaps.append({"gap": "sealed_destination", "remedy": "Enable iCloud Drive archives (signed-in Apple Account) or Google Drive for sealed payloads"})
    if state.offline:
        archive_gaps.append({"gap": "offline", "remedy": "Retry when connectivity returns; captures stay staged with stable ids"})
    if state.quota_exceeded:
        archive_gaps.append({"gap": "quota_exceeded", "remedy": "Free provider quota or choose the other sealed destination, then retry"})
    return {"schema": ONBOARDING_SCHEMA, "ready": not gaps, "archive_ready": not gaps and not archive_gaps, "gaps": gaps, "archive_gaps": archive_gaps, "gmail_account": state.gmail_account, "github_account": state.github_account, "sealed_destinations": {"icloud_drive": {"available": state.icloud_available, "plan": state.icloud_plan or "unknown"}, "google_drive": {"available": state.google_drive_available}}, "live_checkout": "local", "sync_payloads": "sealed archives only"}


def connector_contract() -> dict[str, Any]:
    return {"schema": CONTRACT_SCHEMA, "owners": sorted(OWNERS), "modes": sorted(MODES), "mode_semantics": {MODE_SYNC: "reconcile records by stable id; capture no history", MODE_SYNC_ARCHIVE: "sync plus exact-byte Vault history capture and remote readback before any offload"}, "scope": {OWNER_MAC: ["apple_mail", "notes", "contacts_merge", "reminders_in_place", "safari_bookmarks", "icloud_folder_trees"], OWNER_LINUX: ["drive_folder", "firefox_bookmarks", "thunderbird_mail"], OWNER_GOO: ["drive_trees", "gmail", "contacts", "tasks"]}, "invariants": ["stable account/profile-scoped source ids; duplicate retries reuse receipts", "observation is local metadata, never provider sync confirmation", "recovery requires remote readback matching the manifest digest", "incomplete scans hold records; missing only after a complete scan", "contacts are merge-only and never deleted by sync", "unsupported actions are explicit gaps, never silent drops", "live Git checkout stays local; only sealed archive payloads sync"], "capability_states": sorted(CAPABILITY_STATES), "record_states": sorted({OBS_OBSERVED, OBS_PLACEHOLDER, OBS_UNAVAILABLE, OBS_MISSING, OBS_REMOTE_VERIFIED}), "merge_outcomes": sorted({OUT_CREATED, OUT_UNCHANGED, OUT_UPDATED, OUT_CONFLICT, OUT_HELD, OUT_UNSUPPORTED, OUT_OFFLINE_QUEUED})}
