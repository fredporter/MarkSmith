"""One catalogue API (SnackMachine boundary).

Merged 2026-12-18 from catalogue_api, app_runs_api, extensions_api and
catalog: reviewed application catalogue + isolated app runs, extension /
capability preflight, spatial catalog entries, and the installed-apps
inventory. URLs are unchanged; this module is the single registration
point (``register_catalogue_routes``).
"""

from __future__ import annotations

import asyncio
import json
import logging
import uuid
from pathlib import Path
from typing import Any, List

from aiohttp import web

from app.core.settings import settings
from app.extensions.registry import registry
from app.secret.store import get_store
from app.services.app_catalogue import installer, resolver
from app.services.app_catalogue.adoption import AdoptionRefused, adopt_run_output
from app.services.app_catalogue.manifest import (
    AppCatalogueError,
    catalogue_path,
    find_entry,
    load_catalogue,
)
from app.services.app_catalogue.runs import AppRunRefused, get_app_run_queue
from app.services.catalog import CatalogEntry, CatalogService, EntryType, SpatialUID
from app.tools.registry import check_tool

log = logging.getLogger("ucore.api.catalogue")

CAPABILITY = "manage_applications"
FORBIDDEN = "Managing installed applications requires an administrator profile."
CATALOGUE_PATH: Path | None = None


def _has_capability() -> bool:
    """Read the capability lazily so profile switches and tests take effect."""
    from app.services.identity import has_publishing_capability

    return has_publishing_capability(CAPABILITY)


def _forbidden() -> web.Response:
    return web.json_response({"error": FORBIDDEN}, status=403)


def _catalogue() -> dict[str, Any]:
    return load_catalogue(CATALOGUE_PATH if CATALOGUE_PATH is not None else catalogue_path())


def _entry(app_id: str) -> dict[str, Any] | None:
    return find_entry(_catalogue(), app_id)


def _error(exc: Exception) -> web.Response:
    if isinstance(exc, PermissionError):
        return web.json_response({"error": str(exc)}, status=403)
    if isinstance(
        exc,
        (
            installer.AppVerificationFailed,
            installer.AppRollbackUnavailable,
            installer.AppInstallError,
        ),
    ):
        return web.json_response({"error": str(exc)}, status=409)
    if isinstance(exc, AppCatalogueError):
        return web.json_response({"error": str(exc)}, status=400)
    log.error("Catalogue request failed: %s", exc)
    return web.json_response({"error": str(exc)}, status=500)


def _unknown(app_id: str) -> web.Response:
    return web.json_response(
        {"error": f"'{app_id}' is not in the reviewed app catalogue."}, status=404
    )


async def _installed_ollama_models() -> list[dict[str, Any]] | None:
    """Installed Ollama models for the resolver, or None when Ollama is down.

    ``None`` is the resolver's "no evidence" signal (missing-runtime); an
    empty list would falsely read as "Ollama up, model absent". Discovery
    goes through the one read model (``local_assistant.inventory``) so the
    catalogue, the library and the status endpoint never disagree.
    """
    try:
        from app.services.local_assistant import inventory

        state = await inventory()
    except Exception:  # noqa: BLE001 - Ollama down is a state, not an error here
        return None
    return [
        {"name": str(m.get("name", "")), "digest": m.get("digest")}
        for m in state.get("models", [])
        if m.get("name")
    ]


async def _described(entry: dict[str, Any], installed_models: Any = None) -> dict[str, Any]:
    """One entry with what this host reports about it."""
    evaluation = await asyncio.to_thread(
        resolver.evaluate, entry, installed_models=installed_models
    )
    return {**entry, **evaluation}


async def handle_catalogue(request: web.Request) -> web.Response:
    """GET /api/catalogue?type= — every entry with its resolved state."""
    try:
        catalogue = _catalogue()
        app_type = request.query.get("type")
        entries = catalogue["entries"]
        if app_type:
            known = {entry["type"] for entry in entries}
            if app_type not in known:
                return web.json_response(
                    {
                        "error": (
                            f"type: '{app_type}' is not one of {', '.join(sorted(known))}"
                        )
                    },
                    status=400,
                )
            entries = [entry for entry in entries if entry["type"] == app_type]
        rows = []
        installed_models = await _installed_ollama_models()
        for entry in entries:
            rows.append(await _described(entry, installed_models))
    except AppCatalogueError as exc:
        return _error(exc)
    return web.json_response(
        {
            "schema": catalogue["schema"],
            "reviewed": catalogue["reviewed"],
            "owner": catalogue["owner"],
            "entries": rows,
            "count": len(rows),
        }
    )


async def handle_catalogue_entry(request: web.Request) -> web.Response:
    """GET /api/catalogue/{id} — one entry with its state and install record."""
    app_id = request.match_info.get("id", "").strip()
    try:
        entry = _entry(app_id)
        if entry is None:
            return _unknown(app_id)
        described = await _described(entry, await _installed_ollama_models())
        described["installed"] = await asyncio.to_thread(installer.status, entry)
    except AppCatalogueError as exc:
        return _error(exc)
    return web.json_response(described)
async def handle_catalogue_install(request: web.Request) -> web.Response:
    """POST /api/catalogue/{id}/install — stage, verify and activate one release."""
    if not _has_capability():
        return _forbidden()
    app_id = request.match_info.get("id", "").strip()
    # Optional explicit Mission link for the attempt/install receipt (A07).
    mission_id = None
    try:
        body = await request.json()
    except Exception:  # noqa: BLE001 - bodyless installs remain valid
        body = None
    if isinstance(body, dict) and body.get("mission_id") is not None:
        raw_mission = body["mission_id"]
        if not isinstance(raw_mission, str) or not raw_mission.strip():
            return web.json_response({"error": "Invalid mission ID"}, status=400)
        mission_id = raw_mission.strip()
        try:
            import uuid

            uuid.UUID(mission_id)
        except ValueError:
            return web.json_response({"error": "Invalid mission ID"}, status=400)
    try:
        entry = _entry(app_id)
        if entry is None:
            return _unknown(app_id)
        result = await asyncio.to_thread(installer.install, entry, mission_id=mission_id)
    except Exception as exc:  # noqa: BLE001 - mapped to a status by _error
        return _error(exc)
    return web.json_response({"success": True, **result})


async def handle_catalogue_verify(request: web.Request) -> web.Response:
    """POST /api/catalogue/{id}/verify — re-hash the active payload."""
    if not _has_capability():
        return _forbidden()
    app_id = request.match_info.get("id", "").strip()
    try:
        entry = _entry(app_id)
        if entry is None:
            return _unknown(app_id)
        report = await asyncio.to_thread(installer.verify, entry)
    except Exception as exc:  # noqa: BLE001 - mapped to a status by _error
        return _error(exc)
    return web.json_response({"success": True, **report})


async def handle_catalogue_rollback(request: web.Request) -> web.Response:
    """POST /api/catalogue/{id}/rollback — restore the recorded previous version."""
    if not _has_capability():
        return _forbidden()
    app_id = request.match_info.get("id", "").strip()
    try:
        entry = _entry(app_id)
        if entry is None:
            return _unknown(app_id)
        result = await asyncio.to_thread(installer.rollback, entry)
    except Exception as exc:  # noqa: BLE001 - mapped to a status by _error
        return _error(exc)
    return web.json_response({"success": True, **result})


async def handle_catalogue_preview(request: web.Request) -> web.Response:
    """GET /api/catalogue/{id}/preview — read-only install preview (A03/C06)."""
    app_id = request.match_info.get("id", "").strip()
    try:
        entry = _entry(app_id)
        if entry is None:
            return _unknown(app_id)
        report = await asyncio.to_thread(installer.preview, entry)
    except AppCatalogueError as exc:
        return _error(exc)
    return web.json_response(report)


async def handle_catalogue_delete(request: web.Request) -> web.Response:
    """DELETE /api/catalogue/{id} — data-preserving uninstall (A03/C06).

    Depot applications: the install tree is moved aside with a receipt and
    user output (run dirs, Binder documents, the Depot artifact) is never
    touched. Host-provided/skill entries have no staged copy to remove and
    keep the honest 501 refusal.
    """
    if not _has_capability():
        return _forbidden()
    app_id = request.match_info.get("id", "").strip()
    try:
        entry = _entry(app_id)
        if entry is None:
            return _unknown(app_id)
        result = await asyncio.to_thread(installer.uninstall, entry)
    except installer.AppUninstallRefused as exc:
        refusal = installer.refuse_removal(entry)
        return web.json_response(
            {"success": False, "status": "not-implemented", **refusal, "error": str(exc)},
            status=501,
        )
    except AppCatalogueError as exc:
        return _error(exc)
    return web.json_response({"success": True, **result})


# ── App runs ──


def _queue(request: web.Request) -> Any:
    try:
        queue = request.app.get("app_run_queue")
    except Exception:  # noqa: BLE001 - mocked requests in tests
        queue = None
    return queue or get_app_run_queue()


def _validated_mission(body: Any) -> str | None | web.Response:
    if not isinstance(body, dict) or body.get("mission_id") is None:
        return None
    raw = body["mission_id"]
    if not isinstance(raw, str) or not raw.strip():
        return web.json_response({"error": "Invalid mission ID"}, status=400)
    mission_id = raw.strip()
    try:
        uuid.UUID(mission_id)
    except ValueError:
        return web.json_response({"error": "Invalid mission ID"}, status=400)
    return mission_id


def _unknown_run(run_id: str) -> web.Response:
    return web.json_response({"error": f"App run '{run_id}' was not found."}, status=404)


async def _json_body(request: web.Request) -> dict[str, Any]:
    try:
        body = await request.json()
    except Exception:  # noqa: BLE001 - bodyless posts remain valid where allowed
        return {}
    return body if isinstance(body, dict) else {}


async def handle_create_run(request: web.Request) -> web.Response:
    """POST /api/catalogue/{id}/runs — 202 + run, or 409 when not runnable."""
    if not _has_capability():
        return _forbidden()
    app_id = request.match_info.get("id", "").strip()
    body = await _json_body(request)
    mission_id = _validated_mission(body)
    if isinstance(mission_id, web.Response):
        return mission_id
    entry = _entry(app_id)
    if entry is None:
        return _unknown(app_id)
    try:
        job = await _queue(request).enqueue(
            app_id, inputs=body.get("inputs"), mission_id=mission_id
        )
    except AppRunRefused as exc:
        return web.json_response({"error": str(exc)}, status=409)
    except ValueError as exc:
        return web.json_response({"error": str(exc)}, status=409)
    return web.json_response({**job, "run_id": job["id"]}, status=202)


async def handle_list_runs(request: web.Request) -> web.Response:
    """GET /api/catalogue/{id}/runs — runs for one app (newest first)."""
    app_id = request.match_info.get("id", "").strip()
    if _entry(app_id) is None:
        return _unknown(app_id)
    try:
        limit = max(1, min(int(request.query.get("limit", "50")), 500))
    except ValueError:
        return web.json_response({"error": "limit must be an integer"}, status=400)
    jobs = _queue(request).list_jobs(app_id=app_id, limit=limit)
    return web.json_response({"runs": jobs, "jobs": jobs, "count": len(jobs)})


async def handle_get_run(request: web.Request) -> web.Response:
    """GET /api/catalogue/{id}/runs/{run_id} — one run with its receipt."""
    app_id = request.match_info.get("id", "").strip()
    run_id = request.match_info.get("run_id", "").strip()
    if _entry(app_id) is None:
        return _unknown(app_id)
    job = _queue(request).get(run_id)
    if job is None or job.get("app_id") != app_id:
        return _unknown_run(run_id)
    return web.json_response(job)


async def handle_run_logs(request: web.Request) -> web.Response:
    """GET /api/catalogue/{id}/runs/{run_id}/logs?tail=|offset=&wait= — scrubbed logs.

    Plain read: last ``tail`` lines (bounded). Streaming read: ``offset``
    returns every line from that index onward; adding ``wait=<seconds>``
    long-polls until new lines arrive, the run turns terminal, or the wait
    elapses. Responses carry ``total_lines``/``next_offset`` for resume.
    """
    app_id = request.match_info.get("id", "").strip()
    run_id = request.match_info.get("run_id", "").strip()
    if _entry(app_id) is None:
        return _unknown(app_id)
    queue = _queue(request)
    job = queue.get(run_id)
    if job is None or job.get("app_id") != app_id:
        return _unknown_run(run_id)
    try:
        tail = int(request.query.get("tail", "200"))
        offset = int(request.query["offset"]) if "offset" in request.query else None
        wait = float(request.query.get("wait", "0"))
    except ValueError:
        return web.json_response({"error": "tail, offset and wait must be numbers"}, status=400)
    if offset is not None and wait > 0:
        return web.json_response(await queue.follow_logs(run_id, offset=offset, timeout=wait))
    return web.json_response(queue.read_logs(run_id, tail=tail, offset=offset))


async def handle_cancel_run(request: web.Request) -> web.Response:
    """POST /api/catalogue/{id}/runs/{run_id}/cancel — kill TERM then KILL."""
    if not _has_capability():
        return _forbidden()
    app_id = request.match_info.get("id", "").strip()
    run_id = request.match_info.get("run_id", "").strip()
    if _entry(app_id) is None:
        return _unknown(app_id)
    try:
        job = await _queue(request).cancel(run_id)
    except KeyError:
        return _unknown_run(run_id)
    if job.get("app_id") != app_id:
        return _unknown_run(run_id)
    return web.json_response(job)


async def handle_retry_run(request: web.Request) -> web.Response:
    """POST /api/catalogue/{id}/runs/{run_id}/retry — explicit retry only."""
    if not _has_capability():
        return _forbidden()
    app_id = request.match_info.get("id", "").strip()
    run_id = request.match_info.get("run_id", "").strip()
    if _entry(app_id) is None:
        return _unknown(app_id)
    try:
        job = await _queue(request).retry(run_id)
    except KeyError:
        return _unknown_run(run_id)
    except ValueError as exc:
        return web.json_response({"error": str(exc)}, status=409)
    if job.get("app_id") != app_id:
        return _unknown_run(run_id)
    return web.json_response(job)


async def handle_adopt_run(request: web.Request) -> web.Response:
    """POST /api/catalogue/{id}/runs/{run_id}/adopt — link output to a Binder.

    Body: ``{"binder_id": "<id>"}``. Copies the completed run's verified
    outputs into the Binder's documents dir and records provenance; repeating
    the same adoption reports ``already_adopted`` per file instead of
    duplicating bytes.
    """
    if not _has_capability():
        return _forbidden()
    app_id = request.match_info.get("id", "").strip()
    run_id = request.match_info.get("run_id", "").strip()
    if _entry(app_id) is None:
        return _unknown(app_id)
    body = await _json_body(request)
    binder_id = str(body.get("binder_id") or "").strip()
    if not binder_id:
        return web.json_response({"error": "binder_id is required"}, status=400)
    try:
        result = adopt_run_output(
            _queue(request), app_id=app_id, run_id=run_id, binder_id=binder_id
        )
    except AdoptionRefused as exc:
        message = str(exc)
        status = 404 if "was not found" in message else 409
        return web.json_response({"error": message}, status=status)
    except FileNotFoundError as exc:
        return web.json_response({"error": str(exc)}, status=404)
    except ValueError as exc:
        return web.json_response({"error": str(exc)}, status=409)
    return web.json_response(result, status=201)


# ── Extensions / capabilities ──


_DEFAULT_CAPABILITY_REQ_FILE = (
    Path(__file__).resolve().parents[3] / "config" / "capability_requirements.json"
)


def _load_user_vars() -> dict[str, Any]:
    path = settings.data_dir / "variables.json"
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}
    return data if isinstance(data, dict) else {}


CONSOLIDATED_REPOS: frozenset[str] = frozenset({"uFlow", "uKnowledge"})


def _load_capability_requirements() -> tuple[dict[str, Any], str]:
    override = settings.config_dir / "capability_requirements.json"
    source = override if override.exists() else _DEFAULT_CAPABILITY_REQ_FILE
    if not source.exists():
        return {}, str(source)
    try:
        data = json.loads(source.read_text(encoding="utf-8"))
    except Exception:
        return {}, str(source)
    if not isinstance(data, dict):
        return {}, str(source)
    # Automatically migrate/clean up consolidated repos from requirements (including user overrides)
    for spec in data.values():
        if isinstance(spec, dict) and isinstance(spec.get("repos"), list):
            spec["repos"] = [r for r in spec["repos"] if str(r) not in CONSOLIDATED_REPOS]
    # Local workflow CRUD is owned by the loaded uFlow extension. Git is only
    # needed by explicit developer/publishing operations, including on hosts
    # with an older requirements override.
    workflow = data.get("workflow.run")
    if isinstance(workflow, dict) and isinstance(workflow.get("tools"), list):
        workflow["tools"] = [tool for tool in workflow["tools"] if tool != "git"]
    return data, str(source)


def _repair_item(kind: str, item_id: str, details: str, action: str) -> dict[str, str]:
    return {
        "kind": kind,
        "id": item_id,
        "details": details,
        "action": action,
    }


async def handle_extensions_status(_request: web.Request) -> web.Response:
    """GET /api/extensions/status — extension registry health summary."""
    status = registry.status()
    return web.json_response(status)


async def _evaluate_capability(
    capability: str,
    reqs: dict[str, Any],
    source: str,
) -> tuple[dict[str, Any], int]:
    """Evaluate one capability and return payload + HTTP status."""
    spec = reqs.get(capability)
    if not isinstance(spec, dict):
        payload = {
            "capability": capability,
            "ready": False,
            "repair_required": True,
            "error": "No capability requirements found",
            "requirements_source": source,
            "repair": [
                _repair_item(
                    "config",
                    "capability_requirements",
                    f"Missing requirements entry for capability '{capability}'",
                    "Add capability entry to capability_requirements.json",
                ),
            ],
        }
        return payload, 412

    repair: list[dict[str, str]] = []

    # Extensions
    ext_reqs = spec.get("extensions", [])
    if isinstance(ext_reqs, list):
        status = registry.status()
        ext_loaded = {e.get("id"): bool(e.get("loaded")) for e in status.get("extensions", []) if isinstance(e, dict)}
        ext_known = set(ext_loaded.keys())
        for ext_id in ext_reqs:
            ext_id = str(ext_id)
            if ext_id not in ext_known:
                repair.append(_repair_item(
                    "extension",
                    ext_id,
                    "Extension is not registered",
                    "Install/enable extension manifest and restart uCore",
                ))
            elif not ext_loaded.get(ext_id, False):
                repair.append(_repair_item(
                    "extension",
                    ext_id,
                    "Extension is registered but not loaded",
                    "Inspect /api/extensions/status errors and fix dependency/import issues",
                ))

    # Tools
    tool_reqs = spec.get("tools", [])
    if isinstance(tool_reqs, list):
        for tool_id in tool_reqs:
            tool_id = str(tool_id)
            result = await check_tool(tool_id)
            ok = False
            if isinstance(result, dict):
                ok = bool(result.get("installed") or result.get("available") or result.get("ok"))
            else:
                # pydantic model fallback
                ok = bool(getattr(result, "installed", False) or getattr(result, "available", False))
            if not ok:
                probe_error = result.get("error", "") if isinstance(result, dict) else getattr(result, "error", "")
                repair_action = result.get("repair_action", "") if isinstance(result, dict) else getattr(result, "repair_action", "")
                repair.append(_repair_item(
                    "tool",
                    tool_id,
                    probe_error or "Required tool is not available on this machine",
                    repair_action or f"Install tool '{tool_id}' and rerun preflight",
                ))

    # Repos
    repo_reqs = spec.get("repos", [])
    if isinstance(repo_reqs, list):
        for repo in repo_reqs:
            repo = str(repo)
            repo_path = settings.udos_root / repo
            if not repo_path.exists():
                repair.append(_repair_item(
                    "repo",
                    repo,
                    f"Required repository not found at {repo_path}",
                    f"Clone/install repo '{repo}' into {settings.udos_root}",
                ))

    # Variables
    var_reqs = spec.get("variables", [])
    user_vars = _load_user_vars()
    if isinstance(var_reqs, list):
        for var in var_reqs:
            var = str(var)
            val = user_vars.get(var)
            if val is None or str(val).strip() == "":
                repair.append(_repair_item(
                    "variable",
                    var,
                    "Required variable is missing",
                    f"Set {var} via PUT /api/variables/user",
                ))

    # Secrets
    secret_reqs = spec.get("secrets", [])
    store = get_store()
    if isinstance(secret_reqs, list):
        for secret_name in secret_reqs:
            secret_name = str(secret_name)
            if not store.get(secret_name):
                repair.append(_repair_item(
                    "secret",
                    secret_name,
                    "Required secret is missing",
                    f"Set {secret_name} via /api/secrets or environment sync",
                ))

    ready = len(repair) == 0
    payload = {
        "capability": capability,
        "ready": ready,
        "repair_required": not ready,
        "requirements_source": source,
        "repair": repair,
    }
    return payload, 200 if ready else 412


async def handle_capability_preflight(request: web.Request) -> web.Response:
    """GET /api/capabilities/{capability}/preflight — strict readiness check.

    Returns repair_required=true when any prerequisite is missing.
    """
    capability = request.match_info.get("capability", "").strip()
    if not capability:
        return web.json_response({"error": "capability is required"}, status=400)

    reqs, source = _load_capability_requirements()
    payload, status = await _evaluate_capability(capability, reqs, source)
    return web.json_response(payload, status=status)


async def handle_capabilities_readiness(request: web.Request) -> web.Response:
    """GET /api/capabilities/readiness — batch readiness snapshot.

    Query:
      - capabilities=csv,list,optional
    """
    reqs, source = _load_capability_requirements()
    raw = request.query.get("capabilities", "").strip()

    if raw:
        capability_ids = [c.strip() for c in raw.split(",") if c.strip()]
    else:
        capability_ids = sorted(reqs.keys())

    results: list[dict[str, Any]] = []
    all_ready = True

    for capability in capability_ids:
        payload, status = await _evaluate_capability(capability, reqs, source)
        payload["status"] = status
        results.append(payload)
        if status != 200:
            all_ready = False

    return web.json_response(
        {
            "ready": all_ready,
            "count": len(results),
            "requirements_source": source,
            "capabilities": results,
        },
        status=200 if all_ready else 412,
    )


# ── Spatial catalog ──


async def list_entries(request: web.Request) -> web.Response:
    """GET /api/catalog/entries — List catalog entries with filtering.

    Query params:
        - type: Filter by entry type (llm, skill, lib, mcp, vendor, repo)
        - search: Full-text search query
        - limit: Maximum number of entries (default: 50)
        - offset: Number of entries to skip (default: 0)
    """
    try:
        catalog = CatalogService()
        entry_type = request.query.get("type")
        search = request.query.get("search")
        limit = int(request.query.get("limit", 50))
        offset = int(request.query.get("offset", 0))

        entries: List[CatalogEntry] = []

        if search:
            if entry_type:
                entries = catalog.search(search, limit, EntryType(entry_type))
            else:
                entries = catalog.search(search, limit)
        elif entry_type:
            entries = catalog.list_entries(EntryType(entry_type), limit, offset)
        else:
            entries = catalog.list_entries(limit=limit, offset=offset)

        return web.json_response({
            "entries": [entry.to_dict() for entry in entries],
            "count": len(entries),
        })

    except ValueError as e:
        return web.json_response({"error": str(e)}, status=400)
    except Exception as e:
        log.error(f"Error listing entries: {e}")
        return web.json_response({"error": "Internal server error"}, status=500)


async def get_entry(request: web.Request) -> web.Response:
    """GET /api/catalog/entries/{uid} — Get a catalog entry by UID.

    Args:
        uid: Spatial UID of the entry
    """
    try:
        uid = SpatialUID(request.match_info["uid"])
        catalog = CatalogService()
        entry = catalog.get_entry(uid)

        if not entry:
            return web.json_response({"error": "Entry not found"}, status=404)

        return web.json_response(entry.to_dict())

    except ValueError as e:
        return web.json_response({"error": str(e)}, status=400)
    except Exception as e:
        log.error(f"Error getting entry: {e}")
        return web.json_response({"error": "Internal server error"}, status=500)


async def search_catalog(request: web.Request) -> web.Response:
    """GET /api/catalog/search — Full-text search across catalog.

    Query params:
        - q: Search query
        - type: Filter by entry type
        - limit: Maximum number of results (default: 20)
    """
    try:
        catalog = CatalogService()
        query = request.query.get("q")
        entry_type = request.query.get("type")
        limit = int(request.query.get("limit", 20))

        if not query:
            return web.json_response({"error": "Query parameter 'q' is required"}, status=400)

        entries = catalog.search(query, limit, EntryType(entry_type) if entry_type else None)

        return web.json_response({
            "entries": [entry.to_dict() for entry in entries],
            "count": len(entries),
        })

    except ValueError as e:
        return web.json_response({"error": str(e)}, status=400)
    except Exception as e:
        log.error(f"Error searching catalog: {e}")
        return web.json_response({"error": "Internal server error"}, status=500)


async def get_relationships(request: web.Request) -> web.Response:
    """GET /api/catalog/relationships/{uid} — Get relationships for an entry.

    Query params:
        - depth: Maximum depth of relationships (default: 1)

    Args:
        uid: Spatial UID of the entry
    """
    try:
        uid = SpatialUID(request.match_info["uid"])
        depth = int(request.query.get("depth", 1))
        catalog = CatalogService()
        relationships = catalog.get_relationships(uid, depth)

        return web.json_response({
            "uid": uid,
            "relationships": relationships,
        })

    except ValueError as e:
        return web.json_response({"error": str(e)}, status=400)
    except Exception as e:
        log.error(f"Error getting relationships: {e}")
        return web.json_response({"error": "Internal server error"}, status=500)


async def get_graph(request: web.Request) -> web.Response:
    """GET /api/catalog/graph/{uid} — Get dependency graph for an entry.

    Query params:
        - depth: Maximum depth of relationships (default: 1)

    Args:
        uid: Spatial UID of the entry
    """
    try:
        uid = SpatialUID(request.match_info["uid"])
        depth = int(request.query.get("depth", 1))
        catalog = CatalogService()
        graph = catalog.get_graph(uid, depth)

        return web.json_response(graph)

    except ValueError as e:
        return web.json_response({"error": str(e)}, status=400)
    except Exception as e:
        log.error(f"Error getting graph: {e}")
        return web.json_response({"error": "Internal server error"}, status=500)


async def sync_catalog(request: web.Request) -> web.Response:
    """POST /api/catalog/sync — refuse; no sync implementation exists.

    Query params:
        - source: Specific source to sync (optional)

    This used to answer ``{"status": "synced"}`` without syncing anything. Nothing in
    the frontend consumes it, so it now says what is true.
    """
    source = request.query.get("source") or "all"
    return web.json_response(
        {
            "status": "not-implemented",
            "source": source,
            "error": (
                "Catalog sync is not implemented: no source is read and no entry is "
                "written. Use the Developer or Knowledge surfaces for a real import."
            ),
        },
        status=501,
    )


async def get_stats(request: web.Request) -> web.Response:
    """GET /api/catalog/stats — Get catalog statistics.

    Returns:
        Dictionary with catalog statistics
    """
    try:
        catalog = CatalogService()
        stats = catalog.get_stats()

        return web.json_response(stats)

    except Exception as e:
        log.error(f"Error getting stats: {e}")
        return web.json_response({"error": "Internal server error"}, status=500)

async def handle_installed_apps(request: web.Request) -> web.Response:
    """GET /api/apps — installed-app inventory (was apps_api.apps)."""
    from app.api.connections_api import profile

    profile(request)
    from app.services.app_catalog import catalog

    return web.json_response(catalog())


def register_catalogue_routes(app: web.Application) -> None:
    """Register every catalogue route: apps, runs, extensions, catalog."""
    # Reviewed application catalogue
    app.router.add_get("/api/catalogue", handle_catalogue)
    app.router.add_get("/api/catalogue/{id}", handle_catalogue_entry)
    app.router.add_post("/api/catalogue/{id}/install", handle_catalogue_install)
    app.router.add_post("/api/catalogue/{id}/verify", handle_catalogue_verify)
    app.router.add_post("/api/catalogue/{id}/rollback", handle_catalogue_rollback)
    app.router.add_get("/api/catalogue/{id}/preview", handle_catalogue_preview)
    app.router.add_delete("/api/catalogue/{id}", handle_catalogue_delete)
    # Isolated app runs
    app.router.add_post("/api/catalogue/{id}/runs", handle_create_run)
    app.router.add_get("/api/catalogue/{id}/runs", handle_list_runs)
    app.router.add_get("/api/catalogue/{id}/runs/{run_id}", handle_get_run)
    app.router.add_get("/api/catalogue/{id}/runs/{run_id}/logs", handle_run_logs)
    app.router.add_post("/api/catalogue/{id}/runs/{run_id}/cancel", handle_cancel_run)
    app.router.add_post("/api/catalogue/{id}/runs/{run_id}/retry", handle_retry_run)
    app.router.add_post("/api/catalogue/{id}/runs/{run_id}/adopt", handle_adopt_run)
    # Extensions / capability preflight
    app.router.add_get("/api/extensions/status", handle_extensions_status)
    app.router.add_get("/api/capabilities/readiness", handle_capabilities_readiness)
    app.router.add_get(
        "/api/capabilities/{capability}/preflight", handle_capability_preflight
    )
    # Spatial catalog
    app.router.add_get("/api/catalog/entries", list_entries)
    app.router.add_get("/api/catalog/entries/{uid}", get_entry)
    app.router.add_get("/api/catalog/search", search_catalog)
    app.router.add_get("/api/catalog/relationships/{uid}", get_relationships)
    app.router.add_get("/api/catalog/graph/{uid}", get_graph)
    app.router.add_post("/api/catalog/sync", sync_catalog)
    app.router.add_get("/api/catalog/stats", get_stats)
    # Installed apps inventory
    app.router.add_get("/api/apps", handle_installed_apps)
    log.info("Registered catalogue API routes (one API)")
