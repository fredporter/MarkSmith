# Theme Packs and Accounts — Specs Sheet

Fred, 2026-12-24. Accounts are tied to the device/installation, local
only. No cloud account is created, ever. Identity lives in the local
identity store keyed by installation ID.

## $Variables / config

| Variable | Default | Meaning |
|---|---|---|
| $SPACE_NAME | (host, e.g. dell-mint) | Name of this Space, set in User Setup Story |
| $THEME_PACK | usx | The only theme. USX colours/styles always apply |
| $VERBIAGE_PACK | standard | Wording/labels pack; Terminally variants are verbiage only |
| $COLOR_SCHEME | system | Light / Dark / System (prefers-color-scheme, live) |
| $INTERFACE_FONT | inter | Inter / Merriweather / JetBrains Mono |
| $READING_FONT | merriweather | Inter / Merriweather / JetBrains Mono; code/terminal JetBrains Mono |
| $USER_NAME | Ghost | New/blank local user name |
| $USER_ROLE | ghost | New/blank local user role, read-only |
| $DEVELOPER_GATE | name=Wizard AND role=wizard | Opens developer scope / Muse Code backend lane |
| $ACCOUNT_SCOPE | device/installation, local-only | No cloud account creation |
| $DEVELOPER_INSTALL | 1 | Install switch; developer routes also need $DEVELOPER_GATE per request |

## Rules

- Ghost: name Ghost, role ghost. Read-only capability row: read global
  knowledge and public tombs only. No edit_preferences, no publish
  (local or cloud), no models, no cloud.
- Developer gate: profile name exactly Wizard AND canonical role
  wizard. A Wizard-role profile with another name does NOT open it.
  Enforced in execution_authority scope and per-request on
  /api/developer/*.
- Existing installs keep their profiles; only new/blank users seed Ghost.

## Theme and Verbiage packs

Fred, 2026-12-24 (supersedes Kingdom-default earlier that day):
**Theme = USX only**, the one actual theme for now. Colours and styles
always come from USX tokens; no other pack may override them
(frontend-vue/src/styles/themes/theme-packs.css carries no colour/style
rules).

Kingdom, Hitchhiker's Guide, Stranger Things, Lonely Planet and NetHack
live in the single **Terminally** pack as **verbiage variants only**:
wording, names and labels. Selecting one never changes colours, fonts,
radii or any style token.

Preferences (Settings → Appearance):
- Theme pack: USX (only option, default).
- Verbiage pack: Standard / Storytelling / Plain language / Technical,
  plus Terminally group (Kingdom, Hitchhiker's Guide, Stranger Things,
  Lonely Planet, NetHack).

Persistence: preferences `themePack: "usx"` + `verbiagePack`; setup
answers `theme_pack: "usx"` + `verbiage_pack`. Legacy saved
`themePack: "kingdom"` (etc.) migrates to `themePack: "usx"` +
`verbiagePack: "terminally-kingdom"`; legacy `terminologyPack` migrates
to `verbiagePack`. "Verbage"/"Terminology pack" are retired names; the
aligned term is **Verbiage pack**.

Colour scheme is Light, Dark or System (default System, follows
prefers-color-scheme live; legacy `auto` migrates to `system`).
Interface font defaults Inter, reading font Merriweather, code/terminal
JetBrains Mono; both selectors offer exactly those three, applied via
USX font tokens only. Prose code may also use Press Start 2P or
Bedstead. Display rule: [USX-DISPLAY-RULE.md](USX-DISPLAY-RULE.md).
Legacy font ids migrate: system/sans→inter, serif→merriweather,
mono→jetbrains-mono.
