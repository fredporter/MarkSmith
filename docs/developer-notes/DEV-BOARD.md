# Dev Board

Lean kanban: markdown, text-editable, no runtime. Muse CLI / agents read and update this file; Fred approves moves.

## Doing
- [x] Backend contracts registry dispatch/interest/secret (GET /api/contracts)
- [ ] Secret-store SnackMachine wiring verified, strip MarkSmith copy
- [x] Interest FeedMaster/Muse equivalent, then strip
- [x] Dispatch FeedMaster equivalent, then strip
- [ ] SnackMachine surface markup pass
- [ ] FeedMaster workspaces fredporter / fitzroysttheatre / grindrparody

## Next
- [ ] Skills/Agents/Feeds registry formalised
- [ ] global-knowledge out of Code to Public/Vault
- [x] MarkSmith Tailscale resolver fred/macbook/vault/<binder>/<uid> (GET /api/resolve/<address>, ?format=md)
- [ ] SnackMachine first release GUI steps, then 1.0.0

## Done
- [x] Dashboard three columns, dynamic cards per repo
- [x] Grindr social feed carousel max 12
- [x] Songscribe upstream to Depot
- [x] uCode mode9 target 2.1G removed

## Dev Mode workspace
Advanced mode = Dev mode on. Dev mode is its own workspace, like CogSocial workspaces:
- workspace id dev, own settings: repos, board (this file), skills, MCP scopes, secret-store namespace snackbar/dev/
- Advanced cards/surfaces visible only in dev workspace
- User Workflow workspaces (fredporter, fitzroysttheatre) never see dev surfaces

Roles: Wizard role/profile swaps in during Dev/Advanced mode. Otherwise the User role profile is used. Role drives surfaces, MCP scopes, secret-store namespace and workspace settings.

## Backend lean merges queued
- dispatch_api -> FeedMaster dispatch/feed, remove uCodePlus path
- interest_api -> FeedMaster research/interest curation, linked to Muse interest
- ~~developer_api + advanced_tools_api gated Wizard/Dev workspace only~~ done 2026-12-18 (MARKSMITH_DEV_MODE, `register_developer_routes`)
- secret_store_api -> SnackMachine contract, strip MarkSmith copy
- ~~catalogue/catalog/apps/extensions -> one catalogue API~~ done 2026-12-18 (PR catalogue-one-api)

## Triaged backlog — 2026-12-27

Checked everland / agentdigital / wonderland: markup-notes, Cronova
Wizard reports, wiki submission queue, TODO/backlog docs, parked setup
stories, open PRs. Grouped and deduped against Doing/Next above — items
already there (secret-store strip, SnackMachine markup, FeedMaster
workspaces, registry formalised, global-knowledge move, SnackMachine 1.0.0)
are not repeated. Concurrent sandboxes `muse-dev-mode-queue-filter` and
`muse-remove-markup-feedback` were clean at main when checked; coordinate
with those lanes, do not duplicate them.

- [ ] Dev Mode: parse this board into Developer Tasks — DevFlowPanel
  roadmap is hardcoded and the tasker API excludes dev boards (boards
  empty on everland), so Dev Flow tasks are not actually listed in
  Developer Mode yet
- [ ] Markup-notes canonical home + sync + status markers: 71 notes to
  2026-12-25 identical on agentdigital/wonderland, everland stale at 40
  notes to 2026-12-19, no status markers anywhere (Wizard pending
  decision, Binder Librarian r3); audit residual 24–25 Dec notes against
  landed work (PR #209, modules, setup-story simplification) — open
  residuals include FeedMaster spelling decision, Spaces default/User
  Vault expansion, Developer-tab consolidation, kanban/editor alignment
- [ ] Wizard USX standardisation: review/merge Cursor restyle PRs
  (MarkSmith #219, PublishSmith #2, Groovebox #3, HomeNook #6,
  wp-operations #1), then re-measure against Wizard baselines (google 80,
  documentation 74, dispatch 39, recipes 36, browserui 23, snackbar 16,
  workflow 12, wp-operations 21, Sonic adjusted 36, PublishSmith 9);
  Public webhost (113) is queue head and still unmeasured; Light scheme
  and `.usx-page` frame adoption unmeasured on most surfaces
- [ ] USX gate blind spots: audit gate skips `.html` (wp-operations
  reports 0, real 21), `.ts` inline styles (diagramHydrator), generated
  HTML (PublishSmith compiler, Sonic panel-preview), archived TSX
  (Groovebox); molecules/organisms registry claims all components but
  registers 14 of 66, MarkdownPreview duplicated, UButton has no type prop
- [ ] Markup Triage sweep (M1–M5, unchanged r1–r3): 98 untyped form
  buttons, v-html register, literal/`:style` inline styles,
  target=_blank without rel, unlabelled inputs and missing focus rings
- [ ] GridCore Layout (r3): getViewportCells ignores pan/layer,
  fractional/NaN geometry unguarded, composeSpreadRows counts UTF-16
  units, astral sextants split by charAt, 40-col sets serve 80-col
  masthead, geo uCode calibration/encoder edge cases, book-spread
  renderer consumer still unwired (Vue wiring is Codex lane)
- [ ] Feed Validator residuals (r3): fetch size cap, corrupt poll state
  raises, BOM/malformed JSON Feed and DTD entity expansion, script/style
  leaking into summaries, relative and javascript: links raw, Google
  parser missing-id collisions and YAML-unsafe frontmatter, contracts
  binder/date match check, NNTP html-only items empty
- [ ] Binder Librarian residuals: Vault per-binder register stubs (82B),
  receipts split 3/6, stale in-Vault global-knowledge clone and Memory
  tree on agentdigital (central UID register at 1,108 rows is done —
  do not redo)
- [ ] Secret Auditor residuals: verify the 2026-12-26 key rotation
  (88fefe56) closes tracked-key findings S1/S3, close .gitignore baseline
  gaps (CogSocial, OllamaAddon, ecosystem, Apps, wpmudev-remote); no
  secret values in files, logs or commits
- [ ] Wiki submissions: review the one pending submission (Map Reading,
  everland queue; agentdigital/wonderland queues empty — queue does not
  sync between hosts) and rights-review the 239 held June Public
  contributor conversions before any enters via Submission
- [ ] Setup stories parked: Google Photos Takeout parked on everland
  until 2026-12-28 (Fred manual, 3 steps; outstanding 0 on all three
  hosts) — unpark and verify completion after 28 Dec, nothing else parked
- [ ] Sonic 0.1.0: CmMint USB F12 bare-metal retest with the Sonic
  ISO+exFAT overlay, rebuild release artifacts from the tag commit with
  fresh sha256sums, finalise changelog date, tag and publish GitHub
  Release; triage dependabot PRs #2, #4, #6, #7, #11
- [ ] Maintenance service stubs: implement or retire backup / restore /
  archiving / composting / reboot / shutdown TODOs in
  `backend/app/services/maintenance/maintenance_service.py`
- [ ] Feed automation evaluation in TODO.md (Nov): uFlow scheduling
  baseline, Huginn pilot, Node-RED composition, Tokio evaluation —
  decide, schedule or close the stale plan
- [ ] HomeNook: fix unbuildable console (`@udos/usx-tokens` alias points
  at absent uCore; tokens now in MarkSmith `packages/usx-tokens`), wire
  store MCP TODO, Music Rewind tile rendering and full-screen embed
- [ ] Groovebox: all hash routes render Composer body only, nav overflows
  at narrow widths, archived React tree retire-or-keep decision
- [ ] uCode teletext: next decade base is Fred's call (allocation
  register 74 used / 826 free, b621fe3); missing AFTER_HOURS_TELETEXT.md
  queued by Docs Indexer
- [ ] Cronova: cut over from shadow report-only job by job with Fred's
  per-job approval; Wizard roster next is Public webhost or roster wrap;
  sync Wizard reports to wonderland (none) and everland (subset to
  wp-operations; agentdigital holds all 42)
- [ ] Docs: update GRID_ALGEBRA_COLUMN_SPECS v2.0 for the 6-column shell
  (MarkSmith PR #219 left-open), and restyle-or-record hosted repos not
  covered by that PR (udo.guide, udo.place, global-knowledge, udos-docs,
  uCoreWP, uEngineering)
