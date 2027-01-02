# Backend Lean Queue

- ~~dispatch_api~~: FeedMaster HTTP equivalent + frontend canonical cutover; MarkSmith dispatch copies deleted, legacy aliases FeedMaster-owned (2026-12-18).
- ~~interest_api~~: FeedMaster/Muse HTTP equivalent + frontend canonical cutover; MarkSmith interest copies deleted, legacy aliases FeedMaster-owned (2026-12-18).
- ~~developer_api + advanced_tools~~: Wizard/Dev only, gated by MARKSMITH_DEV_MODE via `wizard_dev_enabled()` (2026-12-18).
- ~~secret_store_api~~: SnackMachine broker client, legacy migrated, env namespaces in SnackMachine REGISTRY (SnackMachine PR #1) (2026-12-18).
- ~~catalogue/catalog/apps/extensions~~: merged into one catalogue API `app/api/catalogue.py` (2026-12-18).
- Keep: federation/BitChat, binder/tasker/user_workflow/feed, archive_sync.
