---
title: Gridcore page rule — Mode 1 and Mode 7
tags: [gridcore, teletext, terminal, display]
personal: false
status: canonical
date: 2026-12-26
---

# Gridcore page rule — Mode 1 and Mode 7

This is the written rule a new Gridcore page follows. Skills point here.
The live `/ucode` hub now uses two traditional pages on wide outputs,
collapses at 4:3, and keeps toolbars above and below the panels.

Related:

- [Gridcore page skill](../skills/gridcore-page/SKILL.md)
- [Display rule](USX-DISPLAY-RULE.md)
- [Click-flow rule](USX-CLICK-FLOW.md)
- [Content contract](developer-notes/CONTENT_CONTRACT_BASELINE.md)
- Copyable recipes:
  [`teletext-mode7.md`](../frontend-vue/src/recipes/copy/teletext-mode7.md),
  [`terminal-ansi.md`](../frontend-vue/src/recipes/copy/terminal-ansi.md)

uCode still owns page-content skills (`teletext-page`, `teletext-graphics`,
`gridcore-recipe`). This MarkSmith skill covers the host page rule.

## The two modes

Gridcore is **Mode 1** (terminal) and **Mode 7** (teletext).

| Mode | Text layout | Native text cell | Face |
| --- | --- | --- | --- |
| Mode 1 terminal | Square register | 8×8 px, 2×2 dots | Press Start 2P |
| Mode 7 teletext | Tall / reading register | 12×20 px, 3×5 dots | Bedstead |

A new Gridcore page is Mode 1 or Mode 7. Host chrome around the canvas
still follows USX Recipe. `--gridcore-*` may read `--usx-*`. `--usx-*`
never reads `--gridcore-*`.

## Smart-TV fill

Teletext fills modern smart-TV sized outputs.

Traditional teletext pages are **40 columns × 25 rows**. Two such pages
side by side are the wide TV composition. They sit side by side so those
screens are filled.

**Toolbars sit above and below** the panels and fill the remaining space
as needed.

## Markdown as column library pages

Teletext also renders markdown as teletext library pages, in column
format. Wrap the body to the column (classic page: 38 columns of body
inside the 40-column page). A library page sits in a single panel, and
in a side-by-side spread when two pages fit. Prose teletext embeds on a
reading surface stay USX Prose Surface; they are not Mode 7 library
pages.

## Shared graphics

Teletext graphic blocks, sprites, glyphs, layers, and similar objects
exist the same way in both Mode 1 and Mode 7. Only the grid cell size
differs, and that difference is for the text layout.

Shared objects are placed on the lattice of whichever mode is showing.
Use that mode’s text cell only when the object is text.

## Display

- Font size across viewports and devices is standardised.
- User display settings still allow font size and icon size to move up
  and down.
- Gridcore faces: Press Start 2P and Bedstead.
- Light and dark switcher stays.
- Inter, Merriweather, and JetBrains Mono remain the Prose choices. On a
  Gridcore surface they are a boundary: host Prose chrome may use them,
  and Mode 1 / Mode 7 text keeps its Gridcore face.

Full display rule: [USX-DISPLAY-RULE.md](USX-DISPLAY-RULE.md).

## What a new Gridcore page answers

1. Mode 1 or Mode 7.
2. Which text cell and face.
3. Single traditional page, or side-by-side TV spread.
4. Where the above/below toolbars sit.
5. How markdown library pages wrap to the column.
6. Which standardised size the text and icons use, and how the user’s
   size step applies without changing the face.

## Recorded live disagreement

Written contracts can still disagree with this rule in places: a 74×25
architecture default and extra hub tabs. The live hub no longer uses a
four-page grid or floating teletext controls. Mode 1 and Mode 7 now fit
native 8×8 and 12×20 cells, including integer zoom, and keep the tall
cell at 3:5 when a keypad shortens the panel. Graphics opens on the
current teletext page. Graphic objects stay shared; only the text cell
changes. A new page follows **this** rule.
