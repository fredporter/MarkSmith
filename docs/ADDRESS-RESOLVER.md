# Address Resolver

Canonical address: fred/macbook/vault/<binder>/<document>[/<cell>]
Examples: fred/macbook/vault/fst/fst-20261215-0002-49bd51, fred/macbook/vault/fst/TASKS

- GET /api/resolve/<address> — JSON metadata (title/status/tier/vault_path/tailscale_url)
- GET /api/resolve/<address>?format=md — converted record / operating file markdown
- GET /fred/macbook/vault/<binder>/<document> — canonical path form on the backend
- Tailscale: https://macbook.tailc7bdeb.ts.net:8443/api/resolve/<address> (frontend proxy to backend)
- Read-only, fail-closed: unknown authority, traversal, binder/UID mismatch, missing record.
- UID lookup via Vault/index/uid-register.tsv; operating files BINDER/TASKS/CONTACTS/DOCS/RESEARCH.
- Env overrides: MARKSMITH_ADDRESS_USER, MARKSMITH_ADDRESS_DEVICE, MARKSMITH_TAILSCALE_BASE.
