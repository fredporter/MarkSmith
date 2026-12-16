# Snackbar universal secret store

Direction set 2026-12-16: one universal secret store, in Snackbar. Replaces scattered auth files (e.g. wp-operations auth.txt), per-product credential handling, and ucore-secrets dependency.

## Design

- **Backend**: macOS Keychain (Secure Enclave where available) is the vault; Snackbar is the broker. No plaintext secret files, no secrets in vaults/binders/repos, no hidden folders.
- **Namespaces**: `snackbar/<product>/<site-or-service>/<key>` e.g. `snackbar/wp-operations/travel/ssh`, `snackbar/marksmith/mcp/claude-token`.
- **Access**: per-client scoped grants (Muse, MarkSmith, wp-operations, Copilot), least privilege, approval prompt for first use and for export; use-without-reveal wherever possible (inject into process env / sign request, never print).
- **MCP surface**: `secrets.list` (names/metadata only), `secrets.grant`, `secrets.revoke`; **no `secrets.get` returning plaintext to agents**. Rotation and audit log (who/when/which key, never value).
- **Sync**: iCloud Keychain for Apple devices; no cloud copy outside Apple; backup = Keychain export under user control.
- **Migration**: inventory auth files -> import -> verify -> delete plaintext (receipted). wp-operations first.

## Guardrails

- Fail closed: missing grant = no secret, no fallback file.
- Clipboard never carries secrets by default; concealed pasteboard type when user explicitly copies.
- Audit log visible in Popcorn; anomalies surfaced in Snackbar assist check.
