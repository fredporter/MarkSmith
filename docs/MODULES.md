# Settings > Modules

Separate from uiHub main navigation: Settings gains a **Modules** tab with
one card for each installed repo (discovered from the Sonic registry in
`~/Code/SonicScrewdriver/registry.toml` plus wp-operations, installed =
present under `~/Code` with a `.git`), showing role, status, kind,
branch/head, repo and path, with an on/off toggle.

Safe disable: the toggle writes `Snackbar/modules.toml` under the vault
(text-editable, `[modules] id = true|false`) and appends an audit line to
`modules-audit.jsonl` beside it. It never deletes or moves code and never
touches data or secrets. Off reports status `disabled`, distinctly from
down; dependent surfaces show a degraded state. Re-enabling restores
exactly, no reinstall.

Core guard: MarkSmith cannot be turned off from inside MarkSmith (card
shown, toggle disabled, API refuses with 409). SnackMachine off warns the
secret broker and device sync are unavailable; FeedMaster off warns
feeds/social are unavailable. FeedMaster is Dell-canonical (Google lane
Dell-only); on Macs it is a hosted-on-dell stub, so its card there does
not imply a local FeedMaster install.

Vault paths: Mac `~/Documents/Vault`, Dell `~/Vaults/User` (UnionFS
retired). Known gap (2026-12-24): `backend/app/api/modules_api.py` still
hard-codes `~/Documents/Vault/Snackbar/modules.toml` on every host, so on
the Dell the file currently lands under `~/Documents/Vault`, not
`~/Vaults/User` — code fix owed, this doc does not claim otherwise.

API: `GET /api/modules`, `PATCH /api/modules/{id}` `{enabled}`.
Backend: `backend/app/api/modules_api.py` (`is_module_enabled` for
consumers). Frontend: `ModulesPanel.vue` in the Settings Modules tab.
