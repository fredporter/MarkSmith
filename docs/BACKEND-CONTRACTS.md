# Backend Contracts

Lean ownership: dispatch -> Feedmachine, interest -> Feedmachine/Muse Interests, secret-store -> Snackbar. MarkSmith consumes, does not own. Registry: GET /api/contracts. No endpoint deleted until owner serves equivalent and frontend verified. Secrets metadata-only to agents, values never in docs/logs, user/workspace namespaces separate.
Secret-store done: MarkSmith broker client, legacy auto-migration, fail-closed writes. Dispatch + interest contracts landed in Feedmachine (PR #1); secret env namespaces enumerated in Snackbar REGISTRY (PR #1). Next: frontend cutover, then delete MarkSmith dispatch/interest copies.
