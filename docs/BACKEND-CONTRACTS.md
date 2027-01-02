# Backend Contracts

Lean ownership: secret-store -> SnackMachine. MarkSmith consumes, does not
own FeedMaster dispatch or interests. Registry: GET /api/contracts. Secrets
metadata-only to agents, values never in docs/logs, user/workspace
namespaces separate.
Secret-store done: MarkSmith broker client, legacy auto-migration,
fail-closed writes.
The 2027 strip removes FeedMaster HTTP adapters from MarkSmith.
`/api/feedmachine/*` is unregistered.
