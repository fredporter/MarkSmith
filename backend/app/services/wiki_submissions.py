"""Global Knowledge wiki submissions + Wizard review queue.

Ownership model (Fred, 2026-12-25): the global-knowledge wiki is owned by
Wizard, distributed read-only with uCode, and users update it only by
Submission. Nightly-sprint enhancements land here too. Wizard reviews the
queue daily in Developer flow and accepts, rejects, or requests a resubmit
behind quality gates.

Nothing here writes into global-knowledge, merges, or commits. Submissions
spool as markdown + JSON sidecars under the vault index spool
(``<udos_home>/indices/wiki-submissions``, never git). Accepting stages a
unified-diff patch file for Wizard to apply by hand.
"""

from __future__ import annotations

import difflib
import hashlib
import json
import os
import re
import socket
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import quote

from app.core.settings import settings

STATUSES = ("pending", "needs_changes", "resubmit_requested", "accepted", "rejected")
REVIEW_ACTIONS = ("accept", "reject", "resubmit")
# Content tiers (Fred, 2026-12-25): published-cloud content is mirrored
# locally so it stays accessible offline when the cloud is unavailable;
# local-only content never leaves the home network / decentralised server
# network. Depot (local installers, latest downloaders, updates) is
# local-only by definition.
TIERS = ("published-cloud", "local-only")
TIER_LABELS = {
    "published-cloud": "Published · mirrored locally · offline-ready",
    "local-only": "Local only · home network",
}
_LIBRARY_TIERS = {
    "global-knowledge": "published-cloud",
    "doc-sites": "published-cloud",
    "learning": "published-cloud",
    "editions": "published-cloud",
}

_FRONTMATTER_RE = re.compile(r"^---\s*\n(.*?)\n---\s*\n?", re.DOTALL)
_WIKI_LINK_RE = re.compile(r"\[\[([^\[\]]+)\]\]")
_SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9\-_/]*$")
# Private material is fail-closed: a submission that smells private or
# secret-bearing never becomes acceptable, whatever the reviewer clicks.
_PRIVATE_PATTERNS = (
    (re.compile(r"(?im)^\s*(private|visibility|access)\s*:\s*(true|private|personal|vault)\b"), "frontmatter marks the article private"),
    (re.compile(r"BEGIN [A-Z ]*PRIVATE KEY"), "contains a private key block"),
    (re.compile(r"(?i)\b(api[_-]?key|password|secret|bearer|access[_-]?token)\s*[:=]\s*\S+"), "contains a credential-looking assignment"),
    (re.compile(r"snackbar://"), "references the Snackbar Secret Store"),
    (re.compile(r"(?i)\bDocuments/(Vault|Shared)\b"), "references a private vault path"),
)
_PRIVATE_SEGMENTS = {"private", "_private", "personal", ".git", "node_modules"}


def spool_root() -> Path:
    override = os.environ.get("MARKSMITH_WIKI_SUBMISSION_SPOOL")
    if override:
        return Path(override).expanduser()
    return settings.udos_home / "indices" / "wiki-submissions"


def _queue_dir() -> Path:
    return spool_root() / "queue"


def _patch_dir() -> Path:
    return spool_root() / "accepted-patches"


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _slugify(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return slug[:60] or "submission"


def parse_frontmatter(body: str) -> tuple[dict[str, Any], str]:
    match = _FRONTMATTER_RE.match(body)
    if not match:
        return {}, body
    try:
        import yaml

        parsed = yaml.safe_load(match.group(1))
    except Exception:
        return {"__unparseable__": True}, body[match.end():]
    return (parsed if isinstance(parsed, dict) else {"__unparseable__": True}), body[match.end():]


def quality_checks(*, title: str, body: str, target: str, tags: list[str] | None = None, tier: str | None = None) -> dict[str, Any]:
    """Deterministic quality gate: frontmatter, tags, wiki links, privacy."""
    errors: list[str] = []
    warnings: list[str] = []

    if len(title.strip()) < 3:
        errors.append("title is required (at least 3 characters)")
    if len(body.strip()) < 40:
        errors.append("body is too short (at least 40 characters)")

    # Target must be a global-knowledge article path, nothing else.
    clean_target = target.strip().lstrip("/")
    parts = clean_target.split("/") if clean_target else []
    if not clean_target.startswith("global-knowledge/") or not clean_target.endswith(".md"):
        errors.append("target article must be a global-knowledge/…​.md path")
    if ".." in parts or any(part in _PRIVATE_SEGMENTS or part.startswith(".") for part in parts):
        errors.append("target article path contains a private or hidden segment")

    frontmatter, prose = parse_frontmatter(body)
    if frontmatter.get("__unparseable__"):
        errors.append("frontmatter is not valid YAML mapping")
    elif frontmatter:
        fm_title = frontmatter.get("title")
        if fm_title is not None and str(fm_title).strip().lower() != title.strip().lower():
            warnings.append("frontmatter title differs from submission title")
    else:
        warnings.append("no frontmatter; Wizard will add title/tags on accept")

    effective_tags = list(tags or [])
    fm_tags = frontmatter.get("tags")
    if fm_tags is not None:
        if not isinstance(fm_tags, list) or not all(isinstance(t, str) for t in fm_tags):
            errors.append("frontmatter tags must be a list of strings")
        else:
            effective_tags.extend(fm_tags)
    effective_tags = sorted({t.strip().lower() for t in effective_tags if t.strip()})
    if not effective_tags:
        errors.append("at least one tag is required (payload tags or frontmatter tags)")
    for tag in effective_tags:
        if not _SLUG_RE.match(tag):
            errors.append(f"tag is not a slug: {tag!r}")

    links = [m.group(1).split("|")[0].strip() for m in _WIKI_LINK_RE.finditer(prose)]
    if "[[" in prose and not links:
        errors.append("malformed wiki link")
    if any(not link for link in links):
        errors.append("empty wiki link target")
    if not links:
        warnings.append("no [[wiki links]]; link related articles where possible")

    for pattern, message in _PRIVATE_PATTERNS:
        if pattern.search(body) or pattern.search(title):
            errors.append(f"private fail-closed: {message}")

    # Access tier: frontmatter `tier:` wins, then payload, else the wiki
    # default. An unknown tier fails closed rather than publishing wide.
    effective_tier = str(frontmatter.get("tier") or tier or "published-cloud").strip().lower()
    if effective_tier not in TIERS:
        errors.append(f"tier must be one of {TIERS} (frontmatter tier: or payload tier)")
        effective_tier = "local-only"
    if effective_tier == "local-only":
        warnings.append("local-only tier: mirrored on the home network, never published to cloud")

    return {
        "passed": not errors,
        "errors": errors,
        "warnings": warnings,
        "tags": effective_tags,
        "wiki_links": links,
        "tier": effective_tier,
        "tier_label": TIER_LABELS[effective_tier],
    }


def _record_paths(record_id: str) -> tuple[Path, Path]:
    return _queue_dir() / f"{record_id}.json", _queue_dir() / f"{record_id}.md"


def _save(record: dict[str, Any]) -> dict[str, Any]:
    json_path, md_path = _record_paths(record["id"])
    json_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.write_text(record["body"], encoding="utf-8")
    sidecar = {k: v for k, v in record.items() if k != "body"}
    json_path.write_text(json.dumps(sidecar, indent=2) + "\n", encoding="utf-8")
    return record


def _load(record_id: str) -> dict[str, Any] | None:
    if not re.fullmatch(r"[A-Za-z0-9\-]+", record_id or ""):
        return None
    json_path, md_path = _record_paths(record_id)
    if not json_path.is_file():
        return None
    record = json.loads(json_path.read_text(encoding="utf-8"))
    record["body"] = md_path.read_text(encoding="utf-8") if md_path.is_file() else ""
    return record


def submit(payload: dict[str, Any]) -> dict[str, Any]:
    title = str(payload.get("title") or "").strip()
    body = str(payload.get("body") or "")
    target = str(payload.get("target") or payload.get("target_article") or "").strip()
    author = str(payload.get("author") or "anonymous").strip() or "anonymous"
    tags = payload.get("tags") if isinstance(payload.get("tags"), list) else None
    checks = quality_checks(title=title, body=body, target=target, tags=tags, tier=payload.get("tier"))
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S")
    digest = hashlib.sha256(f"{title}\n{target}\n{body}".encode()).hexdigest()[:8]
    record = {
        "id": f"{stamp}-{_slugify(title)}-{digest}",
        "title": title,
        "body": body,
        "target": target.lstrip("/"),
        "author": author,
        "tier": checks["tier"],
        "source": str(payload.get("source") or "user-submission"),
        "status": "pending" if checks["passed"] else "needs_changes",
        "checks": checks,
        "revision": 1,
        "created_at": _now(),
        "updated_at": _now(),
        "review": None,
        "staged_patch": None,
    }
    return _save(record)


def list_queue(status: str | None = None) -> list[dict[str, Any]]:
    queue = _queue_dir()
    if not queue.is_dir():
        return []
    records = []
    for json_path in sorted(queue.glob("*.json")):
        try:
            record = json.loads(json_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if status and record.get("status") != status:
            continue
        records.append(record)
    return records


def get_submission(record_id: str) -> dict[str, Any] | None:
    return _load(record_id)


def _stage_patch(record: dict[str, Any]) -> str:
    """Stage a unified diff for Wizard; never touches global-knowledge."""
    target_path = settings.public_vault_root / record["target"]
    existing = ""
    if target_path.is_file() and target_path.resolve().is_relative_to(settings.public_vault_root.resolve()):
        existing = target_path.read_text(encoding="utf-8", errors="replace")
    diff = "".join(
        difflib.unified_diff(
            existing.splitlines(keepends=True),
            record["body"].splitlines(keepends=True),
            fromfile=f"a/{record['target']}" if existing else "/dev/null",
            tofile=f"b/{record['target']}",
        )
    )
    header = (
        f"# Wiki submission {record['id']} by {record['author']}\n"
        f"# Target: {record['target']} — apply by hand, Wizard-owned canon.\n"
        "# No auto-merge, no commit was made by MarkSmith.\n"
    )
    _patch_dir().mkdir(parents=True, exist_ok=True)
    patch_path = _patch_dir() / f"{record['id']}.patch"
    patch_path.write_text(header + diff, encoding="utf-8")
    return str(patch_path)


def review(record_id: str, *, action: str, note: str = "", reviewer: str = "Wizard") -> dict[str, Any]:
    record = _load(record_id)
    if record is None:
        raise KeyError(record_id)
    if action not in REVIEW_ACTIONS:
        raise ValueError(f"action must be one of {REVIEW_ACTIONS}")
    if record["status"] in ("accepted", "rejected"):
        raise ValueError(f"submission already {record['status']}")
    if action == "accept" and not record["checks"]["passed"]:
        raise ValueError("quality gate: cannot accept while checks fail; request a resubmit")
    if action in ("reject", "resubmit") and not note.strip():
        raise ValueError(f"a note is required to {action}")
    record["status"] = {"accept": "accepted", "reject": "rejected", "resubmit": "resubmit_requested"}[action]
    record["review"] = {"action": action, "note": note.strip(), "reviewer": reviewer, "at": _now()}
    record["updated_at"] = _now()
    if action == "accept":
        record["staged_patch"] = _stage_patch(record)
    return _save(record)


def resubmit(record_id: str, payload: dict[str, Any]) -> dict[str, Any]:
    record = _load(record_id)
    if record is None:
        raise KeyError(record_id)
    if record["status"] in ("accepted", "rejected"):
        raise ValueError(f"submission already {record['status']}")
    record["title"] = str(payload.get("title") or record["title"]).strip()
    record["body"] = str(payload.get("body") or record["body"])
    if payload.get("target"):
        record["target"] = str(payload["target"]).strip().lstrip("/")
    tags = payload.get("tags") if isinstance(payload.get("tags"), list) else record["checks"].get("tags")
    record["checks"] = quality_checks(
        title=record["title"], body=record["body"], target=record["target"], tags=tags,
        tier=payload.get("tier") or record.get("tier"),
    )
    record["tier"] = record["checks"]["tier"]
    record["status"] = "pending" if record["checks"]["passed"] else "needs_changes"
    record["revision"] = int(record.get("revision", 1)) + 1
    record["updated_at"] = _now()
    return _save(record)


# ── Published libraries (home-network read-only roots) ──────────────────

_HOST_CACHE: str | None = None


def tailscale_host() -> str:
    """Published host name: env override, else Tailscale Self DNSName."""
    global _HOST_CACHE
    if _HOST_CACHE:
        return _HOST_CACHE
    host = os.environ.get("MARKSMITH_TAILSCALE_HOST", "").strip().rstrip(".")
    if not host:
        try:
            out = subprocess.run(
                ["tailscale", "status", "--json"], capture_output=True, text=True, timeout=3
            )
            host = str(json.loads(out.stdout).get("Self", {}).get("DNSName", "")).rstrip(".")
        except Exception:
            host = ""
    _HOST_CACHE = host or socket.gethostname()
    return _HOST_CACHE


def published_url(article: str = "global-knowledge/", source: str = "public") -> str:
    return (
        f"https://{tailscale_host()}:8443/documentation"
        f"?tab=wiki&source={source}&article={quote(article, safe='/')}"
    )


def funnel_url(article: str = "global-knowledge/", source: str = "public") -> str:
    """Tailscale Funnel (public) twin of the tailnet-only Serve URL."""
    host = os.environ.get("MARKSMITH_FUNNEL_HOST", "").strip().rstrip(".") or tailscale_host()
    return (
        f"https://{host}/documentation"
        f"?tab=wiki&source={source}&article={quote(article, safe='/')}"
    )


def _receipt_dir() -> Path:
    return spool_root() / "mirror-receipts"


def _manifest(root: Path) -> tuple[int, str]:
    """Document count + stat-manifest hash of a local mirror (no copies)."""
    digest = hashlib.sha256()
    count = 0
    for path in sorted(root.rglob("*.md")):
        if any(part.startswith(".") for part in path.relative_to(root).parts):
            continue
        stat = path.stat()
        digest.update(f"{path.relative_to(root)}:{stat.st_size}:{int(stat.st_mtime)}\n".encode())
        count += 1
    return count, digest.hexdigest()[:16]


def mirror_receipt(library_id: str, *, write: bool = False) -> dict[str, Any] | None:
    """Last mirror-sync receipt for a library; ``write`` records a fresh one.

    A receipt proves the local mirror on this home-network host is present
    and what it contained, so the reader can serve published-cloud content
    offline when the cloud copy is unreachable. Receipts spool as JSON in
    the vault index spool, never in git and never inside the mirror.
    """
    root = _library_root(library_id)
    if root is None:
        return None
    receipt_path = _receipt_dir() / f"{library_id}.json"
    if write:
        count, manifest = _manifest(root)
        receipt = {
            "library": library_id,
            "mirror_path": str(root),
            "documents": count,
            "manifest": manifest,
            "tier": _LIBRARY_TIERS.get(library_id, "local-only"),
            "host": tailscale_host(),
            "synced_at": _now(),
            "offline_ready": count > 0,
        }
        receipt_path.parent.mkdir(parents=True, exist_ok=True)
        receipt_path.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
        return receipt
    if receipt_path.is_file():
        try:
            return json.loads(receipt_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return None
    return None


def _library_root(library_id: str) -> Path | None:
    if library_id == "depot":
        depot = settings.udos_root / "Depot"
        return depot if depot.is_dir() else None
    if not re.fullmatch(r"[A-Za-z0-9\-_]+", library_id or ""):
        return None
    root = settings.public_vault_root / library_id
    return root if root.is_dir() else None


def _depot_library() -> dict[str, Any] | None:
    """Depot: local installers, latest downloaders and updates (local-only)."""
    depot = settings.udos_root / "Depot"
    if not depot.is_dir():
        return None
    shelves = [
        {"id": child.name, "name": child.name.replace("-", " ").title(),
         "items": sum(1 for p in child.iterdir() if not p.name.startswith("."))}
        for child in sorted(depot.iterdir(), key=lambda p: p.name.lower())
        if child.is_dir() and not child.name.startswith((".", "_"))
    ]
    return {
        "id": "depot",
        "name": "Depot — local installers & updates",
        "path": str(depot),
        "article": "",
        "documents": sum(shelf["items"] for shelf in shelves),
        "read_only": True,
        "owner": "home network",
        "tier": "local-only",
        "tier_label": TIER_LABELS["local-only"],
        "kind": "depot-installers",
        "shelves": shelves,
        "published_url": None,
        "mirror_receipt": mirror_receipt("depot"),
    }


def list_public_libraries() -> dict[str, Any]:
    """Read-only published roots under the Public vault (home network)."""
    root = settings.public_vault_root
    libraries: list[dict[str, Any]] = []
    if root.is_dir():
        for child in sorted(root.iterdir(), key=lambda p: p.name.lower()):
            if not child.is_dir() or child.name.startswith((".", "_", "#")):
                continue
            count = sum(1 for _ in child.rglob("*.md"))
            tier = _LIBRARY_TIERS.get(child.name, "local-only")
            libraries.append(
                {
                    "id": child.name,
                    "name": child.name.replace("-", " ").replace("_", " ").title(),
                    "path": str(child),
                    "article": f"{child.name}/",
                    "documents": count,
                    "read_only": True,
                    "owner": "Wizard" if child.name == "global-knowledge" else "home network",
                    "tier": tier,
                    "tier_label": TIER_LABELS[tier],
                    "kind": "wiki" if child.name == "global-knowledge" else "library",
                    # Local-only roots get no cloud URL: home network only.
                    "published_url": published_url(f"{child.name}/") if tier == "published-cloud" else None,
                    "mirror_receipt": mirror_receipt(child.name),
                }
            )
    for library in libraries:
        library.setdefault("source", "public")
        if library.get("published_url"):
            library["funnel_url"] = funnel_url(library["article"], library["source"])
    libraries.extend(_guide_libraries())
    libraries.extend(_binder_libraries())
    libraries.extend(_wonderland_libraries())
    depot = _depot_library()
    if depot:
        libraries.append(depot)
    return {
        "root": str(root),
        "host": tailscale_host(),
        "network": "local home network / decentralised server network",
        "tiers": [{"id": tier, "label": TIER_LABELS[tier]} for tier in TIERS],
        "published_url": published_url(),
        "libraries": libraries,
        "count": len(libraries),
    }


def _catalogue_entry(**fields: Any) -> dict[str, Any]:
    tier = fields.setdefault("tier", "published-cloud")
    fields.setdefault("tier_label", TIER_LABELS[tier])
    fields.setdefault("read_only", True)
    fields.setdefault("source", "public")
    fields.setdefault("mirror_receipt", None)
    if tier == "published-cloud" and fields.get("article") and "published_url" not in fields:
        fields["published_url"] = published_url(fields["article"], fields["source"])
        fields["funnel_url"] = funnel_url(fields["article"], fields["source"])
    fields.setdefault("published_url", None)
    return fields


def _guide_libraries() -> list[dict[str, Any]]:
    """uCore/uCode user guides, manuals and repo documentation."""
    guides = (
        ("ucode-manual", "uCode User Guide", settings.udos_root / "uCode/docs/manual", "manual", "README.md"),
        ("ucode-docs", "uCode Documentation", settings.udos_root / "uCode/docs", "ucode-docs", ""),
        ("marksmith-docs", "MarkSmith Documentation", settings.udos_root / "MarkSmith/docs", "marksmith-docs", ""),
        ("sonic-manual", "Sonic Hardware Revival Guide", settings.udos_root / "SonicScrewdriver/docs/manual", "sonic", "README.md"),
    )
    entries = []
    for library_id, name, root, source, article in guides:
        if not root.is_dir():
            continue
        entries.append(_catalogue_entry(
            id=library_id, name=name, path=str(root), article=article or "README.md",
            source=source, documents=sum(1 for _ in root.rglob("*.md")),
            owner="Wizard", kind="guide",
        ))
    return entries


def _binder_libraries() -> list[dict[str, Any]]:
    """Vault/User binders; only the blog binder is published-cloud."""
    entries = []
    root = settings.vault_root
    if root.is_dir():
        for child in sorted(root.iterdir(), key=lambda p: p.name.lower()):
            if not child.is_dir() or child.name.startswith((".", "_")) or child.name in {"Memory", "Sandbox", "Trash", "index"}:
                continue
            tier = "published-cloud" if child.name == "agent-digital-blog" else "local-only"
            entries.append(_catalogue_entry(
                id=f"binder-{child.name}",
                name=f"{child.name.replace('-', ' ').title()} binder",
                path=str(child), article=f"{child.name}/", source="vault",
                documents=sum(1 for _ in child.rglob("*.md")),
                owner="Fred", kind="binder", tier=tier,
            ))
    return entries


def _wonderland_libraries() -> list[dict[str, Any]]:
    """Wonderland editions: udo.guide canonical, udo.place spatial mirror.

    External published-cloud entries; the local mirror is Public/editions,
    so editions stay readable offline from the home network.
    """
    local = settings.public_vault_root / "editions"
    documents = sum(1 for _ in local.rglob("*.md")) if local.is_dir() else 0
    return [
        _catalogue_entry(
            id="wonderland-udo-guide", name="Wonderland editions — udo.guide",
            path=str(local), article="editions/", source="public", documents=documents,
            owner="Wizard", kind="editions", external=True,
            published_url="https://udo.guide/editions/",
            funnel_url=funnel_url("editions/"),
            mirror_receipt=mirror_receipt("editions"),
        ),
        _catalogue_entry(
            id="wonderland-udo-place", name="Wonderland mirror — udo.place",
            path=str(local), article="editions/", source="public", documents=documents,
            owner="Wizard", kind="editions", external=True,
            published_url="https://udo.place/editions/",
            funnel_url=funnel_url("editions/"),
            mirror_receipt=mirror_receipt("editions"),
        ),
    ]


def offline_proof(article: str = "global-knowledge/") -> dict[str, Any]:
    """Prove the reader serves from the local mirror with cloud unreachable.

    The cloud URL is reported but never fetched: content, hash and receipt
    all come from the local mirror on this host, exactly as the reader
    behaves when the published-cloud copy cannot be reached.
    """
    rel = article.strip().lstrip("/") or "global-knowledge/"
    target = (settings.public_vault_root / rel).resolve()
    served = None
    if target.is_relative_to(settings.public_vault_root.resolve()):
        if target.is_dir():
            for name in ("README.md", "index.md"):
                if (target / name).is_file():
                    served = target / name
                    break
        elif target.is_file():
            served = target
    proof: dict[str, Any] = {
        "article": rel,
        "cloud_url": published_url(rel),
        "cloud_reachable": False,
        "cloud_simulated_unreachable": True,
        "served_from": "local-mirror" if served else None,
        "mirror_path": str(served) if served else None,
        "offline_ready": served is not None,
        "mirror_receipt": mirror_receipt(rel.split("/")[0]),
    }
    if served:
        content = served.read_text(encoding="utf-8", errors="replace")
        frontmatter, _ = parse_frontmatter(content)
        proof["bytes"] = len(content.encode())
        proof["sha256"] = hashlib.sha256(content.encode()).hexdigest()[:16]
        proof["tier"] = frontmatter.get("tier") or _LIBRARY_TIERS.get(rel.split("/")[0], "local-only")
    return proof
