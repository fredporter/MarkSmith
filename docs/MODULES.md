# Settings > Modules

Separate from uiHub main navigation: Settings gains a **Modules** tab with
one card for each installed repo (discovered from the Sonic registry in
`~/Code/SonicScrewdriver/registry.toml` plus wp-operations, installed =
present under `~/Code` with a `.git`), showing role, status, kind,
branch/head, repo and path, with an on/off toggle.

Safe disable: the toggle writes `~/Documents/Vault/Snackbar/modules.toml`
(text-editable, `[modules] id = true|false`) and appends an audit line to
`modules-audit.jsonl` beside it. It never deletes or moves code and never
touches data or secrets. Off reports status `disabled`, distinctly from
down; dependent surfaces show a degraded state. Re-enabling restores
exactly, no reinstall.

Core guard: MarkSmith cannot be turned off from inside MarkSmith (card
shown, toggle disabled, API refuses with 409). Snackbar off warns the
secret broker and device sync are unavailable; Feedmachine off warns
feeds/social are unavailable.

API: `GET /api/modules`, `PATCH /api/modules/{id}` `{enabled}`.
Backend: `backend/app/api/modules_api.py` (`is_module_enabled` for
consumers). Frontend: `ModulesPanel.vue` in the Settings Modules tab.
