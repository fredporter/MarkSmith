# Bangle Editor Upgrade Sprint — disposition (card `67f9a`)

Owner: uCore Engineering. Umbrella card `67f9a` (Act 6) with phase cards
`15754` P1, `6d418` P2, `3bb0c` P3, `1c160` P4, `9a806` P5, `b4a80` P6.
Verified against `main` at `2588d4c` in the primary checkout. This round is a
bounded verification/gap-closure pass (the K05/`780ec` pattern): the sprint
doc describes files as NEW that already exist and are mostly wired. Deferred
work stays with the phase cards (see "Remaining gaps").

Working assumptions adopted for this pass (operator decisions Q1–Q8 in the
plan round were not answered in this session; each is the plan's
recommendation and is recorded here so dissent is easy):

- **Q1 board order:** edges recorded in the delivery-order amendment; no
  board rows moved by code.
- **Q2 canonical path:** workflow-store/`EditorPanel`-props (live today via
  `WorkflowSurface` → `workspace.saveFile`) is canonical. The dead
  `useEditorSurface.saveContent` TODO is removed (zero callers; persistence
  already flows through the workspace store).
- **Q3 sidebar:** keep global `FilepickerSidebar`; `WorkspaceTree` mounting
  stays with `15754`.
- **Q4 pills:** wire the built `FrontmatterPills` into the header (S3).
- **Q5 BrowserUI:** deferred to `1c160` (additive "open in editor" action).
- **Q6 archive:** implement as a workspace move to an `/Archive` folder
  (creating it if absent), falling back to the existing toast when there is
  no workspace file to move.
- **Q7 synthesis destination:** the selected file's folder, from both entry
  points (S4).
- **Q8 raw HTML:** convert-and-discard in the document body — no
  `_html_source` in frontmatter (multiline breaks the subset YAML parser).
  The scrape endpoint keeps its local-first arbitrary-URL behaviour; SSRF
  hardening stays deferred. Summarize's sentence-extraction fallback is
  acceptable when no AI provider responds (already surfaced via `fallback`).

## Per-phase disposition

| Phase | Exists | Wired into live UI? | Gap closed this round / remaining |
|---|---|---|---|
| P1 Workspace Tree (`15754`) | `WorkspaceTree.vue`, `WorkspaceTreeNode.vue`, `stores/workspace.ts`, backend `editor_api.py` + `workspace_files`, routes registered, `backend/tests/test_workspace_files.py` | Now mounted in the workflow editor tab; live global sidebar stays `FilepickerSidebar.vue` in `AppShell.vue` | **Closed** (see "Phase 1 gap closure" below): tree mounted beside `EditorPanel`, double-click/keyboard-menu/mobile drawer added, USX tokens, component + performance tests |
| P2 Frontmatter pills (`6d418`) | `utils/frontmatterParser.ts`, `FrontmatterEditor.vue`, `FrontmatterPills.vue` | Editor modal yes; `FrontmatterPills.vue` orphaned (header showed read-only spans) | **S3**: editable pills wired into `EditorPanel` header |
| P3 Toolbar (`3bb0c`) | `EnhancedBangleToolbar.vue` + `ToolbarButton/Section`, used by `MarkdownEditor.vue` (Bangle prose, CodeMirror fallback) | Mostly; `copy-binder` and `archive` fell through to a generic toast | **S1**: `copy-binder` posts to `/api/editor/save-to-binder`; `archive` moves file to `/Archive`. "Outline" toggles ResearchPanel (kept; recorded). **Closed now** (see "Phase 3 gap closure" below): the Outline button that was missing is added, plus Settings opening the frontmatter editor; Revert to Last stays deferred |
| P4 BrowserUI (`1c160`) | `WebScraperModal.vue`, `utils/webScraper.ts:buildResearchDocument`, `BrowserUISurface.vue` (2,084 lines, own side editor) | No — orphaned | **Closed** (see "Phase 4 gap closure" below): additive "Open in Bangle" actions wired; large surface touched minimally |
| P5 Web import (`9a806`) | `utils/htmlToMarkdown.ts` (DOMParser; tables/images/links; strips nav/ads) | No — zero callers; backend `_extract_article` stripped tags to plain text, HTML truncated at 4,000 chars | **S2**: backend returns bounded full HTML (200,000 chars); insert/create paths convert via `htmlToMarkdown` with plain-text fallback |
| P6 Research tools (`b4a80`) | `ResearchPanel.vue`, `SummarizeModal` → `POST /api/editor/summarize`, `CombineResearchModal` + `researchSynthesis.ts`, `CitationModal` + `citationGenerator.ts`, variants via `documentVariant.ts` | Yes, with rough edges | **S4**: recursive `researchFiles` flatten; single synthesis destination (selected-file folder) from both entry points. No new store |

Stale artefacts dispositioned in S5: `docs/BANGLE_EDITOR_USER_GUIDE.md`
overclaims corrected; `frontend-vue/src/tasks/bangle-upgrade.tasks.ts`
marked superseded historical reference (header only, no deletion).

## Subtasks and checkpoints

- S0 disposition record (this document + delivery-order amendment) — C1
- S1 toolbar dead buttons + Q2 `saveContent` removal — C2
- S3 frontmatter pills — C2
- S4 P6 consistency fixes — C2
- S2 formatted web import — C3
- S5 docs reconciliation — C4
- S6 verification + this handover completed — C4

Out of scope for this round (deferred to phase cards, per plan): BrowserUI
"Open in Bangle" action; mounting `WorkspaceTree` in `EditorPanel`;
selection-based summarize; citation-at-cursor; pill drag-reorder;
`_html_source` storage; `useResearchStore`; new backend endpoints; SSRF
hardening of `handle_scrape_web`; virtualized tree rendering. No edit to
`UCodeSurface.vue`.

## Verification (S6, run in this session)

- `cd frontend-vue && npm run type-check` — `vue-tsc --noEmit` exits 0.
- `cd frontend-vue && npm run test` — 96 files / 375 tests passed (includes the
  new `editorActions`, `FrontmatterPills`, `EditorPanel`, `ResearchPanel`,
  `htmlToMarkdown`, `webScraper` suites). Targeted editor suites also green.
- `cd frontend-vue && npm run audit:actions` — 1,237 controls, `missing: 0`,
  `unresolvedHandlers: []` (inventory regenerated and committed with C4).
- Backend: `pytest backend/tests/test_editor_api.py
  backend/tests/test_workspace_files.py backend/tests/test_health.py` —
  18 passed (`test_health` asserts `/api/editor/workspace` + `/files` routes;
  `test_editor_api` covers `_extract_article` and the HTML bound).
- Manual hand-check (scripted equivalents via component tests; no live
  browser session in this round): pill edit → `update:content` serialization;
  toolbar Copy-to-Binder posts the serialized document; Archive moves the
  selected file to `/Archive`; scrape fixtures (news/docs with table, images,
  code) convert with formatting intact and fall back to link+description;
  Combine creates in the selected folder from both entry points. Live
  visual checks (scrape a real news article in `/workflow`) remain for
  `a10c2`/operator hand-check.

Checkpoints: C1 `2352552` (disposition) · C2 `f772615` (pills + toolbar +
research consistency) · C3 `47ec7c3` (formatted web import) · C4 this commit
(docs reconciliation + verification record).

## Phase 5 gap closure (card `9a806`, resumed round)

Resumed from pinned `c659cafa` in the primary checkout, no branch. The
disposition above already recorded most of P5 as present; the gaps named in
the resume brief were canonical/favicon metadata, the HTML/markdown preview
toggle, richer fixtures, and doc reconciliation. `_html_source` stayed
deferred (Q8 above): multiline values break the subset YAML frontmatter
parser, so raw HTML remains convert-and-discard; a sidecar `.source.html`
file remains the recorded alternative if the operator reverses Q8. SSRF
hardening of `handle_scrape_web` also stays deferred (local-first arbitrary
URL behaviour unchanged), and `turndown` was deliberately not added — the
in-repo DOMParser converter stays, keeping "no external dependencies"
absolute. `FormattedHtmlPreview` landed as a `.vue` component (the plan
recommendation) since it renders markup, and no edit touched
`UCodeSurface.vue`.

- **Phase 5 subtask 1 (C1 `da7a64dc`):** backend `scrape-web` now returns
  `canonical`, `favicon` and `site` (absent canonical → `null`; favicon
  falls back to `/favicon.ico`; relative hrefs resolved against the page
  URL; `www.` stripped from the site label). Covered by
  `backend/tests/test_editor_api.py` metadata tests.
- **Phase 5 subtasks 2–3 (C2 `791437c0`):** `ScrapedContent` gained
  `canonical`/`favicon`/`site`; `buildResearchDocument` writes `canonical`
  (falling back to the source URL) and `favicon` (omitted when absent) into
  frontmatter, verified to round-trip through `parseDocument`. The scrape
  modal gained a Rendered / Markdown / HTML preview toggle backed by the
  new `FormattedHtmlPreview.vue` (shared DOMPurify sanitiser, USX tokens
  only) plus favicon/canonical display; component tests cover the toggle
  and sanitising.
- **Phase 5 subtasks 4–5 (C3, this commit):** blog/docs/loose-body fixtures
  added to `htmlToMarkdown.test.ts` (nested lists, tables, code blocks,
  images, blockquotes, inline code); the sprint doc Phase 5 section and
  this disposition updated to match reality.

Verification for the gap closure (run in the resumed session):
`npm run type-check` clean; targeted vitest suites (`htmlToMarkdown`,
`webScraper`, `FormattedHtmlPreview`, `ToolbarScrapeModal`) green; full
`npm run test` and `npm run audit:actions` plus
`pytest backend/tests/test_editor_api.py backend/tests/test_workspace_files.py`
green in the final-check run recorded with the closeout. The live-site
hand-check (scrape a real page in `/workflow`) remains operator-owned.

## Phase 5 resumed round (pinned `e5e609eb`, commits C1 `71127a3d` + C2 `8f10d7d4`)

Already on `main` from the passes above (verified, not rebuilt): the
"Capture research" toolbar button (`travel_explore`) opening
`ToolbarScrapeModal`, URL input with Rendered/Markdown/HTML preview tabs,
`FormattedHtmlPreview` (DOMPurify-sanitised), title/description/body
extraction via `POST /api/editor/scrape-web`, canonical/favicon/site in
research frontmatter, plain-text fallback, and no new frontend dependency
(`turndown` deliberately absent).

Two real gaps remained and are closed by this round:

- **Relative URLs broke in the editor.** Scraped HTML links/images were
  emitted verbatim, so `/docs/x` and `../guide` produced dead links once
  inserted. `htmlToMarkdown(html, baseUrl)` now resolves them (page
  `<base href>` wins; `webScraper.scrapedMarkdown` passes canonical →
  requested URL), plus lazy `data-src`/`srcset` images and
  `figure`/`figcaption` handling.
- **Ad/nav chrome inside the article leaked.** Tag-level stripping only
  covered `nav/header/footer/aside`. Conversion now also strips
  `div`/`section` subtrees whose class/id tokens mark ads, sidebars,
  cookie consent, share widgets, etc., and falls back to the longest
  text-bearing `div` when a page has no `article`/`main`.

`_html_source` is implemented (superseding the Q8 deferral recorded
above): the raw HTML is stored as one physical frontmatter line,
JSON-string-encoded and bounded at 100,000 chars
(`webScraper.encodeHtmlSource`/`decodeHtmlSource`). The subset YAML
parser now unescapes double-quoted scalars and re-escapes multiline
values on serialize, so the value round-trips through `parseDocument`
and `EditorPanel`'s `serializeDocument` untouched; an initial test
failure proved the old parser kept `\"`/`\n` literal, which is why the
parser fix ships in the same checkpoint. `ToolbarScrapeModal` verifies
retention (decode == scraped HTML) before creating the document and
surfaces a modal error instead of silently dropping the source.
Caveat, recorded honestly: the value is one very long line, so it
renders as a truncated pill in `FrontmatterPills` and is editable/
removable there; a multi-line block-scalar form would be kinder UI but
would need parser + editor-modal work beyond this round.

Verification (this round, primary checkout, no branch, `UCodeSurface.vue`
untouched): `npm run type-check` exit 0; targeted suites
(`htmlToMarkdown` 12, `webScraper` 8, `frontmatterParser` 10,
`FormattedHtmlPreview`, `ToolbarScrapeModal`, `EnhancedBangleToolbar`,
`researchToBangle`) green; full `npx vitest run` — 113 files / 541 tests
passed; `pytest backend/tests/test_editor_api.py
backend/tests/test_workspace_files.py` — 19 passed; `npm run
audit:actions` — 1,339 controls, `missing: 0` (its regenerated inventory
drift predates this round — assistant-ui/Interests panels from the pinned
revision — and was restored uncommitted rather than absorbed);
`check_home_path_policy.py` OK. The live-site hand-check remains
operator-owned.

## Phase 4 gap closure (card `1c160`, resumed round)

Resumed from pinned `cc335acb` in the primary checkout, no branch. BrowserUI
cards now offer an additive **"Open in Bangle"** action (Q5 above) on the
card and in the side-editor header; the default card click and the side
editor are unchanged, and no new backend endpoint was created.

- **Subtask 1 (helper, C1 `3a9cccfe`):** new `utils/researchToBangle.ts` —
  scrapes via `fetchScrape`, builds via `buildResearchDocument`, creates the
  file under `/research` through the workspace store (`/api/editor/files`)
  with a unique filename (tree-aware suffix walk plus a bounded retry on
  the backend's "already exists" error), saves, selects in the workflow
  store and routes to `/workflow?tab=editor&file=…` (the `ConnectionsPanel`
  pattern). A failed scrape saves the plain-link fallback document and is
  reported via `scrapeFailed`. Unit tests cover success, scrape-failure
  fallback, tree collision, backend collision retry, and non-collision
  create errors.
- **Subtask 2 (modal, C1 `3a9cccfe`):** `WebScraperModal.vue` now asks
  "Open in Bangle?", delegates creation to the helper instead of its own
  inline flow, shows a fallback notice when the scrape failed and an
  error alert when creation fails, and keeps the original-URL link
  ("Open original: …"). Component tests cover confirm, fallback, and
  create-error paths; `ToolbarScrapeModal` is untouched.
- **Subtask 3 (surface, C2 `e30020a1`):** "Open in Bangle" buttons added to
  `.browserui-card__actions` (disabled without a URL) and to the
  side-editor header area; `WebScraperModal` is mounted by
  `BrowserUISurface` and closes on cancel/opened (opened also sets the
  research notice). `git status`/`git log -3` on the surface were checked
  before editing; no other session's change was in flight and
  `UCodeSurface.vue` was not touched. New `BrowserUISurface.test.ts`
  cases cover open/cancel/opened; existing cases stay green.
- **Subtask 4 (chat context link): deferred.** Neither `ChatBubblePanel`
  nor any `DevChatPanel` exposes a context-attachment API — the only
  context surface is the read-only `contextLabel` prop — so there is
  nothing existing to wire into. Revisit if a context store lands; the
  helper's result (`{ node, filename, content, scrapeFailed }`) is the
  natural payload for such an attachment.
- **Subtask 5 (docs, C3 this commit):** the P4 row above and the Phase 4
  checklist in `frontend-vue/src/BANGLE_UPGRADE_SPRINT.md` updated to
  match reality (additive action, no `create-research-doc`, chat link
  deferred).

`/research` remains the target folder (shared with `ToolbarScrapeModal`
and the synthesis fallback in `editorActions.ts`); research documents
therefore appear in `ResearchPanel` via their `type: research`
frontmatter. Deferred per plan: the `create-research-doc` endpoint,
replacing the default card click or removing the side editor, SSRF
hardening of `handle_scrape_web`, `_html_source` storage, and
`useResearchStore`. Verification for the closure is recorded with the
final-check run in this round (`type-check`, targeted vitest suites,
full `npm run test`, `npm run audit:actions`).

## Phase 2 gap closure (card `6d418`, resumed round)

Resumed from pinned `1bc8b38a` in the primary checkout, no branch. Most of
Phase 2 already existed from the disposition above (S3): `parseDocument` /
`serializeDocument` subset YAML parser with `validateYaml`,
`FrontmatterEditor.vue` (visual + YAML tabs, Note/Research/Post templates),
and editable `FrontmatterPills.vue` wired into the `EditorPanel` header.
The gaps named in the resume brief were parser edge cases, pill
drag-reorder (deferred to this card), `EditorPanel` sync coverage, and doc
reconciliation. No separate `FrontmatterExtractor.ts` was created —
`parseDocument` is the extractor — and no `useEditorSurface` frontmatter
state was added; the `EditorPanel` props path (`update:content` →
`workspace.saveFile`) remains the single save path per Q2 above. No edit
touched `UCodeSurface.vue`.

- **Subtasks 2–3 (C1 `6d713182`):** parser tests added for CRLF, BOM,
  missing, empty and unterminated frontmatter, `#`-prefixed tags (with
  `#`-comment lines skipped), and repeated round-trip stability; the BOM
  case exposed a real gap — the regex now accepts a leading BOM. Pill
  drag-reorder added to `FrontmatterPills.vue`: native HTML5 drag (cell
  becomes `draggable`, source/dimmed and drop-target styling) plus
  move-up/down buttons (`expand_less`/`expand_more` via `UIcon`, disabled
  at the edges, hidden when read-only), no new dependency. Tests prove the
  emitted key order changes, values are preserved, and the order survives
  `serializeDocument` → `parseDocument`.
- **Subtask 4 (C2 `f3b2524c`):** `EditorPanel` sync tests — a pill reorder
  emits `update:content` with the body unchanged, and external `content`
  changes re-render the pills. The external-change test exposed a real bug:
  `hasKnowledgeMetadata` ignored non-knowledge frontmatter (e.g.
  `title`/`author` only), so such documents showed no pills; the header now
  renders the pills whenever any frontmatter is present.
- **Subtask 6 (C2 `f3b2524c` + this commit, C3):** the pill grid stacks to
  one column below 40rem; the Phase 2 checklist in
  `frontend-vue/src/BANGLE_UPGRADE_SPRINT.md` is ticked with evidence and
  the deferred items recorded.

Deferred per plan: a separate `FrontmatterExtractor.ts`, richer templates,
multiline YAML and `_html_source`, tag autocomplete, the live browser
hand-check (operator-owned), and `useEditorSurface` frontmatter state
(Q2 path kept). Verification for the closure is recorded with the
final-check run in this round (`type-check`, targeted vitest suites,
full `npm run test`, `npm run audit:actions`).

## Phase 1 gap closure (card `15754`, resumed round)

Resumed from pinned `f02ff9f9` in the primary checkout, no branch. The
disposition above already recorded P1 as built but orphaned (Q3 deferred
mounting to this card). This pass mounted the tree and closed the remaining
gaps without rebuilding: no `FileOperations.ts` (the workspace store already
owns file operations), no `useEditorSurface` workspace state (Q2 keeps the
store canonical), no new backend endpoints, and no edit to `UCodeSurface.vue`.
The global `FilepickerSidebar` is unchanged — the tree mounts only in the
workflow editor tab. Delete already asked for confirmation in
`WorkspaceTreeNode` (kept, per operator decision 2's recommendation).

- **Subtask 1 (C1 `6311df40`):** `WorkspaceTree` mounted in
  `WorkflowSurface`'s editor tab as `[Tree] | [EditorPanel] | [research/task
  panels]`; a file selected in the tree loads through the existing
  `workspace.selectFile` → `editorSurface.openFile` path, and the save path
  (`workspace.saveFile`) is unchanged. Tests: tree mounts beside the editor;
  a tree selection updates the `EditorPanel` title/content.
- **Subtasks 2–3 (C2 `63321e37`):** double-click opens a file
  (`WorkspaceTreeNode` `@dblclick` → `@open` → `WorkspaceTree.openFile`);
  the existing touch long-press and right-click context menu gained a
  keyboard path (ContextMenu key / Shift+F10); below 48rem the tree becomes
  a modal drawer toggled from the editor tab ("Browse files") with a scrim
  and close button, closing when a file is selected. Component tests cover
  double-click, long-press, the keyboard menu key, delete confirmation, and
  the drawer toggle/close.
- **Subtasks 4–5 (C3 `b067c9c3`):** raw px values in both tree components
  replaced with USX tokens from `@udos/usx-tokens` (`--usx-spacing-1`,
  `--usx-icon-size`, `--usx-border-width`, `--usx-z-index-notification`,
  `--usx-shadow-md`; the inline depth indent stays a computed px value, as
  it is structural). New `WorkspaceTree.test.ts` covers filter, persisted
  expansion (localStorage), breadcrumb, and drop-to-root, plus a ~1,000-node
  render test asserting under 100ms — collapsed folders mount no children,
  so virtualized rendering stays deferred per plan.
- **Docs (C4, this commit):** Phase 1 ticked in
  `frontend-vue/src/BANGLE_UPGRADE_SPRINT.md` and this handover updated.

Deferred per plan: `FileOperations.ts`; `useEditorSurface` workspace state;
replacing the global `FilepickerSidebar`; virtualized rendering; new backend
endpoints; multi-select. Expansion state remains localStorage-only (operator
decision 4 unanswered). Verification for the closure is recorded with the
final-check run in this round (`type-check`, targeted vitest suites, full
`npm run test`, `npm run audit:actions`, backend workspace/health tests).


## Phase 3 gap closure (card `3bb0c`, resumed round)

Resumed from pinned `3515e378` in the primary checkout, no branch. The three
named components already existed, are wired into the live editor
(`MarkdownEditor.vue` renders `EnhancedBangleToolbar` and routes `@command`;
consumed by `EditorPanel.vue` and `EmbeddedDocEditor.vue`), and most of the
card was already shipped — this pass closed the remaining gaps without
rebuilding. Operator decisions Q1–Q5 from the plan round were not answered
in this session; each adopted below is the plan's recommendation, recorded
so dissent is easy. No edit touched `UCodeSurface.vue`.

- **Subtasks S1+S2 (C1 `d188d620`):** added an **Outline** (`toc`) button to
  the Structure section of `EnhancedBangleToolbar.vue`, emitting the
  already-plumbed `"outline"` command (the `EditorCommand` union,
  `MarkdownEditor`'s `toolbarAction` type and the `EditorPanel` handler all
  pre-existed — nothing emitted it). Q2(a) adopted: the button keeps the
  recorded ResearchPanel-toggle behaviour; a real click-to-scroll heading
  TOC (Q2b) would be a larger panel and stays deferred. Also added a
  **Settings** (`settings`) button to the Document section (Q4 adopted),
  wired through the `EditorCommand` union and `MarkdownEditor`'s
  `toolbarAction` union/cast into `EditorPanel`, where it opens the existing
  `FrontmatterEditor` (the same editor as the header `tune` button —
  duplicated entry point accepted per Q4). Tests: toolbar emits
  `outline`/`settings`; `EditorPanel` opens the frontmatter editor for
  `settings` and toggles `ResearchPanel` for `outline`.
- **Subtask S4 (C1 `d188d620`, merged per plan checkpoint C2):** shortcut +
  mobile test hardening — code-mode ⌘I (italic), ⌘U (underline), ⌘K (opens
  the insertion modal) and ⌘⇧M (mode toggle) cases in `MarkdownEditor.test.ts`
  (all green; no production bug found), and a `matchMedia`-stubbed mobile test
  in `EnhancedBangleToolbar.test.ts` asserting the Primary formatting /
  More formatting sections render. Prose-mode shortcuts are not
  jsdom-testable (existing suites use `editMode: 'code'`) — operator
  hand-check instead.
- **Subtask S3 (tooltip disposition, no code):** Q1 adopted — native `title`
  tooltips accepted and the "300ms hover" criterion amended in the sprint
  doc; a custom tooltip would first have to solve overflow clipping in
  `.enhanced-toolbar`. Existing title/aria-label assertions stay green.
- **Subtask S5 (icon-flash evidence, no code):** the installed
  `material-symbols` package ships `@font-face { font-display: block; }` in
  every style entry (`outlined.css` line 5), so glyphs stay invisible until
  the self-hosted woff2 loads rather than flashing ligature text. No
  `UIcon.vue` change. The live initial-render check in `/workflow` remains
  operator-owned.
- **Subtask S6 (docs, this commit):** Phase 3 checklist ticked with deviations noted (heading-as-select,
  table/image grouping under Structure, icon substitutions per Q5, native
  tooltip per Q1, outline semantics per Q2a, Revert deferred per Q3,
  settings per Q4), the 300ms criterion amended, the P3 row above updated,
  and the action inventory regenerated via `npm run audit:actions`.

Deferred per plan: Revert to Last (no restore source — no version mechanism
in the workspace store; define one before building the button, Q3); a true
heading TOC (Q2b); active/pressed button states (needs Bangle selection
tracking in `MarkdownEditor`); platform-aware legends; cosmetic icon-name
alignment to the card (Q5 — shipped icons accepted, including citation
reusing blockquote glyph); hiding research/document buttons in
`EmbeddedDocEditor` (pre-existing no-op behaviour there); the three
overlapping style blocks in `EnhancedBangleToolbar.vue` (cleanup only if
touched for other reasons); renaming the host to the card's `BangleEditor.vue`.
Verification for the closure is recorded with the final-check run in this
round (`type-check`, targeted vitest suites, full `npm run test`,
`npm run audit:actions`).
