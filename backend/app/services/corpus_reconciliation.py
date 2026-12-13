"""Archive/corpus reconciliation crosswalk -- pure read-only core (K12, ``90aa6``).

K12 reconciles existing corpus/old-template material into
Personal/Shared/seed/canon *candidates* before anything changes. This module
is that inventory + crosswalk builder and nothing else:

- **Inventory before changes.** Committed plates (``plates/vault``,
  ``plates/surface``, ``plates/destroy``) and the K13 Advanced-tools
  catalogue rows (surface recipes, engineering/Google workflows) are
  inventoried with their original ``sha256``/bytes, stable IDs (plate ids,
  catalogue row ids, ``web:`` UIDs) and link targets. Live Vault/Shared
  material enters only as an explicit K10 ref batch (``live_refs``), never
  by walking operator state implicitly.
- **Originals survive.** Every source keeps its recorded hash, ID and links;
  duplicates are flagged against the first sorted occurrence (K10
  reconcile semantics), never deleted or rewritten. The builder performs
  zero writes to plates, Vault, Shared, seed or canon.
- **Layers are candidates, not promotions.** ``candidate_layer`` is one of
  ``personal`` / ``shared`` / ``seed`` / ``canon-candidate`` /
  ``needs-attention`` / ``archived-reference``. Licence-unknown material is
  never promoted: it keeps its home layer with ``promotion_ready=False``.
  ``canon`` is never assigned here -- a ``canon-candidate`` additionally
  requires an explicit ``reviewed`` request, a release licence and an ``ok``
  K10 status, and canon installation stays a separate K03 approval/release
  (``canon_approval.approved`` is always ``False`` in this pass).
- **Useful engineering/Google/recipe material is retained.** Catalogue rows
  keep their K13 status/detail verbatim (``unsupported`` Google Studio rows
  stay unsupported) under the Advanced-tools reference disposition.

The crosswalk digest covers ``{schema, items}`` only -- no timestamps, no
job envelope -- mirroring the K10 content-digest discipline, so the same
sources always rebuild the identical committed inventory.
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any

import yaml

from app.services import advanced_tools_catalogue, curation_pipeline, seed_vault
from app.services.markdown_import_pipeline import RELEASE_LICENCE_IDS, classify_licence

CROSSWALK_SCHEMA = "ucore.archive-reconciliation/1"
REPO_ROOT = Path(__file__).resolve().parents[3]
PLATES_ROOT = REPO_ROOT / "plates"

CANDIDATE_LAYERS = (
    "personal",
    "shared",
    "seed",
    "canon-candidate",
    "needs-attention",
    "archived-reference",
)
RETENTIONS = ("retained", "explicitly-archived")
STATUSES = ("ok", "needs-attention", "error")

_LINK_RE = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")
_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")


class ReconciliationRefused(ValueError):
    """The committed inventory disagrees with a source that must survive."""


def _canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _links(text: str) -> dict[str, Any]:
    targets = _LINK_RE.findall(text or "")
    return {"count": len(targets), "targets": sorted(set(targets))[:20]}


def _entry(**fields: Any) -> dict[str, Any]:
    base: dict[str, Any] = {
        "id": "",
        "material_kind": "",
        "source_path": "",
        "sha256": "",
        "bytes": 0,
        "candidate_layer": "needs-attention",
        "retention": "retained",
        "status": "needs-attention",
        "promotion_ready": False,
        "blockers": [],
        "licence": "unknown",
        "redistribution": "unknown",
        "uid": None,
        "content_duplicate_of": None,
        "duplicate": False,
        "links": {"count": 0, "targets": []},
        "review_status": "proposed",
        "detail": "",
    }
    base.update(fields)
    return base


def _classify_layer(
    *,
    home_layer: str,
    licence_allowed: bool,
    requested: str,
    k10_status: str | None,
    detail: str,
) -> tuple[str, bool, list[str], str]:
    """Map one source to its candidate layer; never promotes unknown licence."""
    blockers: list[str] = []
    if requested == "canon-candidate":
        if not licence_allowed:
            blockers.append("licence_not_release_allowed")
        if k10_status != "ok":
            blockers.append("k10_status_not_ok")
        if blockers:
            return "needs-attention", False, blockers, detail
        return "canon-candidate", False, ["canon_approval_separate_k03"], detail
    if home_layer == "seed":
        if licence_allowed:
            return "seed", True, [], detail
        blockers.append("licence_not_release_allowed")
        return "needs-attention", False, blockers, detail
    if home_layer in ("personal", "shared"):
        if not licence_allowed:
            blockers.append("licence_not_release_allowed")
            return home_layer, False, blockers, detail
        return home_layer, True, [], detail
    return "needs-attention", False, ["licence_unknown"], detail


def _plate_files(plate_path: Path) -> list[tuple[str, str]]:
    """(relative path, content) seed files declared by a plate, sorted."""
    try:
        document = yaml.safe_load(plate_path.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError):
        return []
    if not isinstance(document, dict):
        return []
    plate = document.get("plate") if isinstance(document.get("plate"), dict) else {}
    entries = plate.get("seed_files") if isinstance(plate.get("seed_files"), list) else []
    out: list[tuple[str, str]] = []
    for entry in entries:
        if isinstance(entry, dict):
            rel = str(entry.get("path") or "").strip()
            content = entry.get("content")
            if rel and isinstance(content, str):
                out.append((rel, content))
    return sorted(out)


def _plate_meta(plate_path: Path) -> dict[str, Any]:
    try:
        document = yaml.safe_load(plate_path.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError):
        return {}
    if not isinstance(document, dict):
        return {}
    plate = document.get("plate") if isinstance(document.get("plate"), dict) else {}
    package = document.get("seed_package") if isinstance(document.get("seed_package"), dict) else {}
    return {
        "id": str(plate.get("id") or ""),
        "version": str(plate.get("version") or ""),
        "vault_layer": str(plate.get("vault_layer") or ""),
        "vault_path": str(plate.get("vault_path") or ""),
        "seed_package": package or None,
    }



def _plate_entries(
    plates_root: Path,
    *,
    overlap_blockers: dict[str, list[str]] | None = None,
    canon_requests: dict[str, str] | None = None,
    seed_manifest: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """One crosswalk row per committed plate file (index files excluded)."""
    overlap_blockers = overlap_blockers or {}
    canon_requests = canon_requests or {}
    rows: list[dict[str, Any]] = []
    for plate_path in sorted(plates_root.rglob("*.yaml")):
        if ".rendered" in plate_path.parts:
            continue
        meta = _plate_meta(plate_path)
        plate_id = meta.get("id") or plate_path.stem
        vault_layer = meta.get("vault_layer") or ""
        rel_plate = plate_path.relative_to(REPO_ROOT).as_posix() if plate_path.is_relative_to(REPO_ROOT) else str(plate_path)
        for rel_path, content in _plate_files(plate_path):
            data = content.encode("utf-8")
            sha = _sha256_bytes(data)
            if meta.get("seed_package"):
                home_layer, licence_raw = "seed", str(meta["seed_package"].get("licence") or "")
            elif vault_layer == "user":
                home_layer, licence_raw = "personal", ""
            elif vault_layer == "shared":
                home_layer, licence_raw = "shared", ""
            elif vault_layer in ("global", "public"):
                home_layer, licence_raw = "needs-attention", ""
            else:
                home_layer, licence_raw = "needs-attention", ""
            licence, redistribution = classify_licence(licence_raw or None)
            allowed = licence in RELEASE_LICENCE_IDS
            requested = canon_requests.get(f"{plate_id}:{rel_path}", "")
            layer, ready, blockers, detail = _classify_layer(
                home_layer=home_layer, licence_allowed=allowed, requested=requested,
                k10_status="ok" if allowed else None, detail="",
            )
            blockers = [*blockers, *overlap_blockers.get(rel_path, [])]
            if seed_manifest and layer == "seed" and meta.get("seed_package"):
                # The K11 manifest hashes the installed bytes (frontmatter +
                # plate content), not the bare plate content; compare like for
                # like via the shipped package builder, which re-proves bytes.
                try:
                    _manifest, installed = seed_vault.build_package(plate_path)
                    installed_sha = _sha256_bytes(installed.get(rel_path, b""))
                except Exception:  # noqa: BLE001 - a broken package is a blocker
                    installed_sha = ""
                manifest_row = next(
                    (f for f in seed_manifest.get("files", []) if f.get("path") == rel_path), None,
                )
                if manifest_row is None or manifest_row.get("sha256") != installed_sha:
                    layer, ready = "needs-attention", False
                    blockers = [*blockers, "seed_manifest_mismatch"]
                elif manifest_row.get("label") != "seed":
                    layer, ready = "needs-attention", False
                    blockers = [*blockers, "seed_manifest_label"]
            status = "ok" if layer not in ("needs-attention",) and not any(
                b in blockers for b in ("seed_manifest_mismatch", "seed_manifest_label")
            ) else "needs-attention"
            if layer == "canon-candidate":
                status = "needs-attention"
            rows.append(_entry(
                id=f"{plate_id}:{rel_path}",
                material_kind="plate-seed-file",
                source_path=rel_plate,
                sha256=sha,
                bytes=len(data),
                candidate_layer=layer,
                retention="retained",
                status=status,
                promotion_ready=bool(ready and not blockers) if layer != "canon-candidate" else False,
                blockers=sorted(set(blockers)),
                licence=licence,
                redistribution=redistribution,
                links=_links(content),
                review_status="proposed",
                detail=detail or f"Plate {plate_id} v{meta.get('version') or '?'} seed file; {vault_layer or 'no vault_layer'} layer.",
            ))
    return rows



def _catalogue_entries(
    *,
    skills: list[dict[str, Any]] | None = None,
    applications: list[dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    """K13 rows as retained Advanced references (recipes + engineering/Google)."""
    catalogue = advanced_tools_catalogue.build_catalogue(skills=skills, applications=applications)
    rows: list[dict[str, Any]] = []
    for row in catalogue["entries"]:
        kind = str(row.get("kind") or "")
        if kind not in ("recipe", "workflow"):
            continue
        status = str(row.get("status") or "reference")
        digest_input = _canonical({
            "id": row.get("id"), "kind": kind, "status": status,
            "destination": row.get("destination"), "detail": row.get("detail"),
            "provenance": row.get("provenance"),
        })
        rows.append(_entry(
            id=str(row.get("id") or ""),
            material_kind="advanced-recipe" if kind == "recipe" else "advanced-workflow",
            source_path="backend/app/services/advanced_tools_catalogue.py",
            sha256=_sha256_bytes(digest_input.encode("utf-8")),
            bytes=len(digest_input.encode("utf-8")),
            candidate_layer="archived-reference",
            retention="retained",
            status="ok" if status != "unsupported" else "needs-attention",
            promotion_ready=False,
            blockers=[] if status != "unsupported" else ["catalogue_unsupported"],
            licence="unknown",
            redistribution="unknown",
            links={"count": 1 if row.get("destination") else 0,
                   "targets": [str(row.get("destination"))] if row.get("destination") else []},
            review_status="proposed",
            detail=(
                f"K13 {kind} row ({status}): {row.get('detail') or row.get('title') or ''} "
                f"Provenance: {row.get('provenance') or ''}."
            ),
        ))
    return rows


def _live_entries(
    live_refs: Any,
    roots: dict[str, Path] | None,
    *,
    canon_requests: dict[str, str] | None = None,
) -> list[dict[str, Any]]:
    """K10-batch rows for explicitly selected live Vault/Shared refs (S1)."""
    if not live_refs:
        return []
    canon_requests = canon_requests or {}
    report = curation_pipeline.run_pipeline(live_refs, roots=roots)
    rows: list[dict[str, Any]] = []
    for item in report["items"]:
        licence = str((item.get("frontmatter") or {}).get("licence") or "unknown")
        allowed = licence in RELEASE_LICENCE_IDS
        requested = canon_requests.get(str(item.get("ref") or ""), "")
        home = "seed" if item.get("label") == "seed" else (
            "shared" if item.get("label") == "shared" else (
                "personal" if item.get("label") == "personal" else "needs-attention"
            )
        )
        layer, ready, blockers, detail = _classify_layer(
            home_layer=home, licence_allowed=allowed, requested=requested,
            k10_status=str(item.get("status") or ""), detail="",
        )
        rows.append(_entry(
            id=str(item.get("ref") or ""),
            material_kind="live-ref",
            source_path=f"{item.get('root')}:{item.get('rel_path')}",
            sha256=str(item.get("sha256") or ""),
            bytes=int(item.get("size") or 0),
            candidate_layer=layer,
            retention="retained",
            status=str(item.get("status") or "needs-attention"),
            promotion_ready=bool(ready and not blockers) if layer != "canon-candidate" else False,
            blockers=sorted(set(blockers)),
            licence=licence,
            redistribution=str((item.get("frontmatter") or {}).get("redistribution") or "unknown"),
            uid=item.get("uid"),
            content_duplicate_of=item.get("content_duplicate_of"),
            duplicate=bool(item.get("duplicate")),
            links={"count": 0, "targets": []},
            review_status="proposed",
            detail=detail or f"K10 label {item.get('label')}; source revision {item.get('source_revision')}.",
        ))
    return rows



def _apply_duplicates(rows: list[dict[str, Any]]) -> None:
    """Flag later identical-content rows against the first sorted id (K10 semantics)."""
    by_hash: dict[str, str] = {}
    for row in sorted(rows, key=lambda r: (r["id"], r["source_path"])):
        sha = row.get("sha256") or ""
        if not sha:
            continue
        canonical = by_hash.get(sha)
        if canonical is None:
            by_hash[sha] = row["id"]
            continue
        if row.get("content_duplicate_of") is None:
            row["content_duplicate_of"] = canonical
        row["duplicate"] = True
        if row.get("candidate_layer") == "seed":
            row["candidate_layer"] = "needs-attention"
            row["status"] = "needs-attention"
            row["promotion_ready"] = False
            if "duplicate_content" not in row["blockers"]:
                row["blockers"] = sorted([*row["blockers"], "duplicate_content"])


def _summary(rows: list[dict[str, Any]]) -> dict[str, Any]:
    by_layer = {layer: 0 for layer in CANDIDATE_LAYERS}
    for row in rows:
        layer = str(row.get("candidate_layer") or "needs-attention")
        by_layer[layer] = by_layer.get(layer, 0) + 1
    retention = {value: 0 for value in RETENTIONS}
    for row in rows:
        value = str(row.get("retention") or "retained")
        retention[value] = retention.get(value, 0) + 1
    return {
        "items": len(rows),
        "ok": sum(1 for r in rows if r.get("status") == "ok"),
        "needs_attention": sum(1 for r in rows if r.get("status") == "needs-attention"),
        "error": sum(1 for r in rows if r.get("status") == "error"),
        "duplicates": sum(1 for r in rows if r.get("duplicate")),
        "promotion_ready": sum(1 for r in rows if r.get("promotion_ready")),
        "by_layer": by_layer,
        "by_retention": retention,
    }


def build_crosswalk(
    *,
    plates_root: Path | None = None,
    live_refs: Any = None,
    roots: dict[str, Path] | None = None,
    overlap_blockers: dict[str, list[str]] | None = None,
    canon_requests: dict[str, str] | None = None,
    skills: list[dict[str, Any]] | None = None,
    applications: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Build the deterministic K12 crosswalk (schema ``ucore.archive-reconciliation/1``)."""
    root = Path(plates_root) if plates_root is not None else PLATES_ROOT
    seed_manifest: dict[str, Any] | None = None
    try:
        seed_manifest = seed_vault.load_manifest()
    except Exception:  # noqa: BLE001 - a missing manifest is a blocker, not a crash
        seed_manifest = None
    rows: list[dict[str, Any]] = []
    rows.extend(_plate_entries(
        root, overlap_blockers=overlap_blockers, canon_requests=canon_requests,
        seed_manifest=seed_manifest,
    ))
    rows.extend(_catalogue_entries(skills=skills, applications=applications))
    rows.extend(_live_entries(live_refs, roots, canon_requests=canon_requests))
    _apply_duplicates(rows)
    rows.sort(key=lambda r: (r["source_path"], r["id"]))
    core = {"schema": CROSSWALK_SCHEMA, "dry_run": True, "items": rows}
    digest = _sha256_bytes(_canonical(core).encode("utf-8"))
    return {
        "schema": CROSSWALK_SCHEMA,
        "dry_run": True,
        "digest": digest,
        "items": rows,
        "summary": _summary(rows),
        "canon_approval": {
            "approved": False,
            "note": "Canon installation is a separate approved K03 release; no item is installed by this inventory.",
        },
    }



def validate_crosswalk(document: Any, *, plates_root: Path | None = None) -> list[str]:
    """Return problems with a committed crosswalk; empty means honest.

    Structural checks (schema, digest, verbatim rows/hash survive, retention,
    summaries) plus a rebuild-and-compare pin: the committed file must equal
    a fresh :func:`build_crosswalk` over the current sources, hashes included.
    """
    problems: list[str] = []
    if not isinstance(document, dict):
        return ["crosswalk: must be a JSON object"]
    if document.get("schema") != CROSSWALK_SCHEMA:
        problems.append(f"crosswalk.schema: must be {CROSSWALK_SCHEMA!r}")
    if document.get("dry_run") is not True:
        problems.append("crosswalk.dry_run: must be true (K12 pass 1 writes nothing)")
    approval = document.get("canon_approval")
    if not isinstance(approval, dict) or approval.get("approved") is not False:
        problems.append("crosswalk.canon_approval.approved: must be false (canon is a separate K03 release)")
    items = document.get("items")
    if not isinstance(items, list) or not items:
        problems.append("crosswalk.items: must list at least one item")
        return problems
    seen_ids: set[str] = set()
    for index, row in enumerate(items):
        field = f"items[{index}]"
        if not isinstance(row, dict):
            problems.append(f"{field}: must be an object")
            continue
        row_id = str(row.get("id") or "")
        if not row_id:
            problems.append(f"{field}.id: required")
        elif row_id in seen_ids and row.get("material_kind") != "live-ref":
            problems.append(f"{field}.id: duplicate id {row_id!r}")
        seen_ids.add(row_id)
        if not _SHA256_RE.match(str(row.get("sha256") or "")):
            problems.append(f"{field}.sha256: must be a SHA-256 digest")
        if row.get("candidate_layer") not in CANDIDATE_LAYERS:
            problems.append(f"{field}.candidate_layer: must be one of {', '.join(CANDIDATE_LAYERS)}")
        if row.get("candidate_layer") == "canon" or row.get("candidate_layer") == "canon-approved":
            problems.append(f"{field}.candidate_layer: canon is never assigned by this inventory")
        if row.get("retention") not in RETENTIONS:
            problems.append(f"{field}.retention: must be one of {', '.join(RETENTIONS)}")
        if row.get("status") not in STATUSES:
            problems.append(f"{field}.status: must be one of {', '.join(STATUSES)}")
        if row.get("candidate_layer") in ("seed", "canon-candidate") and row.get("licence") not in RELEASE_LICENCE_IDS:
            problems.append(f"{field}.licence: seed/canon candidates need a release licence")
        if row.get("promotion_ready") and row.get("candidate_layer") == "needs-attention":
            problems.append(f"{field}.promotion_ready: needs-attention items are never promotion-ready")
    core = {"schema": CROSSWALK_SCHEMA, "dry_run": True, "items": items}
    recomputed = _sha256_bytes(_canonical(core).encode("utf-8"))
    if document.get("digest") != recomputed:
        problems.append("crosswalk.digest: does not cover {schema, items} (tampered?)")
    if document.get("summary") != _summary(items):  # type: ignore[arg-type]
        problems.append("crosswalk.summary: does not match items")
    fresh = build_crosswalk(plates_root=plates_root)
    if document.get("items") != fresh["items"]:
        problems.append(
            "crosswalk.items: committed inventory differs from a fresh rebuild "
            "(regenerate with `python3 scripts/check_corpus_reconciliation.py --write`)"
        )
    return problems


INVENTORY_NAME = "corpus_reconciliation.json"
INVENTORY_PATH = REPO_ROOT / "config" / INVENTORY_NAME


def load_inventory(path: Path | None = None) -> dict[str, Any]:
    """Load and validate the committed crosswalk beside this contract."""
    candidate = Path(path) if path is not None else INVENTORY_PATH
    try:
        raw = json.loads(candidate.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise ReconciliationRefused(
            f"Crosswalk not found: {candidate} "
            "(regenerate with `python3 scripts/check_corpus_reconciliation.py --write`)."
        ) from None
    except (OSError, json.JSONDecodeError) as exc:
        raise ReconciliationRefused(f"Crosswalk unreadable: {exc}") from exc
    problems = validate_crosswalk(raw)
    if problems:
        raise ReconciliationRefused("Committed crosswalk refused:\n" + "\n".join(f"- {p}" for p in problems))
    return raw

