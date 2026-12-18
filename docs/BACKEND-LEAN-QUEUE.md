# Backend Lean Queue

- dispatch_api: live frontend (DispatchStoryView, NotebookBinderPanel) — merge toward Feedmachine feed contract, do not delete until Feedmachine serves /api/dispatch equivalent.
- interest_api: to Feedmachine / Muse interest curation.
- ~~developer_api + advanced_tools~~: Wizard/Dev only, gated by MARKSMITH_DEV_MODE via `wizard_dev_enabled()` (2026-12-18).
- secret_store_api: Snackbar owns store; MarkSmith consumes contract, strip copy after wiring.
- ~~catalogue/catalog/apps/extensions~~: merged into one catalogue API `app/api/catalogue.py` (2026-12-18).
- Keep: federation/BitChat, binder/tasker/user_workflow/feed, archive_sync.
