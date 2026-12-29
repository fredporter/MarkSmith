# ovr-snacks — ovr settings surface pilot

Fred, 2026-12-28: "are we using this approach now? https://ovrjs.com/"

Yes — this is the approach for settings/snack config surfaces, on top
of the existing ovr-editions pilot (everland:8501, ovr 7.1.1
Depot-pinned). One route written once:

| Route | People | Agents | MCP |
|---|---|---|---|
| `GET /spaces/:slug/snacks` | HTML + no-JS schema forms | Markdown | tool |
| `POST /spaces/:slug/snacks/configure` | form submit | Markdown result | tool |

## Where ovr fits (no duplicate stack)

- **FeedMaster/MarkSmith Python stays the backend**: registry,
  SnackMachine secrets (presence only), drafts-only/push-only gates,
  Binder writes, scheduling state. REST JSON at
  `/api/feedmachine/data/*` is the contract.
- **ovr is the settings surface**: schema forms for Fred, Markdown
  for agents, MCP tools from the same handler — faces cannot drift.
  It calls FeedMaster REST; it holds no secrets and no state.
- **Vue Space settings** remains the rich in-app surface; ovr routes
  are the lean, no-JS, agent-native twin for snack config. Route
  metadata in Python (snack manifests: inputs/secrets/schedule/
  outputs) mirrors the ovr contract so both render the same fields.
- Passkey auth: ovr supports it; deferred until a route leaves
  tailnet. Bind loopback, Tailscale Serve in front, no custom domain.

Run: `npm install ~/Code/Depot/ovr/ovr-7.1.1.tgz && npm test &&
PORT=8502 npm start` (FEEDMACHINE_URL default http://127.0.0.1:8484).
Not deployed — Fred tap to run/Serve it.
