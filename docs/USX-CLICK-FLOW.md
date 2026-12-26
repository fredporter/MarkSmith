---
title: USX click-flow rule
tags: [usx, click-flow, readers, presentation]
personal: false
status: canonical
date: 2026-12-26
---

# USX click-flow rule

This is the shared path a new collection or reading page follows.
Skills point here. Hub Workflow, Knowledge, tutorial, Documentation,
and teletext readers follow this path for catalogue, then document,
then edit.

Related:

- [USX Recipe skill](../skills/usx-recipe/SKILL.md)
- [USX Prose Surface](USX-PROSE-SURFACE.md)
- [Presentation View and Story Form](UCORE-PROSE-PRESENTATION-STORY-FORM.md)
- [Gridcore page rule](GRIDCORE-PAGE-RULE.md)
- [Markup audit skill](../skills/ui-surface-markup-audit/SKILL.md)

## Forward path

Catalogue, then document, then edit. Collapsible panels. Motion continues
left to right.

1. **Catalogue first.** A collection opens as a list or card view.
   Workflow tasks already use `UsxTopRow`, `ListCardToggle`, and
   `SystemCatalogue`. A new collection uses that same catalogue chrome.
2. **Open the document** in the next panel to the right.
3. **Edit** in the following panel, still moving right.
4. **Collapse** rails and panels that are no longer needed. The AppShell
   Finder rail is the collapsible left panel. A surface may keep one
   collapsible rail. Two left rails stacked in front of the article is
   debt.
5. Keep moving left to right and onwards. Opening an item does not jump
   to a different tab unless the rule names that as a deliberate second
   flow.

## Two allowed hub reader shapes

These are the named examples:

1. **Side-reader.** Catalogue stays. The document opens as a side reader
   on the right (tutorial card, then side-reader). Full screen of this
   shape keeps a left sidebar when the surface is a library.
2. **Fullscreen reader with a left sidebar.** Global Knowledge is the
   named example: topic rail on the left, article to the right, full
   screen keeps that left sidebar.

Documentation’s tree rail plus article is the same left-to-right pair.
A new docs page copies one of the two named shapes and says which.

## Which shape a page uses

| Page | Catalogue | Open | Edit |
| --- | --- | --- | --- |
| Workflow task collection | List / cards / board | Side-reader on the right; catalogue stays visible | Next panel; editor then preview, left to right |
| Docs / knowledge library | Topic or tree rail | Fullscreen-capable reader with left sidebar | Continues into the edit panel, or into Workflow Editor as the named second flow |
| Tutorial / card library | Card grid | Side-reader on the right | Named edit step after the document |
| Mode 7 library page | Teletext index, then library list | Column page filling the output; companion page beside it when two pages fit | Named way to the same edit step, or the Gridcore rule names teletext as read-only |

Glyphs, Pixel, Grid, Layer, Tools, and teletext Graphics mode are canvas
tools. They are outside this reader path.

## Presentation View advance

Once a document is open, reading follows Presentation View when the
document asks for it, and a new reading page is built so that path can
run:

- One panel per viewport.
- Left to right.
- No vertical scroll.
- Advance: Enter, Space, arrow, or tap.
- Back when the document allows it.
- Progress such as `3 / 12`.
- H2 starts the next panel.

File Next / Previous may still move between documents. Panel progress
counts panels inside the open document.

## Reader width

Wide laptop / desktop / smart TV sizes are typically 9:16, about 2 pages
side by side, 3 columns each. At 4:3 the layout collapses to one page
with 1 to 3 columns by width. See [USX-PROSE-SURFACE.md](USX-PROSE-SURFACE.md).

## Mode 7 library pages

The same published markdown is also readable as teletext library pages
in column format. The page fills the output. Traditional pages sit side
by side to fit, with toolbars above and below as needed. That Gridcore
reader is specified in [GRIDCORE-PAGE-RULE.md](GRIDCORE-PAGE-RULE.md).
When a person opens the document that way, the open motion is still
catalogue, then document, then edit.

## Reader chrome

Reader bars use `.usx-btn` at 48px (40px small), `UIcon`, and semantic
tokens. Close, full screen, and collapse labels stay the same across
the named readers. Display settings stay in Device Settings and the
AppShell light/dark switcher; a reader does not invent local font or
icon plus/minus.
