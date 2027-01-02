# Route-as-MCP — one route, three faces

Approved by Fred, 2026-12-27 ("ALL next automatable"). Pattern after
Ross Robino's ovr: a route is written once, then served as **HTML for
people**, **Markdown for agents** (`Accept: text/markdown`), and an
**MCP tool per described route**. The descriptor is the contract that
keeps the three faces describing the same thing.

Live index: `GET /api/route-descriptors` (JSON, or Markdown face).
One descriptor: `GET /api/route-descriptors/{id}`.
MCP bridge: `GET /api/route-descriptors/mcp-tools`.
Registry code: `backend/app/api/route_descriptors.py`.
MCP gateway: `backend/app/mcp/udos_mcp` (stdio, read-only tools).

## Descriptor schema (v1)

| Field | Type | Meaning |
|---|---|---|
| `id` | dotted lowercase string | Stable identity. Also the MCP tool name when the MCP face is on. Never reused for a different route. |
| `method` | `GET\|POST\|PUT\|PATCH\|DELETE` | HTTP method of the route. |
| `path` | string starting `/api/` | Route template, aiohttp style (`{id}` placeholders). |
| `summary` | string | One or two plain sentences. Becomes the MCP tool description, so write it for an agent deciding whether to call. |
| `inputs` | JSON Schema object | Path/query/body inputs merged into one object schema. `additionalProperties: false` unless the route genuinely accepts extras. |
| `faces` | `{html, markdown, mcp}` booleans | Which faces exist. A face is only `true` when it actually renders/calls — never aspirational. |
| `auth_scope` | enum, below | Where trust is checked. A scope *name*, never a credential value. |
| `lane` | `user\|dev\|shared` | User Workflow vs Developer surface. Lanes stay apart: a `dev` descriptor is not advertised to user-lane agents. |
| `write_policy` | `read\|propose\|write-on-tap` | See below. |
| `mcp_tool` | string or `null` | Equals `id` when `faces.mcp`, else `null`. Derived, not free text. |
| `audit` | `{source, described_since, schema_version}` | Owning module path, date described, schema version. Metadata only. |

### Auth scopes

- `public-local` — loopback/tailnet only, no credential (health probes,
  this index). "Public" never means internet-public; MarkSmith is
  tailnet-only.
- `local` — same trust as the in-page UI actions on this device.
- `dev` — Developer Mode / Wizard surface only; fail-closed when off.
- `peer-bridge` — peer device plus shared bridge token; fail-closed
  without it (peer secret serve).
- `secret-store` — touches the SnackMachine Secret Store. Presence and
  audit metadata may be served; values never are. Descriptors name the
  scope only — secret values and `snackbar://` targets stay out of
  descriptors unless the route itself is about listing presence.

### Write policy

- `read` — no state change. `GET` routes are always `read`; a `POST`
  may be `read` only when it truly changes nothing (ciphertext serve).
- `propose` — creates a draft/proposal/submission a human reviews.
  Nothing lands until accepted (wiki submissions, social drafts).
- `write-on-tap` — writes, but only behind an explicit human tap in
  the HTML face (e.g. `{"confirm": true}`). Agents may *describe* the
  action; they do not perform it.

**MCP face is read-only.** Validation rejects an MCP face on any
non-`read` descriptor. A writing MCP tool needs its own explicit
Fred-approved exception recorded here, not a descriptor edit. This
matches the Universal contract: "Read-only tools by default."

## Content negotiation

For any route with a Markdown face, and for the descriptor index
itself:

1. `?format=md` (or `markdown`) → `text/markdown`. `?format=json`
   forces JSON. The query override exists for clients that cannot set
   headers; it never widens auth.
2. Else `Accept: text/markdown` → Markdown face.
3. Else JSON for `/api/*` routes. Browsers navigating to a page route
   get the HTML face; agents must ask for Markdown explicitly, so a
   stray fetch never silently changes shape.

Markdown faces are rendered from the same data as the JSON/HTML face
— no hand-maintained parallel copy. If a face cannot render the full
data, it says what it omitted and links the canonical route.

## MCP tool naming

`<domain>.<resource>.<verb>`, lowercase, hyphens inside a segment
(`peer.secrets.status`, `agent.shells.generate`). Verbs: `get` (one),
`list` (many), `status`, `search`. The tool name is the descriptor
`id`; renaming a tool means a new descriptor id and a deprecation
note, because shells cache tool lists.

Bridge: `GET /api/route-descriptors/mcp-tools` returns MCP
`tools/list` shape (`{tools: [{name, description, inputSchema}]}`) for
every descriptor with the MCP face on. `udos_mcp` registers the two
discovery tools (`routes.descriptors.list`, `routes.descriptor.get`)
by hand today; when the described set grows, the gateway can register
one tool per bridge entry without changing the wire shape. Until
then, a descriptor claiming `faces.mcp: true` must have a matching
hand-registered tool in `udos_mcp/index.ts` — the audit check is:
bridge names ⊆ gateway tool names.

## Audit metadata

Every descriptor carries `audit.source` (owning module),
`described_since`, and `schema_version`. The index is the audit
surface: a route with no descriptor has no agent faces, and a
descriptor whose route moved is a bug the index makes visible.
Descriptors are metadata only — no secret values, no tokens, no
personal data.

## Registering a new route

1. Write the handler and register it as usual
   (`register_*_routes(app)` wired in `backend/app/api/routes.py`).
2. Add one descriptor to `DESCRIPTORS` in
   `backend/app/api/route_descriptors.py` (or call
   `register_descriptor()` from the owning module). Validation runs at
   import and fails closed: duplicate id, unknown enum, `GET` with a
   write policy, or MCP face on a writing route all raise.
3. If `faces.mcp` is true, register the matching read-only tool in
   `backend/app/mcp/udos_mcp/index.ts` (same name, summary as
   description, inputs as the zod schema) and rebuild
   (`npm run build` in that folder; `build/` is gitignored).
4. If `faces.markdown` is true, honour the negotiation rules above in
   the handler, rendering from the same data as JSON.
5. Add/extend a test in `tests/test_route_descriptors.py` when the
   route is secret-adjacent or write-policy-bearing.

Parallel lanes (ovr pilot companion, decision/meal binder UIs) add
their descriptors the same way when their routes land; this standard
does not depend on their code, and their routes should not ship agent
faces without descriptors.

## Worked examples

These three are the shape for binder routes landing in parallel
lanes. They are **examples, not registered descriptors** — they join
the registry when their routes exist.

### Decision score (plought binder)

```json
{
  "id": "binder.decision.score",
  "method": "GET",
  "path": "/api/binder/{binder_id}/decision/{decision_id}/score",
  "summary": "Weighted-sum and TOPSIS scores for one decision, with sensitivity check.",
  "inputs": {"type": "object",
             "properties": {"binder_id": {"type": "string"},
                            "decision_id": {"type": "string"}},
             "required": ["binder_id", "decision_id"],
             "additionalProperties": false},
  "faces": {"html": true, "markdown": true, "mcp": true},
  "auth_scope": "local", "lane": "user", "write_policy": "read",
  "mcp_tool": "binder.decision.score",
  "audit": {"source": "backend/app/api/binder_api.py",
            "described_since": "2026-12-27", "schema_version": 1}
}
```

Recording the chosen alternative is a separate descriptor,
`binder.decision.record`, `POST`, `write_policy: "write-on-tap"`,
`faces.mcp: false` — the agent proposes, Fred taps.

### Meal grocery list (weeknights binder)

```json
{
  "id": "binder.meals.grocery-list",
  "method": "GET",
  "path": "/api/binder/{binder_id}/meals/grocery-list",
  "summary": "Department-sorted grocery list aggregated from the week's planned dinners.",
  "inputs": {"type": "object",
             "properties": {"binder_id": {"type": "string"},
                            "week": {"type": "string",
                                     "description": "ISO week, e.g. 2027-W01"}},
             "required": ["binder_id"], "additionalProperties": false},
  "faces": {"html": true, "markdown": true, "mcp": true},
  "auth_scope": "local", "lane": "user", "write_policy": "read",
  "mcp_tool": "binder.meals.grocery-list",
  "audit": {"source": "backend/app/api/binder_api.py",
            "described_since": "2026-12-27", "schema_version": 1}
}
```

The Markdown face is the shopping list itself — the same aggregation
the HTML face renders, department headings and all.

### Edition page (knowledge editions)

```json
{
  "id": "knowledge.edition.page",
  "method": "GET",
  "path": "/api/knowledge/editions/{edition_id}/page/{slug}",
  "summary": "One page of a staged or active knowledge edition, clean-edition Markdown.",
  "inputs": {"type": "object",
             "properties": {"edition_id": {"type": "string"},
                            "slug": {"type": "string"}},
             "required": ["edition_id", "slug"],
             "additionalProperties": false},
  "faces": {"html": true, "markdown": true, "mcp": true},
  "auth_scope": "local", "lane": "shared", "write_policy": "read",
  "mcp_tool": "knowledge.edition.page",
  "audit": {"source": "backend/app/api/knowledge_editions_api.py",
            "described_since": "2026-12-27", "schema_version": 1}
}
```

Activating an edition stays `write-on-tap` with no MCP face, exactly
like `agent.shells.generate` in the live registry.
