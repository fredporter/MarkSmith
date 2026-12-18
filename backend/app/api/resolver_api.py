"""Tailscale address resolver: fred/macbook/vault/<binder>/<uid>.

Canonical uDos address (see Vault/index/ADDRESSING.md):
    <user>/<device>/<vault>/<binder>/<document>[/<cell>]
    fred/macbook/vault/fst/fst-20261215-0002-49bd51
    fred/macbook/vault/fst/TASKS

Routes:
    GET /api/resolve/fred/macbook/vault/{binder}/{document}
    GET /fred/macbook/vault/{binder}/{document}   (canonical path form)

Default response is JSON metadata only. ``?format=md`` returns the
converted record / operating file markdown when it exists (size-capped).
Resolution is read-only and fail-closed: unknown user/device/vault,
traversal, binder/UID mismatch or missing record -> 404/400, never a
filesystem guess outside the vault root.
"""
from __future__ import annotations

import csv
import os
import re
from pathlib import Path
from typing import Any

from aiohttp import web

from app.core.settings import settings

ADDRESS_USER = os.environ.get("MARKSMITH_ADDRESS_USER", "fred")
ADDRESS_DEVICE = os.environ.get("MARKSMITH_ADDRESS_DEVICE", "macbook")
TAILSCALE_BASE = os.environ.get(
    "MARKSMITH_TAILSCALE_BASE", "https://macbook.tailc7bdeb.ts.net:8443"
).rstrip("/")
MAX_CONTENT_BYTES = 1_000_000
_SLUG = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")
_OPERATING = {"BINDER", "TASKS", "CONTACTS", "DOCS", "RESEARCH"}


def parse_address(address: str) -> dict[str, str]:
    parts = [p for p in address.strip().strip("/").split("/") if p]
    if len(parts) not in (4, 5, 6):
        raise ValueError("address must be <user>/<device>/vault/<binder>[/<document>[/<cell>]]")
    user, device, vault, binder = parts[:4]
    document = parts[4] if len(parts) >= 5 else ""
    cell = parts[5] if len(parts) == 6 else ""
    if user != ADDRESS_USER or device != ADDRESS_DEVICE or vault != "vault":
        raise LookupError(f"unknown address authority {user}/{device}/{vault}")
    for segment in (binder, document, cell):
        if segment and (not _SLUG.match(segment) or ".." in segment):
            raise ValueError(f"invalid address segment {segment!r}")
    return {"user": user, "device": device, "vault": vault,
            "binder": binder, "document": document, "cell": cell}


def _safe_vault_path(relative: str) -> Path | None:
    """Resolve a register path (Vault/...) inside the vault root only."""
    rel = relative.strip()
    if rel.startswith("Vault/"):
        rel = rel[len("Vault/"):]
    if not rel or ".." in Path(rel).parts:
        return None
    root = settings.vault_root.resolve()
    candidate = (root / rel).resolve()
    return candidate if candidate.is_relative_to(root) else None


def _register_lookup(binder: str, document: str) -> dict[str, str] | None:
    register = settings.vault_root / "index" / "uid-register.tsv"
    if not register.is_file():
        return None
    with register.open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle, delimiter="\t"):
            if row.get("uid") == document:
                if row.get("binder") != binder:
                    raise LookupError(
                        f"uid {document} belongs to binder {row.get('binder')}, not {binder}")
                return {k: (v or "") for k, v in row.items() if k}
    return None


def resolve_address(address: str) -> dict[str, Any]:
    parsed = parse_address(address)
    binder, document = parsed["binder"], parsed["document"]
    binder_dir = _safe_vault_path(binder)
    if binder_dir is None or not binder_dir.is_dir():
        raise LookupError(f"binder {binder} not found in vault")
    result: dict[str, Any] = {
        **parsed,
        "address": "/".join(p for p in (parsed["user"], parsed["device"], "vault",
                                        binder, document, parsed["cell"]) if p),
        "kind": "binder" if not document else "document",
        "exists": True,
    }
    target: Path | None = None
    if not document:
        target = binder_dir
    elif document.upper() in _OPERATING:
        target = binder_dir / f"{document.upper()}.md"
        result["kind"] = "operating-file"
        if not target.is_file():
            raise LookupError(f"operating file {document} not found in binder {binder}")
    else:
        row = _register_lookup(binder, document)
        if row is None:
            raise LookupError(f"document {document} not in uid register for binder {binder}")
        result.update({"title": row.get("title", ""), "status": row.get("status", ""),
                       "tier": row.get("tier", ""), "date": row.get("date", "")})
        target = _safe_vault_path(row.get("converted_record", ""))
        if target is None or not target.is_file():
            result["exists"] = False
            raise LookupError(f"converted record for {document} missing from vault")
    result["vault_path"] = str(target.relative_to(settings.vault_root.resolve()))
    result["tailscale_url"] = f"{TAILSCALE_BASE}/api/resolve/{result['address']}"
    result["_target"] = target
    return result


async def handle_resolve(request: web.Request) -> web.Response:
    address = request.match_info.get("address") or request.path
    try:
        resolved = resolve_address(address)
    except ValueError as error:
        return web.json_response({"error": str(error)}, status=400)
    except LookupError as error:
        return web.json_response({"error": str(error)}, status=404)
    target: Path = resolved.pop("_target")
    if request.query.get("format") == "md":
        if not target.is_file() or target.suffix.lower() not in (".md", ".markdown", ".txt"):
            return web.json_response({"error": "no markdown record for this address"}, status=404)
        if target.stat().st_size > MAX_CONTENT_BYTES:
            return web.json_response({"error": "record too large"}, status=413)
        return web.Response(text=target.read_text(encoding="utf-8", errors="replace"),
                            content_type="text/markdown")
    return web.json_response(resolved)


def register_resolver_routes(app: web.Application) -> None:
    app.router.add_get(r"/api/resolve/{address:.+}", handle_resolve)
    app.router.add_get(
        f"/{ADDRESS_USER}/{ADDRESS_DEVICE}/vault/{{binder}}/{{document}}", handle_resolve)
    app.router.add_get(f"/{ADDRESS_USER}/{ADDRESS_DEVICE}/vault/{{binder}}", handle_resolve)
