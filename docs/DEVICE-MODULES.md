# Device Modules

Modules (System > Modules) are configurable per home-network device.

| Device | Platform | Shows | Never shows |
|---|---|---|---|
| dell-mint | linux | google-plugin, homenook, cross-platform | apple-snacks, ollama-addon |
| imac | macos | apple-snacks, ollama-addon, cross-platform | google-plugin, homenook |
| macbook | macos | apple-snacks, cross-platform | google-plugin, homenook, ollama-addon |

Config sheet: `~/Documents/Vault/Snackbar/modules.toml`, global `[modules]`
defaults layered with per-device `[device.<id>.modules]` overrides.
API: `GET /api/modules?device=dell-mint|imac|macbook`,
`GET /api/modules/devices`, `PUT /api/modules/config`
`{"device":"imac","modules":{"ollama-addon":true}}`,
`PATCH /api/modules/{id}` with optional `device`.
Catalogue entries carry `platforms` + `capabilities`; device list aligns
with HomeNook heart `/network` registry (dell-mint/imac/macbook).
Safe disable only; MarkSmith core cannot be turned off.

Feedmachine canonical host is dell-mint (2026-12-24): catalogue
platforms `["linux"]`, enabled on dell-mint, not offered on
iMac/MacBook. macOS MarkSmith backends register no Feedmachine routes;
`GET /api/feedmachine/social/workspaces` returns the honest
`hosted_on: dell-mint` stub with the tailnet URL. See Feedmachine
`docs/HOME-NETWORK.md`.
