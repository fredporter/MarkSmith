# MarkSmith Documentation

**Active docs live here.** Historical and superseded docs are in
[`docs/archive/`](archive/). MarkSmith was formerly uCore — old-name
references in archived/historical docs are provenance, not current paths.

## Start here

| Doc | Purpose |
| --- | --- |
| [guides/README.md](guides/README.md) | Canonical user guides (quickstart, install, recovery) |
| [guides/QUICKSTART.md](guides/QUICKSTART.md) | First 5 minutes: Sonic 0.1.0 install → Setup Story → health proof |
| [ONE-VENV.md](ONE-VENV.md) | One canonical venv per device (`MarkSmith/backend/.venv`, Python 3.12) |
| [MODULES.md](MODULES.md) | Settings → Modules toggles |
| [PRODUCT_ROLES.md](PRODUCT_ROLES.md) | MarkSmith for Linux Server and MarkSmith for Mac |
| [GOALS-MISSIONS-LIBRARY.md](GOALS-MISSIONS-LIBRARY.md) | Goals = missions = binders, same UID |
| [MUSE-SYNC.md](MUSE-SYNC.md) | Muse ↔ MarkSmith sync map (sync, never duplicate) |
| [THEME-PACKS-AND-ACCOUNTS.md](THEME-PACKS-AND-ACCOUNTS.md) | USX only theme; Terminally verbiage variants only |
| [DISTRIBUTION-FAMILY.md](DISTRIBUTION-FAMILY.md) | Sonic/Snackbar/Feedmachine/MarkSmith roles |
| [FEEDMACHINE.md](FEEDMACHINE.md) | Feedmachine (Dell-canonical; Macs hosted-on-dell stub) |
| [INDEX.md](INDEX.md) | Central generated index — see its banner for currency |

## Current reality (2026-12-24)

Backend `8484`, frontend `5175`. Easy install via Sonic 0.1.0 (Linux
`.deb` bootstrap, Mac `.command` + sha256, one GitHub Releases link; no
tag yet, CmMint USB gate-1 pending). Host roles: Dell = Linux host,
iMac = Apple host, MacBook = workstation. Dell vault `~/Vaults/User`
(UnionFS retired); Mac vault `~/Documents/Vault`. Developer Mode in
Settings (Wizard workspace; user/developer tasks hidden from each
other) — not Advanced/Engineering mode. No Ollama on the Dell; Apple
Intelligence via the iMac Snackbar bridge. Secrets in the Snackbar
Secret Store only.

## Active specs and runbooks

| Doc | Purpose |
| --- | --- |
| [EXTENSION_REGISTER.md](EXTENSION_REGISTER.md) | Extension disposition, lifecycle and removal |
| [MCP_SETUP.md](MCP_SETUP.md) | Build and configure the MCP server |
| [USER_SETUP_VAULT_MCP_WORKSPACES.md](USER_SETUP_VAULT_MCP_WORKSPACES.md) | Vault and workspace setup |
| [SNACKBAR_SECRET_STORE.md](SNACKBAR_SECRET_STORE.md) | Secret Store (the only place keys live) |
| [SURFACE_OWNERSHIP.md](SURFACE_OWNERSHIP.md) | Canonical route and tab ownership |
| [COMPONENT_ARCHITECTURE_GUIDE.md](COMPONENT_ARCHITECTURE_GUIDE.md) | Frontend/backend architecture and USX design system |
| [USX-LAYOUT.md](USX-LAYOUT.md) / [USX-GATE.md](USX-GATE.md) | USX layout rules and audit gate |
| [USX-PROSE-SURFACE.md](USX-PROSE-SURFACE.md) | New reading page: columns, 9:16 / 4:3, Presentation View |
| [USX-DISPLAY-RULE.md](USX-DISPLAY-RULE.md) | Standardised type, plus/minus, faces, light/dark |
| [USX-CLICK-FLOW.md](USX-CLICK-FLOW.md) | Catalogue, document, edit; named readers |
| [GRIDCORE-PAGE-RULE.md](GRIDCORE-PAGE-RULE.md) | Mode 1 / Mode 7 page rule |
| [UCORE-PROSE-PRESENTATION-STORY-FORM.md](UCORE-PROSE-PRESENTATION-STORY-FORM.md) | Presentation View and Story Form spec |
| [ECOSYSTEM_STORAGE_ARCHITECTURE.md](ECOSYSTEM_STORAGE_ARCHITECTURE.md) | Canonical storage, credentials and drift controls |
| [UDOS_HOME_MIGRATION.md](UDOS_HOME_MIGRATION.md) | Runtime/vault boundary and safe migration |

## Archive

See [`docs/archive/`](archive/) for completed milestones, deprecated
runbooks, and historical handovers. Archived docs may name uCore,
per-repo venvs, Ollama-on-Dell, theme packs as equal themes, or
Advanced/Engineering mode — all superseded by the reality box above.
