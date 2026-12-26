# Device Modules

Modules (System > Modules) are configurable per home-network device.

| Device | Platform | Shows | Never shows |
|---|---|---|---|
| dell-mint | linux | google-plugin, homenook, sonicscrewdriver, wp-operations, feedmachine, cross-platform | apple-snacks, ollama-addon, groovebox |
| imac | macos | apple-snacks, ollama-addon, groovebox, cross-platform | google-plugin, homenook, sonicscrewdriver, wp-operations, feedmachine |
| macbook | macos | apple-snacks, groovebox, cross-platform | google-plugin, homenook, sonicscrewdriver, wp-operations, feedmachine, ollama-addon |

Config sheet: `~/Documents/Vault/Snackbar/modules.toml`, global `[modules]`
defaults layered with per-device `[device.<id>.modules]` overrides.
API: `GET /api/modules?device=dell-mint|imac|macbook`,
`GET /api/modules/devices`, `PUT /api/modules/config`
`{"device":"imac","modules":{"ollama-addon":true}}`,
`PATCH /api/modules/{id}` with optional `device`.
Catalogue entries carry `platforms` + `capabilities`; device list aligns
with HomeNook heart `/network` registry (dell-mint/imac/macbook).
Safe disable only; MarkSmith core cannot be turned off.

Product roles: MarkSmith for Linux Server on dell-mint / everland, and
MarkSmith for Mac on the Macs. See `docs/PRODUCT_ROLES.md`.

Feedmachine canonical host is dell-mint (2026-12-24): catalogue
platforms `["linux"]`, enabled on dell-mint, not offered on
iMac/MacBook. macOS MarkSmith backends register no Feedmachine routes;
`GET /api/feedmachine/social/workspaces` returns the honest
`hosted_on: dell-mint` stub with the tailnet URL. See Feedmachine
`docs/HOME-NETWORK.md`.

## Ollama declared-only (2026-12-24)

Ollama was removed from Dell, was never installed on the iMac, and the
MacBook service is dead (broken model-store symlink archived). The
`ollama-addon` module therefore shows on the iMac only, as
`status: declared`, `declared_only: true`, `enabled: false` until Fred
installs the binary + one general model (`llama3.2:3b`) via the
OllamaAddon Setup Story and opts in with `UCORE_OLLAMA_ENABLED=1`.
The MarkSmith Ollama provider ships disabled/demoted (not priority 1
dead localhost), the `ollama_models` skill ships disabled, and module
registry rows never claim `enabled` + `installed` for a module with no
checkout on that host (virtual rows are `declared`).
Apple Intelligence is first for writing/summarise in
`config/model-policy.json`.
