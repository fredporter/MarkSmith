# Backend Contracts

Lean ownership: dispatch -> Feedmachine, interest -> Feedmachine/Muse Interests, secret-store -> Snackbar. MarkSmith consumes, does not own. Registry: GET /api/contracts. No endpoint deleted until owner serves equivalent and frontend verified. Secrets metadata-only to agents, values never in docs/logs, user/workspace namespaces separate.
Secret-store done: MarkSmith broker client, legacy auto-migration, fail-closed writes. Next: interest (Feedmachine/Muse sync), dispatch (Feedmachine feed equivalent, then delete MarkSmith copy).
