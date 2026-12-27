# ovr-editions — ovr pilot companion

Ross adoption order #5, approved by Fred 2026-12-27. A standalone
PublishSmith edition server built on **ovr 7.1.1** (MIT, Ross Robino),
Depot-pinned at `~/Code/Depot/ovr/` (tarball + sha256 + licence in
`PIN.md` there; exact version + lockfile integrity here — never float).

Not a MarkSmith rewrite: Vue + FastAPI stays. This companion lives in
MarkSmith `companions/` because USX tokens, guardrails and the sandbox
flow live here; PublishSmith remains the Python/WordPress bridge and
the edition data arrives by path, so the contract is the folder, not
an import.

## One route, three faces

| Route | People | Agents (`Accept: text/markdown`) | MCP tool (`/mcp`) |
|---|---|---|---|
| `GET /` | edition index + enquiry form | markdown index | `get_index` |
| `GET /editions/:slug` | edition page + form | edition markdown source | `get_editions_slug` |
| `POST /enquiry` | no-JS form, schema-generated | markdown thanks | `post_enquiry` |

Each route is written once and described once (`.describe(...)`);
ovr serves the described routes as MCP tools and renders the enquiry
form from its field schema (with WebMCP `toolname` attributes), so
the faces cannot drift. No client runtime, no hydration.

## Data

- Editions: read-only markdown with frontmatter (`title`, `summary`,
  `date`); file name is the slug. Default `editions/` (samples);
  point `EDITIONS_DIR` at the published/Vault folder for real data.
  The Vault stays source of truth — this server never writes editions.
- Enquiries: one markdown file per enquiry in `ENQUIRY_INBOX_DIR`
  (default `data/inbox/`, gitignored), frontmatter + message,
  `source: form|mcp`. No database in the pilot.
- Honeypot field + per-IP rate limit (10/min) on `POST /enquiry`.
  No auth on read routes; passkeys deferred until a route needs
  identity, per the pilot plan.

## Run

```bash
cd companions/ovr-editions
npm install        # exact ovr 7.1.1; or offline: npm install ~/Code/Depot/ovr/ovr-7.1.1.tgz
npm test           # node --test
npm start          # http://127.0.0.1:8501
```

Env: `HOST` (default `127.0.0.1`), `PORT` (default `8501`),
`EDITIONS_DIR`, `ENQUIRY_INBOX_DIR`, `USX_CSS_PATH` (default the
canonical `packages/usx-tokens/usx.css`).

Deploy: tailnet-only first — bind loopback and put Tailscale Serve in
front; Funnel preview only, no custom domain, same rule as MarkSmith
review surfaces. Nothing here configures Serve by itself.

Deployed on everland 2026-12-27 (Fred approved): systemd user unit
ovr-editions.service (enabled, WantedBy=default.target, restart
on-failure), loopback 127.0.0.1:8501, EDITIONS_DIR=~/Public/learning
(published markdown, read-only), enquiries to
~/Vaults/User/shared/ovr-enquiries, Tailscale Serve tailnet-only
https://everland.tailc7bdeb.ts.net:8501/ . Unit reproduction belongs
in the Sonic host plan/story before this counts as installer-complete.

## Styling

Canonical `usx.css` (USX 3.6.0: Depot uico 0.12.0 base under USX
tokens) served at `/usx.css`, plus `public/companion.css` —
token-only, no inline styling. Reader/catalogue classes come from
USX; drab reader elements are not wired in the pilot (no client JS
at all yet — that is the point being proved).

## Pilot findings so far

- ovr 7.1.1 is real and current (npm, MIT, one types-only dependency
  `@standard-schema/spec`). Route + describe + fields + Mcp works
  from plain ESM JavaScript — no TypeScript/JSX build step needed:
  the schema-generated form renders via `new Render({ markup:
  route.Form(props, c) })`.
- ovr targets the latest Node LTS: it calls `Uint8Array#toBase64`,
  missing on everland's Node 22, which crashed the form-reject path.
  `src/shim.mjs` polyfills it (delete when estate Node catches up).
- MCP endpoint speaks protocol `2026-07-28` / `2025-11-25` /
  `2025-06-18`; clients must send `MCP-Protocol-Version` after
  `initialize` or `tools/list` answers `400 Unsupported protocol
  version`.
- Proof receipts: `PROOF.md` (curl HTML, curl markdown, MCP
  tools/list + tools/call, enquiry file, screenshot).
