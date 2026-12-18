# Backend Lean Queue

- dispatch_api: Feedmachine contract landed (feedmachine/dispatch.py, Feedmachine PR #1); MarkSmith serves HTTP until frontend cutover verified, then delete copy.
- interest_api: Feedmachine/Muse contract landed (feedmachine/interests.py, Feedmachine PR #1); MarkSmith serves HTTP until frontend cutover verified, then delete copy.
- ~~developer_api + advanced_tools~~: Wizard/Dev only, gated by MARKSMITH_DEV_MODE via `wizard_dev_enabled()` (2026-12-18).
- ~~secret_store_api~~: Snackbar broker client, legacy migrated, env namespaces in Snackbar REGISTRY (Snackbar PR #1) (2026-12-18).
- ~~catalogue/catalog/apps/extensions~~: merged into one catalogue API `app/api/catalogue.py` (2026-12-18).
- Keep: federation/BitChat, binder/tasker/user_workflow/feed, archive_sync.
