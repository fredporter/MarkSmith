"""Route-as-MCP descriptor registry — one route, three faces.

Standard: docs/ROUTE-AS-MCP.md (Fred, 2026-12-27). A route is written
once and described once here; the descriptor drives the HTML face (for
people), the Markdown face (``Accept: text/markdown``, for agents) and
the MCP tool face (``backend/app/mcp/udos_mcp``). Descriptors are
metadata only — never secret values, never credentials, only
``snackbar://``-style scope names.

  GET /api/route-descriptors            index (JSON, or Markdown face)
  GET /api/route-descriptors/mcp-tools  MCP tools/list-shaped bridge
  GET /api/route-descriptors/{id}       one descriptor (JSON/Markdown)

Registering a new route: add its handler as usual, then add one
descriptor dict to DESCRIPTORS below (or call register_descriptor()
from the owning module at import time). Validation fails closed at
import: duplicate ids, unknown enum values, a write policy that does
not match the method, or an MCP face without a dotted tool id all
raise immediately rather than serving a half-described route.
"""
from __future__ import annotations

import re
from copy import deepcopy

from aiohttp import web

SCHEMA_VERSION = 1
METHODS = ("GET", "POST", "PUT", "PATCH", "DELETE")
LANES = ("user", "dev", "shared")
WRITE_POLICIES = ("read", "propose", "write-on-tap")
# Auth scopes name *where* trust is checked, never a credential value.
#   public-local  loopback/tailnet only, no credential (health probes)
#   local         same trust as the in-page UI actions on this device
#   dev           Developer Mode / Wizard surface only, fail-closed
#   peer-bridge   peer device + shared bridge token, fail-closed
#   secret-store  touches the SnackMachine Secret Store; values never served
AUTH_SCOPES = ("public-local", "local", "dev", "peer-bridge", "secret-store")
FACES = ("html", "markdown", "mcp")
_ID_RE = re.compile(r"^[a-z][a-z0-9]*(?:-[a-z0-9]+)*(?:\.[a-z][a-z0-9]*(?:-[a-z0-9]+)*)+$")

_NO_INPUTS = {"type": "object", "properties": {}, "additionalProperties": False}


def _d(id, method, path, summary, *, lane, write_policy, auth_scope,
       faces, inputs=None, source, since="2026-12-27"):
    return {
        "id": id, "method": method, "path": path, "summary": summary,
        "inputs": inputs or deepcopy(_NO_INPUTS),
        "faces": {face: face in faces for face in FACES},
        "auth_scope": auth_scope, "lane": lane,
        "write_policy": write_policy,
        # The descriptor id IS the MCP tool name when the mcp face is on:
        # <domain>.<resource>.<verb>, matching existing udos_mcp tools
        # (system.health.get, flow.binder.get, ...).
        "mcp_tool": id if "mcp" in faces else None,
        "audit": {"source": source, "described_since": since,
                  "schema_version": SCHEMA_VERSION},
    }


# Representative set of existing routes. Grow this list route by route;
# an undescribed route keeps working, it just has no agent faces yet.
DESCRIPTORS: list[dict] = [
    _d("system.health.probe", "GET", "/api/health",
       "Liveness probe used by hosts, probes and installers.",
       lane="shared", write_policy="read", auth_scope="public-local",
       faces=("markdown",), source="backend/app/api/routes.py"),
    # id matches the existing udos_mcp tool, which reads /api/health/full.
    _d("system.health.get", "GET", "/api/health/full",
       "Read the current uCore system health report.",
       lane="shared", write_policy="read", auth_scope="local",
       faces=("markdown", "mcp"), source="backend/app/core/snackbar.py"),
    _d("routes.descriptors.list", "GET", "/api/route-descriptors",
       "This index: every described route with its faces and policies.",
       lane="shared", write_policy="read", auth_scope="public-local",
       faces=("markdown", "mcp"),
       source="backend/app/api/route_descriptors.py"),
    _d("routes.descriptor.get", "GET", "/api/route-descriptors/{id}",
       "One route descriptor by dotted id.",
       lane="shared", write_policy="read", auth_scope="public-local",
       faces=("markdown", "mcp"),
       inputs={"type": "object",
               "properties": {"id": {"type": "string",
                                     "description": "Dotted descriptor id"}},
               "required": ["id"], "additionalProperties": False},
       source="backend/app/api/route_descriptors.py"),
    _d("setup.stories.list", "GET", "/api/setup-stories",
       "Setup Steps stories for this device: one short step at a time, "
       "done in the page; secret steps store to SnackMachine, never shown back.",
       lane="user", write_policy="read", auth_scope="local",
       faces=("html", "markdown"),
       source="backend/app/api/setup_stories_api.py"),
    _d("agent.shells.list", "GET", "/api/agent-shells",
       "Agent-shell registry, install status, ecosystem map, skills count.",
       lane="dev", write_policy="read", auth_scope="local",
       faces=("html", "markdown"),
       source="backend/app/api/agent_shells_api.py"),
    _d("agent.instructions.get", "GET", "/api/agent-shells/instructions",
       "Generated Universal instruction files (AGENTS/GEMINI/CLAUDE/...).",
       lane="dev", write_policy="read", auth_scope="local",
       faces=("markdown", "mcp"),
       source="backend/app/api/agent_shells_api.py"),
    _d("agent.skills.list", "GET", "/api/agent-shells/skills",
       "Canonical skills registry with per-shell symlink install status.",
       lane="dev", write_policy="read", auth_scope="local",
       faces=("html", "markdown"),
       source="backend/app/api/agent_shells_api.py"),
    _d("agent.shells.generate", "POST", "/api/agent-shells/generate",
       "Regenerate instruction files and skill symlinks. Requires "
       "{\"confirm\": true}; the tap is the approval.",
       lane="dev", write_policy="write-on-tap", auth_scope="local",
       faces=("html",),
       inputs={"type": "object",
               "properties": {"confirm": {"type": "boolean", "const": True}},
               "required": ["confirm"], "additionalProperties": False},
       source="backend/app/api/agent_shells_api.py"),
    _d("peer.secrets.status", "GET", "/api/peer-secrets/status",
       "Peer secret-fetch presence, allowlist and audit metadata. "
       "Presence only — never a secret value.",
       lane="dev", write_policy="read", auth_scope="secret-store",
       faces=("html", "markdown"),
       source="backend/app/api/peer_secrets_api.py"),
    _d("peer.secrets.serve", "POST", "/api/peer-secrets/serve",
       "Serve age ciphertext for an allowlisted namespace to a peer. "
       "Fails closed without the shared bridge token. No MCP face: "
       "ciphertext hand-off is peer-to-peer, not an agent tool.",
       lane="dev", write_policy="read", auth_scope="peer-bridge",
       faces=(),
       inputs={"type": "object",
               "properties": {
                   "namespace": {"type": "string"},
                   "recipient": {"type": "string"},
                   "requester": {"type": "string"}},
               "required": ["namespace", "recipient"],
               "additionalProperties": False},
       source="backend/app/api/peer_secrets_api.py"),
    _d("docs.catalogue.get", "GET", "/api/docs",
       "Documentation catalogue root: everything published, one catalogue.",
       lane="shared", write_policy="read", auth_scope="local",
       faces=("html", "markdown"),
       source="backend/app/surfaces/documentation_api.py"),
    _d("catalogue.entries.list", "GET", "/api/catalogue",
       "App/extension catalogue entries.",
       lane="shared", write_policy="read", auth_scope="local",
       faces=("html", "markdown"),
       source="backend/app/api/catalogue.py"),
    _d("knowledge.editions.status", "GET", "/api/knowledge/editions/status",
       "Knowledge edition staging/activation status.",
       lane="dev", write_policy="read", auth_scope="local",
       faces=("markdown",),
       source="backend/app/api/knowledge_editions_api.py"),
    _d("skills.list", "GET", "/api/skills",
       "Installed skills list for the user workflow lane.",
       lane="user", write_policy="read", auth_scope="local",
       faces=("html", "markdown"), source="backend/app/api/skills.py"),
    _d("decisions.list", "GET", "/api/decisions",
       "Decision binder records: alternatives, criteria, weights, status.",
       lane="user", write_policy="read", auth_scope="local",
       faces=("html", "markdown"), source="backend/app/api/binder_uis_api.py"),
    _d("decisions.score", "POST", "/api/decisions/{slug}/score",
       "Weighted-sum + TOPSIS + sensitivity what-if; file unchanged.",
       lane="user", write_policy="read", auth_scope="local",
       faces=("html", "markdown"), source="backend/app/api/binder_uis_api.py"),
    _d("meals.recipes.list", "GET", "/api/meals/recipes",
       "Recipe binder records with ratings memory and ingredients.",
       lane="user", write_policy="read", auth_scope="local",
       faces=("html", "markdown"), source="backend/app/api/binder_uis_api.py"),
    _d("meals.week.get", "GET", "/api/meals/week",
       "This week unordered dinner list.",
       lane="user", write_policy="read", auth_scope="local",
       faces=("html", "markdown"), source="backend/app/api/binder_uis_api.py"),
    _d("meals.grocery.get", "GET", "/api/meals/grocery",
       "Grocery list derived from the week, sorted by department.",
       lane="user", write_policy="read", auth_scope="local",
       faces=("html", "markdown"), source="backend/app/api/binder_uis_api.py"),
]

_BY_ID: dict[str, dict] = {}


def validate_descriptor(d: dict) -> dict:
    """Fail closed: a malformed descriptor raises, never half-serves."""
    if not _ID_RE.match(str(d.get("id", ""))):
        raise ValueError(f"descriptor id must be dotted lowercase: {d.get('id')!r}")
    if d.get("method") not in METHODS:
        raise ValueError(f"{d['id']}: method {d.get('method')!r} not in {METHODS}")
    if not str(d.get("path", "")).startswith("/api/"):
        raise ValueError(f"{d['id']}: path must start /api/")
    if not str(d.get("summary", "")).strip():
        raise ValueError(f"{d['id']}: summary required")
    if d.get("lane") not in LANES:
        raise ValueError(f"{d['id']}: lane {d.get('lane')!r} not in {LANES}")
    if d.get("auth_scope") not in AUTH_SCOPES:
        raise ValueError(f"{d['id']}: auth_scope {d.get('auth_scope')!r} unknown")
    if d.get("write_policy") not in WRITE_POLICIES:
        raise ValueError(f"{d['id']}: write_policy {d.get('write_policy')!r} unknown")
    if d["method"] == "GET" and d["write_policy"] != "read":
        raise ValueError(f"{d['id']}: GET routes are read-only by policy")
    if d["write_policy"] == "read" and d["method"] not in ("GET", "POST"):
        raise ValueError(f"{d['id']}: read policy on {d['method']} is a lie")
    faces = d.get("faces") or {}
    if set(faces) != set(FACES) or not all(isinstance(v, bool) for v in faces.values()):
        raise ValueError(f"{d['id']}: faces must be booleans for {FACES}")
    if faces["mcp"] and d.get("mcp_tool") != d["id"]:
        raise ValueError(f"{d['id']}: mcp_tool must equal the descriptor id")
    if not faces["mcp"] and d.get("mcp_tool") is not None:
        raise ValueError(f"{d['id']}: mcp_tool set but mcp face is off")
    if faces["mcp"] and d["write_policy"] != "read":
        # MCP tools are read-only by default (UNIVERSAL.md). A writing
        # tool needs its own Fred-approved exception, not a descriptor.
        raise ValueError(f"{d['id']}: MCP face is read-only; "
                         f"{d['write_policy']} routes get no MCP tool")
    inputs = d.get("inputs") or {}
    if inputs.get("type") != "object" or not isinstance(inputs.get("properties"), dict):
        raise ValueError(f"{d['id']}: inputs must be a JSON-schema object")
    return d


def register_descriptor(d: dict) -> dict:
    validate_descriptor(d)
    if d["id"] in _BY_ID:
        raise ValueError(f"duplicate descriptor id: {d['id']}")
    _BY_ID[d["id"]] = d
    return d


for _descriptor in DESCRIPTORS:
    register_descriptor(_descriptor)


def all_descriptors() -> list[dict]:
    return [deepcopy(_BY_ID[k]) for k in sorted(_BY_ID)]


def get_descriptor(descriptor_id: str) -> dict | None:
    d = _BY_ID.get(descriptor_id)
    return deepcopy(d) if d else None


def mcp_tools() -> list[dict]:
    """MCP tools/list shape for every descriptor with the mcp face on.

    This is the bridge udos_mcp consumes: today it registers the two
    discovery tools by hand; a future generator can register one tool
    per entry here without changing the wire shape.
    """
    return [{"name": d["mcp_tool"], "description": d["summary"],
             "inputSchema": deepcopy(d["inputs"])}
            for d in all_descriptors() if d["faces"]["mcp"]]


def _faces_text(d: dict) -> str:
    on = [f for f in FACES if d["faces"][f]]
    return ", ".join(on) if on else "none (described, no agent face)"


def render_index_markdown(descriptors: list[dict] | None = None) -> str:
    rows = descriptors if descriptors is not None else all_descriptors()
    out = ["# Route descriptors — Route-as-MCP index", "",
           "One route, three faces: HTML for people, Markdown for agents "
           "(`Accept: text/markdown`), MCP tool per described route. "
           "Standard: `docs/ROUTE-AS-MCP.md`.", "",
           f"{len(rows)} described routes.", "",
           "| id | method | path | lane | write policy | auth | faces |",
           "|---|---|---|---|---|---|---|"]
    for d in rows:
        out.append(f"| `{d['id']}` | {d['method']} | `{d['path']}` | "
                   f"{d['lane']} | {d['write_policy']} | {d['auth_scope']} | "
                   f"{_faces_text(d)} |")
    out += ["", "Detail: `GET /api/route-descriptors/{id}`. "
            "MCP bridge: `GET /api/route-descriptors/mcp-tools`.", ""]
    return "\n".join(out)


def render_descriptor_markdown(d: dict) -> str:
    import json
    return "\n".join([
        f"# `{d['id']}`", "", d["summary"], "",
        f"- Route: `{d['method']} {d['path']}`",
        f"- Lane: {d['lane']} · Write policy: {d['write_policy']} · "
        f"Auth scope: {d['auth_scope']}",
        f"- Faces: {_faces_text(d)}",
        f"- MCP tool: `{d['mcp_tool']}`" if d["mcp_tool"] else "- MCP tool: none",
        f"- Source: `{d['audit']['source']}` "
        f"(described since {d['audit']['described_since']}, "
        f"schema v{d['audit']['schema_version']})",
        "", "## Inputs", "", "```json",
        json.dumps(d["inputs"], indent=2), "```", ""])


def _wants_markdown(request: web.Request) -> bool:
    if request.query.get("format") in ("md", "markdown"):
        return True
    if request.query.get("format") == "json":
        return False
    accept = request.headers.get("Accept", "")
    # Markdown wins only when explicitly asked for; browsers and plain
    # fetch() keep getting JSON from /api/* (see negotiation rules in
    # docs/ROUTE-AS-MCP.md).
    return "text/markdown" in accept


async def handle_descriptor_index(request: web.Request) -> web.Response:
    rows = all_descriptors()
    if _wants_markdown(request):
        return web.Response(text=render_index_markdown(rows),
                            content_type="text/markdown")
    return web.json_response({
        "schema_version": SCHEMA_VERSION, "count": len(rows),
        "descriptors": rows,
        "markdown_face": "Accept: text/markdown (or ?format=md)",
        "mcp_bridge": "/api/route-descriptors/mcp-tools"})


async def handle_descriptor_get(request: web.Request) -> web.Response:
    d = get_descriptor(request.match_info["id"])
    if d is None:
        return web.json_response(
            {"error": f"unknown descriptor {request.match_info['id']!r}",
             "index": "/api/route-descriptors"}, status=404)
    if _wants_markdown(request):
        return web.Response(text=render_descriptor_markdown(d),
                            content_type="text/markdown")
    return web.json_response(d)


async def handle_mcp_tools(request: web.Request) -> web.Response:
    return web.json_response({"tools": mcp_tools()})


def register_route_descriptor_routes(app: web.Application) -> None:
    app.router.add_get("/api/route-descriptors", handle_descriptor_index)
    # Literal segment before the {id} wildcard so the bridge wins.
    app.router.add_get("/api/route-descriptors/mcp-tools", handle_mcp_tools)
    app.router.add_get("/api/route-descriptors/{id}", handle_descriptor_get)
