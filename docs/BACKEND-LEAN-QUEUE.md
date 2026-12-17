# Backend Lean Queue

- dispatch_api: live frontend (DispatchStoryView, NotebookBinderPanel) — merge toward Feedmachine feed contract, do not delete until Feedmachine serves /api/dispatch equivalent.
- interest_api: to Feedmachine / Muse interest curation.
- developer_api + advanced_tools: Wizard/Dev workspace only, gated by MARKSMITH_DEV_MODE.
- secret_store_api: Snackbar owns store; MarkSmith consumes contract, strip copy after wiring.
- catalogue/catalog/apps/extensions: merge into one catalogue API (SnackMachine boundary).
- Keep: federation/BitChat, binder/tasker/user_workflow/feed, archive_sync.
