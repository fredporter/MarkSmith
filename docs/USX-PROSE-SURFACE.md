---
title: USX Prose Surface — new reading page rule
tags: [usx, prose, layout, display, presentation]
personal: false
status: canonical
date: 2026-12-26
---

# USX Prose Surface — new reading page rule

This is the written rule a new reading page follows. Skills point here.
Hub reader chrome, display settings, and Presentation View follow this
rule. Published and hosted surfaces outside the hub stay later work.
This document does not restyle those hosted surfaces.

Related:

- [USX Recipe skill](../skills/usx-recipe/SKILL.md)
- [Display rule](USX-DISPLAY-RULE.md)
- [Presentation View and Story Form](UCORE-PROSE-PRESENTATION-STORY-FORM.md)
- [Click-flow rule](USX-CLICK-FLOW.md)
- [USX layout shells](USX-LAYOUT.md)
- Copyable recipe: [`frontend-vue/src/recipes/copy/prose-document.md`](../frontend-vue/src/recipes/copy/prose-document.md)

## What a new reading page does

1. Host inside AppShell. Follow USX Recipe: `UIcon`, `.usx-btn`, semantic
   `--usx-*` tokens, 48px controls (40px small), no inline styles.
2. Wrap markdown HTML in `.usx-prose`. Prefer `.usx-prose-frame` so reader
   chrome and the reading body share one inset. Use `DocumentArticle` or
   `DocumentRenderer` when those shared renderers already apply the wrap.
3. Keep reader chrome and editor controls outside the prose body.
4. Keep continuous reading text in one measured column:
   `--usx-prose-width` (72ch). Page columns are the page structure around
   that measure. Stretching an article across a wide display is debt.
5. Declare a column page. Column layout is the page structure.
6. Follow the display sizes, orientation, and collapse rules below.
7. Follow the [display rule](USX-DISPLAY-RULE.md): one standardised font
   size across viewports, with user plus/minus still available.
8. Default reading is document view. When the document asks for
   Presentation View, follow
   [Presentation View and Story Form](UCORE-PROSE-PRESENTATION-STORY-FORM.md).
9. Follow the [click-flow rule](USX-CLICK-FLOW.md): catalogue, then
   document, then edit, with collapsible panels moving left to right.

## Column layout

Column layout is important. A new page declares its columns. How much
content is on the page never shrinks, stretches, or recentres the frame
(see [USX-LAYOUT.md](USX-LAYOUT.md)).

### Display sizes

Wider viewports map to three display sizes: **laptop**, **desktop**, and
**smart TV**.

### Wide sizes — 9:16

Those wide sizes are typically **9:16** in orientation: about **2 pages
side by side**, each with **3 columns**, for **6 columns total**.

Keep **9:16** as written.

### Collapse at 4:3

Once the viewport reaches **4:3** in orientation, the layout collapses to
a **single page**, with **1 to 3 columns** depending on width.

### Reading measure inside the page

A reading body stays one 72ch column unless a named multi-column pattern
says otherwise. `.usx-prose-columns` is for independent groups, not for
splitting one article into three text columns.

Presentation View is one panel per viewport. That panel is the whole
reading stage. It is a single stage, and the page columns sit around it
when the document is in document view.

## Display rule

Font size across viewports and devices is standardised. User display
settings still allow font and icon size plus and minus. The faces, Prose
code faces, and light/dark switcher are in
[USX-DISPLAY-RULE.md](USX-DISPLAY-RULE.md).

## Presentation View and Story Form

Story Form: continuous Markdown; H2 starts a panel; H3 stays inside the
panel; source thematic breaks are never rewritten.

Presentation View: one panel per viewport, left to right, no vertical
scroll, overflow is an error by default, Typeform-style advance
(Enter, Space, arrow, or tap). Progress reads like `3 / 12`.

Full spec: [UCORE-PROSE-PRESENTATION-STORY-FORM.md](UCORE-PROSE-PRESENTATION-STORY-FORM.md).

Default readers stay in document view until the document sets
`uCore.view: presentation`.

## Copyable recipe

`prose-document` is the recipe for a new reading page. Copy
[`frontend-vue/src/recipes/copy/prose-document.md`](../frontend-vue/src/recipes/copy/prose-document.md)
and the JSON fixture beside it. The live reader to follow is
`DocumentRenderer` / `DocumentArticle`. The recipe manifest records this
as a copyable recipe.

## Recorded live profiles and remaining disagreement

The written wide sizes stay **9:16** as given.

Live display profiles on this checkout are `handheld`, `desktop`, and
`ten-foot`. The hub never sets `data-display`. Ten-foot stage CSS is
**16:9**. DEVICE-DISPLAY and USX-STANDARDS also list desktop and 10-foot
TV as 16:9, and 9:16 as the mobile portal. Laptop is not a named live
profile.

The display rule keeps one standardised font size. This pass does not
invent a second type or icon scale per laptop / desktop / smart TV.

The hub shell now uses `usx-page--6col` on outputs wider than 4:3, and
collapses to the 1280px frame with 1 to 3 columns at 4:3. That collapsed
frame still fits the viewport, so a 1024px 4:3 view shows its columns
in full. A 1440px laptop width is wider than 4:3, so it keeps 6 columns;
the tracks share that frame. The pre-existing Column spec in
[GRID_ALGEBRA_COLUMN_SPECS.md](GRID_ALGEBRA_COLUMN_SPECS.md) still lists
1–4 columns by viewport width, including 3 columns at 1440–1920px. A
new page follows **this** rule.
