# Bangle Editor Upgrade Sprint — Complete Implementation Plan

> **Status update, 2026-12-11 (card `67f9a`):** this sprint was dispositioned
> as verification/gap-closure over code already on `main` — most files named
> below as "NEW" already existed and were wired. Bounded pass shipped:
> editable frontmatter pills wired, toolbar Copy-to-Binder + Archive wired,
> formatted web import via `htmlToMarkdown`, recursive research flatten +
> single synthesis destination, dead `saveContent` removed. Remaining gaps
> stay with phase cards `15754` (WorkspaceTree mounting) and `1c160`
> (BrowserUI open-in-Bangle). Evidence:
> `docs/handovers/BANGLE_DISPOSITION_2026-12-11.md`. The checkboxes below are
> the original plan and are not retro-ticked.

## Overview

Comprehensive upgrade to Bangle markdown editor with web research integration, workspace management, and enhanced tooling.

**Timeline:** 11-17 hours of development
**Priority:** High (foundational for research workflow)
**Status:** Scheduled for Sprint 02

---

## Phase 1: Workspace Tree Sidebar (2-3 hours)

Status (card `15754`, commits C1 `6311df40` + C2 `63321e37` + C3 `b067c9c3`):
`WorkspaceTree.vue`, `WorkspaceTreeNode.vue` and `stores/workspace.ts` already
existed; this pass mounted the tree in the workflow editor tab (disposition Q3)
and closed the remaining gaps — double-click to open, keyboard context-menu
key alongside the existing touch long-press and right-click, the mobile drawer
below 48rem (toggled from the editor tab, closes on file selection), USX token
cleanup, and component tests. Deferred per plan: `FileOperations.ts` (the
workspace store owns file operations), `useEditorSurface` workspace state (Q2),
replacing the global `FilepickerSidebar`, virtualized rendering (the ~1,000-node
performance test passes without it), new backend endpoints, and multi-select.
Expansion state stays in localStorage only (operator decision 4 unanswered).
Evidence updates live in `docs/handovers/BANGLE_DISPOSITION_2026-12-11.md`
("Phase 1 gap closure").

**Goal:** Enable users to organize and navigate multiple documents in a structured file tree

### Components to Create

- `WorkspaceTree.vue` — Sidebar component (collapsible folders, file browser)
- `WorkspaceTreeNode.vue` — Individual file/folder item with context menu
- `FileOperations.ts` — Utilities for create, rename, delete, open operations
  (**deferred** — the workspace store already owns these operations)

### Store Updates

- `useEditorSurface` — Add workspace files state (**deferred** — store is
  canonical per disposition Q2; no workspace state added here)
- `useWorkspaceStore` (new) — File tree management, breadcrumb navigation
  (exists as `stores/workspace.ts`)

### Features

- [x] Display nested file/folder structure
- [x] Double-click to open file in Bangle
- [x] Right-click context menu (new, rename, delete, move)
- [x] Breadcrumb navigation at sidebar top
- [x] Drag-and-drop file organization
- [x] Search/filter files
- [x] Persist folder expansion state

### API Integration

- `GET /api/editor/workspace` — Fetch file tree
- `POST /api/editor/files` — Create file
- `PUT /api/editor/files/:id` — Rename/move file
- `DELETE /api/editor/files/:id` — Delete file

### Layout Changes

```
Before: [Full-width Editor]
After:  [Sidebar] | [Editor] | [Research Panel (optional)]
```

### Success Criteria

- [x] Sidebar renders file tree without lag (< 100ms)
  (1,010-node fixture test in `WorkspaceTree.test.ts`)
- [x] Context menu works on touch and mouse
- [x] Files open directly in editor
- [x] Mobile: Sidebar converts to modal drawer
- [x] Folder state persists across sessions

---

## Phase 2: Frontmatter & Metadata Pills (2-3 hours)

**Goal:** Display and edit document metadata visually using frontmatter tags/pills

Status (card `6d418`, commits C1 `6d713182` + C2 `f3b2524c`): most of Phase 2
already existed on `main` from the 2026-12-11 disposition (editable pills
wired into the `EditorPanel` header, subset YAML parser with validation,
editor modal with Note/Research/Post templates). This pass closed the
remaining gaps without rebuilding: parser edge cases (CRLF, BOM, missing,
empty, unterminated, `#`-prefixed tags, round-trip stability), pill
drag-and-drop reorder plus move-up/down buttons (key order persists as the
serialized order), `EditorPanel` sync tests (reorder emits
`update:content` with the body unchanged; external content re-renders the
pills), and a header fix so any frontmatter displays the pills. No separate
`FrontmatterExtractor.ts` — `parseDocument` in `frontmatterParser.ts` is the
extractor; no `useEditorSurface` frontmatter state — the `EditorPanel`
props path (`update:content` → `workspace.saveFile`) stays the single save
path per disposition Q2. Evidence updates live in
`docs/handovers/BANGLE_DISPOSITION_2026-12-11.md` ("Phase 2 gap closure").

### Components to Create

- `FrontmatterParser.ts` — YAML parsing utility (exists as
  `utils/frontmatterParser.ts`)
- `FrontmatterPills.vue` — Display metadata as editable pills
- `FrontmatterEditor.vue` — Modal for YAML editing
- `FrontmatterExtractor.ts` — Extract from document head (realised by
  `parseDocument`; not created as a separate file)

### Store Updates

- `useEditorSurface` — Add frontmatter state (**deferred** — kept the
  `EditorPanel` props path as the single save path per disposition Q2)
- Reactive frontmatter updates (via `EditorPanel` props/`update:content`)

### Features

- [x] Parse YAML frontmatter from document
- [x] Display as pills: `#tag`, `author:name`, `status:draft`, `date:2026-08-08`
- [x] Click pill to edit metadata
- [x] Drag-and-drop to reorder pills (native drag + move-up/down buttons)
- [x] Auto-save changes to document frontmatter (via `update:content`)
- [x] Frontmatter editor modal (YAML form or text)
- [x] Frontmatter templates (blog post, research, etc. — Note/Research/Post presets)

### Example Frontmatter

```yaml
---
title: "Document Title"
tags: ["#research", "#vue", "#web-scraping"]
author: "User Name"
date: "2026-08-08"
source: "https://example.com"
status: "draft"
---
```

### UI Rendering

```
Pills: [ #research ] [ author:User ] [ status:draft ] [ date:2026-08-08 ] [+]
Editors: Click pill → inline edit or modal
```

### Success Criteria

- [x] Frontmatter parses correctly from all markdown formats
  (CRLF/BOM/missing/empty/unterminated/`#`-tag fixtures in
  `frontmatterParser.test.ts`)
- [x] Pills render without visual lag (computed rows; no async work)
- [x] Click-to-edit flow is smooth (inline edit in `FrontmatterPills`)
- [x] Auto-save doesn't cause flickering (single `update:content` emit per
  edit/reorder; body bytes unchanged)
- [x] Mobile: Pills wrap gracefully (grid stacks to one column below 40rem)
- [x] Frontmatter stays synchronized with document (`EditorPanel` tests;
  header shows pills for any frontmatter)

---

## Phase 3: Enhanced Markdown Toolbar (2-3 hours)

Status (card `3bb0c`, commit C1 `d188d620`): the three named components
already existed and were wired into the live editor
(`EnhancedBangleToolbar.vue` rendered by `MarkdownEditor.vue`, consumed by
`EditorPanel.vue` and `EmbeddedDocEditor.vue`); this pass was a
verification/gap-closure pass like Phases 1/2/4/5, not a rebuild. The two
gaps closed here: an **Outline** (`toc`) button emitting the already-plumbed
`"outline"` command (toggling the ResearchPanel, Q2a — a heading TOC would be
a larger real-TOC panel, deferred), and a **Settings** (`settings`) button
opening the existing `FrontmatterEditor` (Q4). **Revert to Last stays
deferred** — no restore source exists (no version mechanism in the workspace
store to revert *to*; Q3 unanswered). Tooltip criterion amended (Q1): native
`title` tooltips accepted instead of a custom 300ms tooltip (a custom one
would first have to solve overflow clipping in `.enhanced-toolbar`).
Icon-flash evidence (S5): `material-symbols` ships `font-display: block`, so
glyphs stay invisible until the self-hosted woff2 loads rather than flashing
ligature text; fixed 32px button boxes bound any shift. Live hover/narrow-
viewport/font-load checks remain operator-owned. Evidence updates live in
`docs/handovers/BANGLE_DISPOSITION_2026-12-11.md` ("Phase 3 gap closure").

**Goal:** Provide comprehensive formatting toolbar with Material Symbols icons and organized sections

### Components to Create

- `EnhancedBangleToolbar.vue` — Full-featured toolbar (exists; host is
  `MarkdownEditor.vue`, not a `BangleEditor.vue`)
- `ToolbarSection.vue` — Toolbar grouping component (exists)
- `ToolbarButton.vue` — Icon button with tooltip (exists; native `title`
  tooltip per Q1 amendment)

### Toolbar Sections

1. **Text Formatting** (6 buttons)
   - [x] Bold (B)
   - [x] Italic (I)
   - [x] Underline (U)
   - [x] Strikethrough (S)
   - [x] Inline Code (code)
   - [x] Link (link)

2. **Block Elements** (8 buttons)
   - [x] Heading (title — dropdown H1-H6)
     (deviation: a `<select>` H1–H6+Text, not a `title`-icon dropdown)
   - [x] Block Quote (format_quote)
   - [x] Bullet List (list)
     (deviation: `format_list_bulleted` icon, recognisable as shipped — Q5)
   - [x] Ordered List (format_list_numbered)
   - [x] Code Block (code_blocks)
     (deviation: `data_object` icon as shipped — Q5)
   - [x] Table (table_chart)
     (deviation: `table` icon, grouped under Structure as shipped — Q5)
   - [x] Horizontal Rule (remove)
     (deviation: `horizontal_rule` icon as shipped — Q5)
   - [x] Image (image)
     (deviation: grouped under Structure as shipped — Q5)

3. **Document Structure** (3 buttons)
   - [x] Outline (toc — table of contents)
     (button added by C1; toggles the ResearchPanel per Q2a — a real
     heading TOC panel is deferred, Q2b)
   - [x] Insert Callout (info)
     (deviation: `campaign` icon as shipped — Q5)
   - [x] Insert Footnote (footnote)

4. **Research Tools** (5 buttons — FUTURE)
   - [x] Web Scrape (language)
     (shipped as "Capture research" / `travel_explore`, opens the scrape modal)
   - [x] Summarize (summarize)
   - [x] Add Citation (quote)
     (deviation: reuses blockquote's `format_quote` glyph — the one real
     icon confusion, recorded; cosmetic alignment deferred per Q5)
   - [x] Combine Research (merge)
     (deviation: `join_inner` icon as shipped — Q5)
   - [x] Copy to Binder (save_alt)
     (shipped once under Document actions as `content_copy`)

5. **Document Actions** (5 buttons — FUTURE)
   - [x] Copy to Binder (folder_copy)
     (deviation: `content_copy` icon as shipped — Q5)
   - [x] Create Variant (fork_right)
   - [x] Archive Document (archive)
   - [ ] Revert to Last (restore) — **deferred** (no restore source exists;
     Q3 — see Status above)
   - [x] Settings (settings)
     (button added by C1; opens the existing `FrontmatterEditor` per Q4)

6. **Edit Controls** (3 buttons)
   - [x] Undo (undo)
   - [x] Redo (redo)
   - [x] Mode Toggle (code/notes)

Extras beyond card (as shipped, kept per Q5): `insert-quantum` (Card Break),
`insert-question` (Choice Question), `insert-prompt` (Text Prompt),
`insert-bob` (Curated BOB).

### Integration

- Replace simple text-button toolbar in BangleEditor
  (done: `MarkdownEditor.vue` renders `EnhancedBangleToolbar` when not
  read-only and routes `@command` into `handleToolbarCommand`)
- Use Material Symbols (self-hosted icon font)
- Tooltips on hover with keyboard shortcuts
  (native `title` tooltips accepted per Q1 amendment; legends show ⌘ only,
  the handler accepts Ctrl too)
- Responsive: collapse to dropdown menu on mobile
  (horizontal scroll plus a `<details>` "more" menu becoming a fixed bottom
  sheet at ≤40rem, touch-min targets, duplicated primary buttons)

### Success Criteria

- [x] 20+ formatting options available
  (29 buttons + 6 heading options; test asserts ≥25)
- [x] Icons load without flashing
  (`font-display: block` in the self-hosted font CSS; fixed 32px boxes)
- [x] Tooltips appear on 300ms hover — **amended (Q1)**: native `title`
  tooltips accepted instead of a custom 300ms tooltip
- [x] Mobile: Toolbar scrolls horizontally or converts to icon menu
- [x] Keyboard shortcuts work (Ctrl+B, Cmd+I, etc.)
  (⌘/Ctrl+B, I, U, K, ⌘⇧M, ⌘Z/⇧⌘Z in code mode; prose-mode shortcuts are
  operator hand-check — not jsdom-testable)
- [x] No toolbar layout shift when toggling options

---

## Phase 4: BrowserUI Integration (2-3 hours)

Status (card `1c160`, commits C1 `3a9cccfe` + C2 `e30020a1`): implemented as
an **additive** "Open in Bangle" action (disposition Q5) reusing the existing
scraper, modal and workspace store — no `create-research-doc` endpoint, the
card click and side editor stay. The chat context link is deferred: neither
`ChatBubblePanel` nor any `DevChatPanel` exposes a context-attachment API
today (only the read-only `contextLabel` prop), so there is nothing to wire
into without inventing a surface. Evidence updates live in
`docs/handovers/BANGLE_DISPOSITION_2026-12-11.md` ("Phase 4 gap closure").

**Goal:** Cards on BrowserUI surface open in Bangle with auto-scraped content

### Components to Create

- `WebScraperModal.vue` — URL input + preview
- `ResearchDocTemplate.ts` — Generate frontmatter + markdown
  (realised as `utils/webScraper.ts:buildResearchDocument` +
  `utils/researchToBangle.ts`, which orchestrates scrape → build → create →
  save → select → route)

### Changes to Existing Components

- BrowserUISurface.vue — Card click handler
  ("Open in Bangle" buttons on the card and in the side-editor header open
  the confirm modal; default card click unchanged)
- DevChatPanel.vue or ChatBubblePanel.vue — Add link to context
  (**deferred** — no context-attachment API exists; see status above)

### Flow

```
1. User clicks "Open in Bangle" on a BrowserUI research card
2. Modal opens: "Open in Bangle?"
3. Scraper fetches URL content
4. Create new document with:
   - Frontmatter: title, source, date, type: "research"
   - Content: cleaned markdown from URL
5. Open document in Bangle editor
6. User can annotate/edit/combine
```

### API Integration

- `POST /api/editor/scrape-web` → HTML content
- `POST /api/editor/create-research-doc` → New document ID
  (**not created** — the existing `POST /api/editor/files` via the workspace
  store covers document creation)

### Success Criteria

- [x] Cards route to Bangle instead of external links
  (additive action; card click/side editor kept per Q5)
- [x] Content scrapes without errors
- [x] Frontmatter auto-populates correctly
- [x] Document opens in editor immediately
- [x] Fallback for failed scrapes (plain link saved)
- [x] Can still open original URL if needed

---

## Phase 5: Web Content Import & Editing (2-3 hours)

**Goal:** Extract formatted content from web pages and edit in WYSIWYG

Status (card `9a806`, closed out at `c659cafa` + C1–C3 commits, plus the
resumed round at pinned `e5e609eb` — C1 `71127a3d` + C2 `8f10d7d4`): most of
Phase 5 already existed on main from the 2026-12-11 disposition
(`BANGLE_DISPOSITION_2026-12-11.md`); those passes closed the canonical/
favicon and preview-toggle gaps. The resumed round closed the two real
conversion gaps: relative links/images now resolve against the canonical
base URL, ad/sidebar chrome inside the article is stripped, and the raw
HTML is retained in frontmatter `_html_source` as a single-line
JSON-encoded value (verified to round-trip through the subset YAML parser
and `EditorPanel` re-serialization) — Q8's multiline objection no longer
applies, so the checkbox below is now ticked.

### Utilities

- `utils/htmlToMarkdown.ts` — Convert HTML → Markdown preserving formatting
  (DOMParser-based; no `turndown`, no new dependencies)
- `utils/webScraper.ts` — Extract article content from arbitrary URLs;
  writes `canonical`/`favicon`/`site` into research frontmatter
- `FormattedHtmlPreview.vue` — Sanitised HTML preview option
  (DOMPurify via `markdownRenderer.sanitize`, USX tokens only)

### Features

- [x] "Web Scrape" button in toolbar — "Capture research" action opening
  `ToolbarScrapeModal.vue` (URL input, Preview, Insert here, Create document)
- [x] URL input dialog with live preview (Rendered / Markdown / HTML tabs)
- [x] Auto-extract: title, description, article body
- [x] HTML → Markdown conversion (preserve bold, italic, lists, images)
- [x] Display formatted content in editor
- [x] Option to show HTML source or cleaned markdown (preview toggle)
- [x] Keep raw HTML in frontmatter `_html_source` for reference
  (single-line JSON-encoded value, ≤100k chars; round-trips through
  `parseDocument`/`serializeDocument`; the scrape modal verifies retention
  before creating the document)

### Implementation Details

- Convert with the in-repo DOMParser converter — no external dependency
  (`turndown` intentionally not added; "no external dependencies" is absolute)
- Handle nested elements, tables, images, links
- Clean up ads, navigation, sidebar content (article/main scoping + chrome strip)
- Extract canonical URL and favicon — backend `scrape-web` returns
  `canonical`/`favicon`/`site` alongside bounded HTML and plain-text fallback

### Success Criteria

- [x] Web scrape preserves formatting (headings, emphasis, lists, tables,
  code blocks, images, links — fixture-tested)
- [x] Works on major news sites, docs, blogs (news/docs/blog fixtures in
  `htmlToMarkdown.test.ts`; live-site hand-check deferred to operator)
- [x] Handles tables, images, code blocks
- [x] Fallback to plain text if parsing fails
- [x] Preview shows before saving (rendered / markdown / sanitised-HTML toggle)
- [x] No external dependencies needed

---

## Phase 6: Research Aggregation & Formatting Tools (3-4 hours)

**Goal:** Aggregate multiple research sources and create synthesis documents

### Components to Create

- `ResearchPanel.vue` — Sidebar showing research context
- `SummarizeModal.vue` — AI summary generation UI
- `CombineResearchModal.vue` — Multi-doc synthesis wizard

### Features

#### A. Summarize Tool

- [ ] Select text → right-click "Summarize"
- [ ] Modal shows: selected text + generated summary
- [ ] Options: insert as blockquote, create new section, create footnote
- [ ] Links back to original selection
- [ ] Requires: POST `/api/editor/summarize` backend

#### B. Combine Research

- [ ] Multi-select documents from sidebar
- [ ] Create synthesis document
- [ ] Auto-extract key points from each source
- [ ] Generate table of contents
- [ ] Create cross-references and citations
- [ ] Preserve source URLs in frontmatter

#### C. Copy to Binder

- [ ] Button: "Export to Binder"
- [ ] Choose destination (project, section, board)
- [ ] Create snapshot/archive version
- [ ] Maintain reference back to original
- [ ] Export as markdown + frontmatter

#### D. Create Variant

- [ ] Branch current document
- [ ] New ID with reference to parent
- [ ] Useful for parallel explorations
- [ ] Both versions sync metadata changes

#### E. Citations

- [ ] Auto-generate from frontmatter source URL
- [ ] Format options: APA, MLA, Chicago
- [ ] Insert as footnotes or bibliography section
- [ ] Auto-detect publication type (article, blog, doc)

### Store Updates

- `useResearchStore` (new)
  - `selectedResearchDocs: EditorFile[]`
  - `summaries: Map<string, string>`
  - `citations: CitationFormat[]`

### Success Criteria

- [ ] Summarize works with AI backend
- [ ] Combine creates coherent synthesis
- [ ] Copy to Binder exports correctly
- [ ] Citations format properly
- [ ] Variants maintain bidirectional reference
- [ ] No data loss during export

---

## Component Architecture Summary

### New Files (16 components)

```
src/skills/
├── molecules/
│   ├── editor/
│   │   ├── BangleEditor.vue (enhance)
│   │   ├── EnhancedBangleToolbar.vue (NEW — Phase 3)
│   │   ├── ToolbarSection.vue (NEW — Phase 3)
│   │   ├── ToolbarButton.vue (NEW — Phase 3)
│   │   ├── WorkspaceTree.vue (NEW — Phase 1)
│   │   ├── WorkspaceTreeNode.vue (NEW — Phase 1)
│   │   ├── FrontmatterPills.vue (NEW — Phase 2)
│   │   ├── FrontmatterEditor.vue (NEW — Phase 2)
│   │   ├── WebScraperModal.vue (NEW — Phase 4)
│   │   ├── ResearchPanel.vue (NEW — Phase 6)
│   │   └── (existing atoms: UIcon, UInput, etc.)
│   └── ...
├── organisms/
│   ├── EditorPanel.vue (refactor to 3-column)
│   ├── ChatBubblePanel.vue (already created)
│   └── ...
└── utils/
    ├── frontmatterParser.ts (NEW — Phase 2)
    ├── htmlToMarkdown.ts (NEW — Phase 5)
    ├── webScraper.ts (NEW — Phase 4)
    ├── fileOperations.ts (NEW — Phase 1)
    ├── researchTools.ts (NEW — Phase 6)
    └── citationGenerator.ts (NEW — Phase 6)
```

### Stores to Update/Create

- `useEditorSurface` — Add workspace, frontmatter, research state
- `useWorkspaceStore` (new) — File tree, breadcrumb, navigation
- `useResearchStore` (new) — Summarize, combine, citations

---

## Implementation Order (Recommended)

1. **Phase 1** ✅ Workspace Tree (foundation)
   - Enables file organization
   - Prerequisite for phases 2+

2. **Phase 2** ✅ Frontmatter Pills (metadata)
   - Complements workspace tree
   - Required for research tracking

3. **Phase 3** ✅ Enhanced Toolbar (UX improvement)
   - No dependencies on other phases
   - Can be done in parallel

4. **Phase 4** ✅ BrowserUI Integration (research workflow)
   - Depends on Phase 1 (file creation)
   - Creates research documents in workspace

5. **Phase 5** ✅ Web Content Tools (research enhancement)
   - Depends on Phase 4 (scraper infrastructure)
   - Improves Phase 4 workflows

6. **Phase 6** ✅ Research Aggregation (advanced)
   - Depends on Phases 1, 2, 4
   - Highest complexity, lowest priority

---

## Milestones & Checkpoints

### Milestone 1: File Organization (Phase 1 + 2)

- Users can organize documents in folders
- Metadata visible and editable
- **Estimated:** 2-3 hours

### Milestone 2: Enhanced Editing (Phase 3)

- Full formatting toolbar with 20+ options
- Improved UX for markdown editing
- **Estimated:** 2-3 hours

### Milestone 3: Web Research Integration (Phase 4 + 5)

- BrowserUI cards open in Bangle
- Web scraping works reliably
- **Estimated:** 2-3 hours

### Milestone 4: Research Synthesis (Phase 6)

- Summarize, combine, export workflows
- Advanced research tools
- **Estimated:** 3-4 hours

---

## Testing Checklist

- [ ] Unit tests for all utilities (Parser, Scraper, Formatter)
- [ ] Component tests for interactive elements (TreeNode, Pills, Toolbar)
- [ ] E2E test: Create → Edit → Export workflow
- [ ] E2E test: BrowserUI card → Bangle integration
- [ ] Performance test: Workspace tree with 100+ files
- [ ] Mobile responsiveness test (iOS Safari, Android Chrome)
- [ ] Keyboard accessibility test (arrow keys, Tab, shortcuts)
- [ ] Dark mode rendering (all components)

---

## API Dependencies

```typescript
// Must be implemented in backend
POST /api/editor/workspace → File tree structure
POST /api/editor/files → Create new file
PUT /api/editor/files/:id → Update/rename file
DELETE /api/editor/files/:id → Delete file
POST /api/editor/scrape-web → Fetch and parse URL
POST /api/editor/summarize → AI summary generation
POST /api/editor/save-to-binder → Export document
GET /api/editor/citations → Generate citations
```

---

## Success Metrics

- [ ] Workspace tree handles 1000+ files smoothly
- [ ] Frontmatter pill editing works within 100ms
- [ ] Toolbar renders all 25+ buttons without lag
- [ ] Web scrape completes within 3 seconds
- [ ] Summarize generates output within 5 seconds
- [ ] Research aggregation scales to 10+ source documents
- [ ] Zero layout shifts or visual glitches
- [ ] Mobile/tablet UX equivalent to desktop
- [ ] All keyboard shortcuts functional
- [ ] Dark mode fully supported

---

## Risk Mitigation

| Risk                       | Mitigation                                          |
| -------------------------- | --------------------------------------------------- |
| HTML→MD conversion lossy   | Test with major sites, keep raw HTML backup         |
| AI summarize latency       | Show spinner, cache summaries, timeout after 10s    |
| Workspace tree performance | Virtualize for 100+ files, lazy-load content        |
| Metadata conflicts         | Lock frontmatter during edit, version conflicts     |
| Mobile sidebar UX          | Convert to bottom sheet modal, full-screen on small |

---

## Notes & Assumptions

1. **State Persistence:** All workspace tree state, frontmatter, and research selections persist to localStorage or backend
2. **Backend Availability:** Phases 4-6 assume backend APIs exist; if not, mock them first
3. **AI Integration:** Summarize and citation generation require backend skill; uCore has AI router
4. **File Storage:** Assume backend handles file persistence; frontend manages workspace tree state
5. **Mobile First:** All components tested for mobile responsiveness
6. **Keyboard Access:** Full keyboard navigation and shortcuts supported (WCAG 2.1 AA)

---

## Timeline Estimate

- **Phase 1:** 2-3 hours
- **Phase 2:** 2-3 hours
- **Phase 3:** 2-3 hours
- **Phase 4:** 2-3 hours
- **Phase 5:** 2-3 hours
- **Phase 6:** 3-4 hours
- **Testing & Polish:** 2-3 hours

**Total: 15-22 hours** (includes testing, documentation, commits)

---

## Related Issues/Tasks

- [ ] Chat Bubble Phase 4 (Chat integration) — COMPLETED ✅
- [ ] Bangle Editor Upgrade (this sprint)
- [ ] Workflow surface enhancement (integrate research results)
- [ ] BrowserUI to Bangle routing

---

## Version

Document Version: 1.0
Last Updated: 2026-08-08
Status: READY FOR IMPLEMENTATION
