# MCP HTTP transport and client scopes

Direction set 2026-12-16. MCP remains an external adapter boundary (August audit), not a universal internal layer.

## Current state

`udos-mcp` v2: stdio, read-only, official TypeScript SDK, bounded tools over localhost MarkSmith API. Local clients only (e.g. Copilot CLI, developer read-only).

## Target

- Add **streamable-HTTP transport** alongside stdio, same tool catalogue and schemas.
- Expose HTTP **only on the tailnet** (Tailscale), never public internet, never LAN-wide by default.
- **Per-client scopes**: Muse = binder + SnackMachine scope; Copilot = developer read-only; future clients least-privilege by default.
- Writes remain approval-gated per tool; read-only is the default posture.
- Auth: bearer token per client stored in Secure Vault / Keychain, rotatable, scoped claims checked server-side.

## Tool additions (sequence)

1. `snackbar.sync.get` — sync plans/capabilities/counts/conflicts/pending exports. (This change.)
2. Binder read tools: tasks, contacts, docs index, research index per binder.
3. Binder write tools: task/contact/doc updates, scoped per binder, approval-gated, receipted.
4. Edition pre-flight: PublishSmith clean-edition checks before publish.
5. Preferences/User read: locations, timezone, role (identity fields read-only via MCP).

## Acceptance

- Stdio catalogue unchanged for existing clients except additive tools.
- HTTP client with Muse scope can call snackbar/binder tools and nothing developer-write.
- Protocol tests cover catalogue, bounded arguments, schema rejection.

## Implemented 2026-12-17
backend/app/mcp/udos_mcp/http.ts: streamable-HTTP, stateless JSON, binds 127.0.0.1:8485/mcp, fail-closed bearer MCP_TOKEN, MCP_SCOPES tool-prefix gate. Verified: 401 no auth, tools/list OK, 403 out-of-scope call.
Expose tailnet-only: tailscale serve --bg 8485 (Mac app CLI path may vary). Muse first client: token in SnackMachine secret store, scopes system.,snackbar.,knowledge.,flow.
