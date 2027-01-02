# 2027 MarkSmith strip audit

Report only. No code deleted. Muse fine-tunes disposition with Fred
before any strip.

Audited Saturday 2 January 2027 on agentdigital (iMac), worktree
`agent/cursor/strip-audit` at `cbce07e9`. Method follows
`skills/retire-or-keep-audit/SKILL.md`: inventory first, size, last
commit, live references, then one disposition per item.

Last commit is the last code change, not last human use. Access logs
were not available, so runtime last-use is unproven. A Vite route
returning 200 means the SPA shell is served, not that someone used
that surface today.

## Live proof on this host

| Check | Result |
| --- | --- |
| `GET http://127.0.0.1:8484/api/health` | 200 `{"status":"ok"}` |
| Frontend `http://127.0.0.1:5175/` | 200 |
| `GET /api/skills` | 200, `count` 45 runtime skills |
| `GET /api/agent-shells/skills` | 200, 27 repo skills, `invalid` empty |
| `GET /api/ui-hub/cards` | 200, 9 cards. API reports directory `~/Code/.udos/ui-hub/cards`, which does not exist on this host. Live cards come from `~/Code/*/card.json`. |
| `GET /api/knowledge/editions/status?destination=local` | 200, `active` null, 0 files |
| `GET /api/docker/ps` | 404 |
| `GET /api/wrangler` | 404 |
| `GET /api/containers` | 404 |
| `POST /api/publish/binder` via GET | 405 (route exists, POST only) |

Frontend paths that returned 200 on `:5175`: `/`, `/workflow`,
`/vault`, `/documentation`, `/system`, `/snackbar`, `/feeds`, `/ucode`,
`/sonic`, `/homenook`, `/groovebox`, `/google`, `/dreamscape`,
`/bitchat`, `/media`, `/library`, `/embedded/editor`, `/meals`,
`/decisions`, `/setup`, `/social/setup`, `/ucode-plus`, `/developer`,
`/server`, `/apple`, `/publish`, `/snacks`, `/workflow?tab=publish`.

`/publish` and `/snacks` have no dedicated Vue route. The SPA still
answers 200. The UI hub card for PublishSmith points at `/publish`.

## Size snapshot

| Tree | Files | Lines (text) |
| --- | ---: | ---: |
| `backend/app/api` | 71 | 23,241 |
| `backend/app/services` | 168 | 52,045 |
| `frontend-vue/src/surfaces` | 227 | 63,405 |
| `skills` | 36 | 1,889 |
| `packages` | 40 | 9,515 |
| PublishSmith repo (read-only sibling) | 57 text files | 5,815 |

Last commits on this worktree: backend `1a5b7ae2` (2026-12-29 13:19
AEST), frontend-vue `cbce07e9` (2026-12-29 14:44 AEST), skills
`c06b295c` (2026-12-29 11:13 AEST).

## Keep — MarkSmith as uCore

These stay in MarkSmith. Disposition: **keep**.

| Item | Surface / path | Size | Last commit | Live reference |
| --- | --- | --- | --- | --- |
| Vault | `/vault` `VaultRecordsSurface.vue`; `backend/app/api/vault_api.py` | 86 + 102 lines | 2026-12-11 / 2026-12-18 | `/vault` 200; vault paths in `/api/skills` runtime (`~/Documents/Vault`, Shared, Public) |
| Side-by-side editor | `EditorPanel.vue` split view; Workflow editor tab; `/embedded/editor` | EditorPanel 716 lines; EmbeddedDocEditor 269; workflow surface 10,591 lines / 35 files | EditorPanel 2026-12-24; workflow 2026-12-29 | `/workflow` and `/embedded/editor` 200. `stores/workflow.ts` comments say an older pane toggle was deprecated in favour of Markdown WYSIWYG; `EditorPanel.vue` still implements Markdown + Preview split. Keep the retained editor; do not rip it out. |
| Skills | `skills/*/SKILL.md`; `/api/agent-shells/skills`; System skills panels | 27 canonical skill folders | 2026-12-29 | Live API lists all 27 names. Bundled-core subset is specified in Snackbar `docs/SKILLS-LIBRARY.md`. |
| Documentation reader | `/documentation` | 5,734 lines / 12 files | 2026-12-27 | `/documentation` 200. USX reader is the local face of published prose. |
| GitHub Pages prose publishing (minimal) | See absorb path below | gh-pages template in `packages/usx-tokens` | 2026-12-28 | `~/Public` serves USX; edition status API answers. Remote GitHub Pages deploy is not proven in this repo (`docs/plans/PRODUCT_REFACTOR_P0_DELTA_2026-12-12.md`). |

Also keep as personal substrate, not named in the brief's keep list
but required for the vault/editor to work: MCP gateway, Setup Story
(lean), Secret Store *client* (values stay in Snackbar), route
descriptors.

## Absorb — PublishSmith prose into MarkSmith

Disposition: **merge into MarkSmith** as super-simple GitHub Pages
publishing of prose. No fold happened in this audit.

### What exists today

PublishSmith (`~/Code/PublishSmith`, sibling repo, not edited here):

- Clean-edition compiler, content tiers fail-closed, Hugo adapter
  (`udos_publishing/src/hugo_adapter.py`, 353 lines).
- WordPress bridge (`wordpress.py`, 122 lines) and cloud adapter —
  commercial / Agent Digital, not the personal GitHub Pages path.
- `pages/build.py` builds checked-in starter sites for `udo.guide` /
  `udo.place`. It does not ingest arbitrary vault posts.
- UI hub card `publishsmith` → `/publish`.

MarkSmith publishing already in tree:

- Workflow Publish panel (`PublishPanel.vue`, 487 lines): Local site
  (Jekyll) and Markdown library. Cloud publish button is disabled
  ("soon").
- `POST /api/user/workflow/publish-jekyll`
- `POST /api/binder/{binder_id}/publish`
- `POST /api/publish/binder` (Tomb bundle fixture)
- Knowledge edition install: stage / verify / activate / rollback /
  status
- USX GitHub Pages edition template:
  `packages/usx-tokens/templates/gh-pages-edition/` (`index.html`,
  `usx.css`, `.nojekyll`, reader). Documented in
  `docs/USX-STYLESHEET.md`. Copy to a Pages repo root; no wrangler.

### Minimal path into MarkSmith

Keep this sequence. Drop WordPress, Spaces, Cloudflare workers, and
media-studio from the personal lane.

1. Author prose in the vault / side-by-side editor.
2. MarkSmith checks content tier fail-closed (`local-only` stays
   local; publish needs an explicit published tier). Reuse
   PublishSmith tier rules rather than inventing a second checker.
3. Compile a clean edition: strip private frontmatter and local
   paths. Hugo adapter or the existing Jekyll local-site path both
   already exist; pick one renderer and keep USX CSS byte-identical.
4. Write the static edition into the GitHub Pages template
   (`gh-pages-edition` + `.nojekyll`).
5. Human review, then a tap to publish. Receipt with hashes. No
   auto-publish, no schedule.
6. Optional local mirror under `~/Public` using the same USX bytes.

WordPress commercial publishing stays with Agent Digital /
wp-operations. It is not part of this absorb.

Live gap: `/publish` is advertised by the hub card and is not a
canonical Vue route. The working UI today is `/workflow?tab=publish`.

## Dispose — proposed, not executed

Each row is a proposal. Approval still sits with Fred. Disable or
hide before delete.

### Business / marketing surfaces

| Item | Evidence | Proposal |
| --- | --- | --- |
| FeedMaster surface `/feeds` | 9 files, 1,085 lines; last commit 2026-12-29; live 200; hub card `feedmachine` | **Dispose from MarkSmith.** Home is Agent Digital / FeedMaster absorb. |
| `/social` and `/social/setup` | Router redirects `/social` to `/feeds`; SocialSetupSurface live 200 | **Dispose from MarkSmith** with FeedMaster social. |
| Google Workspace `/google` | `google_lane_api.py` 277 lines; last commit 2026-12-29; live 200 | **Dispose from MarkSmith.** Linux/Google lane paused; Sonic owns that lane. |
| Space CogSocial / Cloudflare worker setup | `space_api.py` 337 lines; Setup Story Cloudflare steps; "Never wrangler login" | **Dispose from MarkSmith.** Agent Digital Spaces own pixels and workers. |
| Dreamscape `/dreamscape` | 802 lines; last commit 2026-11-26; live 200 | **Dispose candidate.** No 2027 keep claim. Unproven personal use. |
| BitChat `/bitchat` | 1,255 lines; last commit 2026-12-24; live 200 | **Nice to have** until Fred names a keep test. Not in the 2027 keep list. |
| Chat / Intelligence APIs | `chat.py` 902 lines; comment in `routes.py`: "chat UI retired, Muse is assistant" | **Dispose built-in AI chat.** MCP remains. |
| `/developer` | Router already redirects `/developer` to `/` | Already hidden. Leave the redirect. Developer API still 1,241 lines — separate engineering call. |

`setup_stories_api.py` is 2,579 lines and still carries FeedMaster /
Cloudflare wizard steps. Strip those steps only with Setup Story
approval. Do not add story surface.

### Global UI hub

| Item | Evidence | Proposal |
| --- | --- | --- |
| Dashboard as hub `/` | `DashboardSurface.vue` 2,500 lines / 4 files; last commit 2026-12-29; live 200 | **Dispose the global hub.** 2027 plan: each product gets its own menu icon. MarkSmith keeps a simple vault/editor home, not a card matrix of every sibling product. |
| `GET /api/ui-hub/cards` | `ui_hub_cards_api.py` 226 lines; last commit 2026-12-18; live 9 cards: feedmachine, groovebox, homenook, publishsmith, snackbar, snackmachine, sonic, ucode, wp-operations | **Dispose** after products have their own icons. Cards currently advertise sibling products inside MarkSmith. |
| Frontend package name `@udos/ui-hub-vue` | `frontend-vue/package.json`; root `package.json` scripts | Rename later with the hub strip. Not a delete-the-frontend call. |
| Surface runtime id `ui-hub` | `backend/app/services/surface_runtime.py`; tests start/stop `ui-hub` | Same hub identity. Retire with the dashboard hub. |

Hub cards for Groovebox, HomeNook, Sonic, uCode, Snackbar are
**other products**, not MarkSmith keepers. Their MarkSmith surfaces
(`/groovebox`, `/homenook`, `/sonic`, `/ucode`, `/snackbar`) should
fold out to those products. uCode teletext/runtime currently boots
inside MarkSmith (`backend/app/core/snackbar.py` registers uCode
routes). That fold is a later uCode brief, listed here so it is not
mistaken for a keep.

### Docker / container APIs

| Item | Evidence | Proposal |
| --- | --- | --- |
| HTTP Docker API | `backend/app/api/docker.py` absent. Live `GET /api/docker/ps` 404. `services_api.py` removed docker from host tools (`_REMOVED_TOOLS = {"ollama", "docker"}`). | HTTP surface already gone. **Dispose leftover references** listed below. |
| `/api/containers` | Live 404. Docs still mention `ContainerManager` / `/api/containers` as unreformed. | Already unreachable. Sweep docs when stripping. |
| App catalogue Docker runner | `backend/app/services/app_catalogue/runner.py` 252 lines; last commit 2026-12-11; `catalogue.py` 912 lines / 25 routes | **Dispose from MarkSmith** if the personal runtime must not run containers. Confirm first whether Depot WordPress-home still needs a local container on Linux — that is a Sonic/Agent Digital question, not a silent delete. |

### Wrangler API

No `wrangler` API module. Live `GET /api/wrangler` 404. Remaining
hits are prose telling operators never to run `wrangler login`, in
FeedMaster Cloudflare setup. **Dispose those Cloudflare/wrangler
setup paths from MarkSmith** with the Space/marketing strip. Do not
add a wrangler API.

## Surfaces that belong to another product

Not deleted. Named so the strip does not treat them as MarkSmith keep.

| Surface | Route | Owner after 2027 carve-up |
| --- | --- | --- |
| SnackMachine / SnackShack | `/snackbar`, `/snacks` | Snackbar |
| Sonic | `/sonic` | Sonic family |
| HomeNook | `/homenook` | Sonic family |
| Groovebox | `/groovebox` | Sonic family |
| uCode / uCode+ | `/ucode`, `/ucode-plus`, `/media` | uCode |
| FeedMaster | `/feeds` | Agent Digital |
| WordPress operations | `/wordpress` (redirects to System S340) | wp-operations |
| PublishSmith card | `/publish` | Absorb prose path into MarkSmith; retire the separate hub card |

Personal binders `/meals` and `/decisions` (live 200, last commit
2026-12-27) match MarkSmith keep skills `weeknights-meal-binder` and
decision work. Keep unless Fred says otherwise.

## Remaining references

Intentional history in `docs/legacy/`, `docs/archive/`,
`docs/developer-notes/`, and `docs/plans/` is omitted below unless
the path is still wired.

### Docker / containers

- `seeds/ecosystem-registry.json` still lists `GET /api/docker/ps` → `handle_docker_ps`
- `docs/APP_CATALOGUE_SPEC.md` and older plans/handovers still say `ContainerManager` / `/api/containers` remain
- `backend/app/services/app_catalogue/runner.py` still drives Docker for app runs
- `backend/app/api/depot_api.py` still describes `wordpress-home` as a container
- Tests still mention docker as a host tool (`backend/tests/test_tools_registry.py`)

### Wrangler / Cloudflare

- `backend/app/api/setup_stories_api.py` — "Never wrangler login."
- `frontend-vue/src/surfaces/system/SpaceCogSocialPanel.vue` — same sentence
- `backend/app/api/space_api.py` and `feedmachine_adapter.py` still carry Cloudflare worker fields

### UI hub

- `backend/app/api/ui_hub_cards_api.py` and `backend/app/api/routes.py`
- `frontend-vue/src/api/uiHubCards.ts`, `DashboardSurface.vue`, router catch-all
- `backend/app/services/surface_runtime.py` (`ui-hub` / `uihub` / `frontend`)
- `frontend-vue/package.json` name `@udos/ui-hub-vue`
- Root `package.json` `pnpm --filter @udos/ui-hub-vue`
- USX comments naming `ui-hub-vue` as a consumer
- Repo `card.json` files that the live API actually served: Feedmachine, Groovebox, HomeNook, PublishSmith, SnackMachine, Snackbar, SonicScrewdriver, uCode, wp-operations
- Reported install directory `~/Code/.udos/ui-hub/cards` is absent on this host; `load_cards()` still serves sibling `~/Code/*/card.json`

### PublishSmith fold leftovers

- UI hub card route `/publish` with no Vue route of that name
- PublishSmith WordPress / cloud / media-studio code — keep out of the personal GitHub Pages path
- `docs/plans/PRODUCT_REFACTOR_P0_DELTA_2026-12-12.md` — GitHub Pages / WordPress adapters still unqualified

## Next step Fred owns

This file is the map. No strip, hide, archive, or delete until Fred
taps a named surface. First useful cut, if approved later: stop
advertising sibling products on the MarkSmith dashboard, then fold
the PublishSmith prose path in behind `/workflow?tab=publish` or a
real `/publish` route.
