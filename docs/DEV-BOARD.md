# Dev Board

Lean kanban: markdown, text-editable, no runtime. Muse CLI / agents read and update this file; Fred approves moves.

## Doing
- [x] Backend contracts registry dispatch/interest/secret (GET /api/contracts)
- [ ] Secret-store Snackbar wiring verified, strip MarkSmith copy
- [x] Interest Feedmachine/Muse equivalent, then strip
- [x] Dispatch Feedmachine equivalent, then strip
- [ ] Snackbar surface markup pass
- [ ] Feedmachine workspaces fredporter / fitzroysttheatre / grindrparody

## Next
- [ ] Skills/Agents/Feeds registry formalised
- [ ] global-knowledge out of Code to Public/Vault
- [x] MarkSmith Tailscale resolver fred/macbook/vault/<binder>/<uid> (GET /api/resolve/<address>, ?format=md)
- [ ] Snackbar first release GUI steps, then 1.0.0

## Done
- [x] Dashboard three columns, dynamic cards per repo
- [x] Grindr social feed carousel max 12
- [x] Songscribe upstream to Depot
- [x] uCode mode9 target 2.1G removed

## Dev Mode workspace
Advanced mode = Dev mode on. Dev mode is its own workspace, like CogSocial workspaces:
- workspace id dev, own settings: repos, board (this file), skills, MCP scopes, secret-store namespace snackbar/dev/
- Advanced cards/surfaces visible only in dev workspace
- User Workflow workspaces (fredporter, fitzroysttheatre) never see dev surfaces

Roles: Wizard role/profile swaps in during Dev/Advanced mode. Otherwise the User role profile is used. Role drives surfaces, MCP scopes, secret-store namespace and workspace settings.

## Backend lean merges queued
- dispatch_api -> Feedmachine dispatch/feed, remove uCodePlus path
- interest_api -> Feedmachine research/interest curation, linked to Muse interest
- ~~developer_api + advanced_tools_api gated Wizard/Dev workspace only~~ done 2026-12-18 (MARKSMITH_DEV_MODE, `register_developer_routes`)
- secret_store_api -> Snackbar contract, strip MarkSmith copy
- ~~catalogue/catalog/apps/extensions -> one catalogue API~~ done 2026-12-18 (PR catalogue-one-api)
