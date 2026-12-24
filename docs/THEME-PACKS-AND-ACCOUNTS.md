# Theme Packs and Accounts — Specs Sheet

Fred, 2026-12-24. Accounts are tied to the device/installation, local
only. No cloud account is created, ever. Identity lives in the local
identity store keyed by installation ID.

##  / config

| Variable | Default | Meaning |
|---|---|---|
|  | (host, e.g. dell-mint) | Name of this Space, set in User Setup Story |
|  | kingdom | Active theme pack (Settings → Appearance → Theme pack) |
|  | Ghost | New/blank local user name |
|  | ghost | New/blank local user role, read-only |
|  | name=Wizard AND role=wizard | Opens developer scope / Muse Code backend lane |
|  | device/installation, local-only | No cloud account creation |
|  | 1 | Install switch; developer routes also need  per request |

## Rules

- Ghost: name Ghost, role ghost. Read-only capability row: read global
  knowledge and public tombs only. No edit_preferences, no publish
  (local or cloud), no models, no cloud.
- Developer gate: profile name exactly Wizard AND canonical role
  wizard. A Wizard-role profile with another name does NOT open it.
  Enforced in execution_authority scope and per-request on
  /api/developer/*.
- Existing installs keep their profiles; only new/blank users seed Ghost.

## Theme packs

Default: Kingdom. A Space can be a Kingdom (RPG parchment, serif, gold),
or Hitchhikers Guide to the Galaxy (dont panic), Stranger Things
(Upside Down neon), Lonely Planet (guidebook blue), NetHack (ASCII
dungeon), or plain USX. Packs override USX semantic tokens only
(frontend-vue/src/styles/themes/theme-packs.css); choice persists in
preferences (themePack) and setup answers (theme_pack).
