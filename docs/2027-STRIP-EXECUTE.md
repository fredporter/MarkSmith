# 2027 MarkSmith strip execute

Sandbox `agent/cursor/strip-execute`. Git history is the archive.
This file records what each phase hid or removed. Muse audits. Fred
taps merge. No push from this worktree.

uCode runtime still boots inside MarkSmith
(`backend/app/core/snackbar.py` registers uCode routes). Fold-out is a
later uCode brief. Phase 1 hides the `/ucode` Vue surface only.

## Phase 1 — hide/disable

Code for these surfaces stays in the tree. Routes and APIs are
unreachable.

Hidden Vue paths (redirect `/`):

- `/feeds`, `/feedmachine`, `/social`, `/social/setup`
- `/google`, `/google-studio`
- `/dreamscape`, `/bitchat`
- `/groovebox`, `/homenook`, `/homenest`, `/sonic`
- `/ucode`, `/ucode-plus`, `/ucode2`, `/media`, `/teletext`, `/terminal`
- `/snackbar`, `/snackmachine`
- `/intelligence`, `/assistui`, `/assistant`

Hidden System Space / Cloudflare setup: `/system?tab=space` and
legacy workspace tabs redirect to Device Settings. Space tab removed
from System nav. Setup Story FeedMaster/Cloudflare steps stay in
`setup_stories_api.py` but `outstanding()` / `parked_stories()` omit
`feedmachine-*`.

Hidden APIs (unregistered in `routes.py`, modules kept):

- `GET /api/ui-hub/cards`
- Google lane `/api/google/*`
- Space `/api/system/space*`
- FeedMaster `/api/feedmachine/*`
- BitChat `/api/network/bitchat/*`

Chat `/api/chat*` was already unregistered. MCP gateway stays.
`/api/feed/*` stays: it is the task/activity feed, not the FeedMaster
surface.

Home `/` is a simple vault/editor/documentation/skills page. The old
hub card matrix remains in
`frontend-vue/src/surfaces/dashboard/DashboardHubSurface.vue`.

Kept reachable: `/vault`, `/workflow`, `/documentation`, `/embedded/editor`,
`/setup`, `/system`, `/server`, `/library`, `/meals`, `/decisions`,
`/apple`, `/linux`.

## Phase 2 — delete disposed code

Git history is the archive. Removed paths:

Frontend surfaces: `banana`, `bitchat`, `dreamscape`, `feedmachine`,
`google`, `groovebox`, `homenest`, `intelligence`, `media`, `snackbar`,
`sonic`, `ucode`, `dispatch`. Kept panels moved to `surfaces/system/`:
`SnackbarSnacksPanel`, `ClipboardPanel`, `AgentShellsPanel`.
`SnackbarInboxPanel` moved to `surfaces/workflow/panels/` because Mission
Control still uses it. Also removed hub leftovers `DashboardHubSurface.vue`,
Social dashboard panels, Space/CogSocial/Tailscale/Interests panels,
`api/uiHubCards.ts`, `api/feedmachine.ts`, `api/social.ts`.
Leftover Vue links that still pointed at disposed routes now go to
`/system`, `/server`, or `/workflow`.

Backend: `ui_hub_cards_api.py`, `google_lane_api.py`, `space_api.py`,
`feedmachine_adapter.py`, `bitchat_api.py`, `bitchat_store.py`,
`container_manager.py`, `app_catalogue/runner.py`.
Tailscale parse helpers moved into `network_probe.py`.
FeedMaster/Cloudflare Setup Stories no longer generated.
Catalogue container runs refused; Depot `wordpress-home` remains a
read-only `docker ps` probe and does not import the catalogue runner.

Package rename: `@udos/ui-hub-vue` → `@marksmith/frontend`.

## Phase 3 — PublishSmith absorb

Copied `content_tiers.py` from PublishSmith with attribution. Vault
prose needs `tier: published-cloud+mirrored-locally`; missing or
`local-only` fails closed. Clean edition strips private frontmatter
and local paths, renders with `docs_publish.markdown_to_html`, and
writes the USX `gh-pages-edition` template plus `.nojekyll`. Receipt
hashes wait for a human tap. No auto-publish or schedule.
Canonical Vue route: `/publish`.

## Brief 6b — leftovers

Peer Setup Story summaries omit `feedmachine-*`. Local outstanding
already omitted them. FeedMaster lives in Agent Digital; MarkSmith
does not add a replacement step.

`/workflow?tab=publish` and `/documentation?tab=publish` redirect to
canonical `/publish`. No second publish UI.
