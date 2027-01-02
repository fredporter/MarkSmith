---
title: USX reader modes — Document and Slides
tags: [usx, reader, slides, toolbar, sidebar, spacing]
personal: false
status: canonical
date: 2026-12-27
---

# USX reader modes

Fred, 2026-12-27. One reader pattern across Knowledge, uCode and
Documentation. Related: [USX layout](USX-LAYOUT.md),
[USX prose surface](USX-PROSE-SURFACE.md).

## Layout choice

Catalogue first, reader second:

- **Index = full-width cards** in the main pane (Knowledge topics,
  uCode chapters). Cards use `--usx-catalogue-gap` and
  `--usx-catalogue-card-padding`.
- **Reading = left sidebar index + reader pane.** Opening a card or
  chapter swaps the catalogue for a sidebar index (topics, chapters,
  or the documentation tree) beside a prose pane measured at
  `--usx-prose-width`. A fixed right-hand drawer over the catalogue
  is not a reader layout; the drawer component renders inline as
  the reader pane (`inline` prop).
- The rejected alternative — card index with a half-page right
  reader panel — squeezes prose, overlays the index it came from,
  and gave every tab a different sidebar width and inset.

## Two modes, one toolbar

Every reader toolbar carries the same `ReaderToolbar` control,
aligned the same way, with exactly two modes:

| Mode | Body | Sidebar | Toolbar pagination |
|---|---|---|---|
| Document | Whole article, scrolling prose | Collection index (topics / chapters / tree + outline) | Chapter/article prev-next where a sequence exists |
| Slides | One slide at a time | **Slide index only** | Prev/next + `Slide X of Y` |

Rules:

- Slide pagination and the page count live in the toolbar and
  nowhere else. No slide bar inside the prose, no second counter.
- In Slides mode the sidebar is the index only: numbered slide
  titles, current slide marked. Filter, tree, outline, table of
  contents and properties controls are removed, not duplicated
  beside it. Chapter/article prev-next is likewise replaced by
  slide prev-next — one prev/next pair at a time.
- Document mode keeps its index controls; the prose column never
  repeats a Contents block the sidebar already owns.

## Slides pagination

`splitReaderSlides` (`frontend-vue/src/utils/readerSlides.ts`) is
the one paginator: content before the first `##` is slide 1, each
`##` section is one slide, fenced code never splits, and a document
with no `##` is exactly one slide. The count is therefore always
accounted — `Slide X of Y` with `Y >= 1` for any loaded document —
and the sidebar index length always equals `Y`. Switching to
Slides resets to slide 1; the index is clamped into range.

Frontmatter Presentation View / Story Form documents keep their
authored panels; Slides mode is the reader-side pagination of an
ordinary document and does not rewrite it.

## Spacing scale

Shell, main, sidebar, reader and catalogue share one responsive
scale (`tokens-layout.css`): minimal but never zero on small
viewports, growing with the screen, capped at the desktop inset.

| Token | 360px | 768px | 1280px |
|---|---:|---:|---:|
| `--usx-shell-padding-inline` | 9px | 19px | 24px |
| `--usx-sidebar-padding-inline` | 8px | 12px | 16px |
| `--usx-reader-padding-inline` | 16px | 23px | 32px |
| `--usx-catalogue-gap` | 8px | 15px | 16px |

Ownership, so padding never doubles: the shell frame owns the
outer inset (`--usx-main-padding-*`), the sidebar owns
`--usx-sidebar-padding` with `--usx-sidebar-item-padding` /
`--usx-sidebar-item-min-height` rows at
`--usx-reader-sidebar-width`, the reader pane owns
`--usx-reader-padding-*`, and prose owns none — it carries only
its measure. A surface that adds its own clamp on top of a pane
that already insets is the defect this scale removes.
