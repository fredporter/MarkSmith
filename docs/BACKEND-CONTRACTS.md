# Backend Contracts

Lean ownership: dispatch -> FeedMaster, interest -> FeedMaster/Muse Interests, secret-store -> SnackMachine. MarkSmith consumes, does not own. Registry: GET /api/contracts. Secrets metadata-only to agents, values never in docs/logs, user/workspace namespaces separate.
Secret-store done: MarkSmith broker client, legacy auto-migration, fail-closed writes.
Dispatch + interests done: FeedMaster registers HTTP routes and owns domain logic; MarkSmith supplies host paths/integrations through backend/app/api/feedmachine_adapter.py. Frontend canonical endpoints are /api/feedmachine/dispatch/*, /api/feedmachine/interests*, and /api/feedmachine/binder/{binder_id}/interests. Legacy /api/dispatch/*, /api/profile/interests*, and /api/binder/{binder_id}/interests aliases are FeedMaster-owned compatibility for stored links/assets only.
