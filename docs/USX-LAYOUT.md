---
title: USX layout and element standard
tags: [usx, layout, elements, standardisation]
personal: false
status: canonical
date: 2026-12-24
---

# USX layout and element standard

Fred, 2026-12-24. Implements §8 (layout) of the
[USX standardisation plan](developer-notes/USX-STANDARDISATION-PLAN.md) and the element
addendum of the same evening. Tokens live in `@udos/usx-tokens`
(`packages/usx-tokens/tokens/tokens-layout.css` and
`tokens-elements.css`); shell and element classes live in
`packages/usx-tokens/usx-standard.css`. Measurements live in
[USX-BENCHMARKS.md](USX-BENCHMARKS.md), produced by
`frontend-vue/scripts/usx-layout-benchmark.mjs`.

New reading pages also follow [USX-PROSE-SURFACE.md](USX-PROSE-SURFACE.md):
laptop / desktop / smart TV; wide sizes typically **9:16** with about 2
pages × 3 columns; at **4:3** one page with 1 to 3 columns by width.
The live hub shell now opens `usx-page--6col` on outputs wider than 4:3.
The collapsed frame stays 1280px as a maximum and still fits a
narrower 4:3 viewport, so its 1–3 columns stay fully visible.
The tabbed surface toolbar spans the viewport. Surface content keeps
the written column, page, and double arrangements, evenly spaced and
centre-top aligned.

Two rules govern everything below:

1. **Column structure, not content size.** Page widths and layouts come
   from the column structure a page declares. How much content happens
   to be on the page never shrinks, stretches or re-centres the frame.
2. **Shared element sizing.** Inputs, pickers, buttons, toggles and
   cards share height and padding tokens, so a row of mixed controls
   has one height and the action hierarchy reads from size alone.

## Page frame and shell classes

Every page declares a shell class:

```html
<div class="usx-page usx-page--2col"> …cards… </div>
```

| Class | Columns | Min width token | Value | Max width token | Value |
|---|---|---|---:|---|---:|
| `usx-page--1col` | 1 | `--usx-page-1col-min-width` | 328px | `--usx-page-1col-max-width` | 1280px |
| `usx-page--2col` | 2 | `--usx-page-2col-min-width` | 632px | `--usx-page-2col-max-width` | 1280px |
| `usx-page--3col` | 3 | `--usx-page-3col-min-width` | 936px | `--usx-page-3col-max-width` | 1280px |
| `usx-page--4col` | 4 | `--usx-page-4col-min-width` | 1240px | `--usx-page-4col-max-width` | 1280px collapsed; wide frame when wider than 4:3 |
| `usx-page--6col` | 6 | `--usx-page-6col-min-width` | 1848px | `--usx-page-6col-max-width` | wide frame; collapses to 1–3 columns at 4:3 |

Shell aliases `--usx-shell-{n}col-min/max` point at the same tokens
(plan §8 naming); there is one home per value.

How to read the table:

- **Max follows the written page rule.** At 4:3 and taller the frame
  maximum is the existing 1280px shell (`--usx-max-width`). The live
  frame still shrinks to the viewport, so a 1024px 4:3 view shows its
  columns in full. Wider than 4:3 the frame opens to the 6-column
  width so two pages of three columns can sit side by side. Classes
  still differ in the column tracks inside the frame, so a sparse page
  and a dense page align their outer edges.
  A page that wants a narrower reading measure constrains its prose
  (`--usx-prose-width`) inside the frame; it does not narrow the frame.
- **Min is the narrowest frame that fits that many minimum columns**:
  `n × --usx-layout-col-min (280px) + (n−1) × --usx-page-gap (24px) +
  2 × --usx-page-padding-inline (24px)`. Below the minimum the column
  count steps down (4→3→2→1) and items stack in source order. Tracks
  never squeeze below `--usx-layout-col-min` on 1–4 column shells and
  on the 4:3 collapse, and the frame itself never forces horizontal
  scroll (`min-width: 0`, tracks capped at `min(100%, …)`).
- **Wide 6-col tracks share the frame.** `docs/USX-PROSE-SURFACE.md`
  maps laptop, desktop, and smart TV to 6 columns when the viewport is
  wider than 4:3. A 1440px laptop width is one of those wide sizes.
  Six 280px tracks need 1848px, so on a wide 6-col page the tracks
  share the available frame and may sit below 280px. The 280px floor
  still applies to 1–4 column shells and to the 4:3 collapse.
- **Sparse aligns with dense.** Empty tracks collapse and the cards
  present stretch to the frame. One card on a 2-col page is frame-wide,
  not content-wide. Empty space is honest; a narrow orphan page is a
  defect.
- **Cards size to their column**, not their content
  (`--usx-page-card-min-width`, `--usx-page-card-padding`,
  `--usx-page-card-gap`). Spans: `usx-page__span-2/3/4` (only where two
  minimum columns fit) and `usx-page__span-full`.
- Full-bleed surfaces (editor, terminal/GridCore canvas, maps) are the
  named exception to the frame: they fill the shell content area and
  say so in their batch report. They still use the shared outer
  padding for their toolbars and panels.

### Shared outer padding

One responsive scale everywhere (Fred, 2026-12-27): minimal but
never zero on small viewports, growing with the screen, capped at
the desktop inset. `--usx-shell-padding-inline` is
`clamp(8px, 2.5vw, 24px)` — 9px at 360px, 19px at 768px, 24px from
960px up — and `--usx-page-padding-inline` / `-block` alias the
shell tokens. Sidebar (`--usx-sidebar-padding-*`, item rows
`--usx-sidebar-item-*`, width `--usx-reader-sidebar-width`), reader
pane (`--usx-reader-padding-*`) and catalogue
(`--usx-catalogue-gap`, `--usx-catalogue-card-padding`) ride the
same scale; see [USX reader modes](USX-READER-MODES.md) for the
table and ownership rules. The page frame, `main`,
`.surface__content`, `.surface__header`, tab bars and topbars all
consume these tokens (via the `--usx-surface-*-padding` aliases), so
every surface insets by the same amount at the same viewport, and
no surface stacks its own clamp on a pane that already insets.
The tabbed toolbar still spans the viewport width. Content inside
`.surface__content` stays on the column, page, or double frame and
sits centre-top.

The frame owns the padding; its scroll container owns none
(`.surface__content:has(> .usx-page) { padding: 0 }`), or the inset
doubles and edges stop aligning. Nested regions align to the parent
grid and never introduce their own outer-padding scale or width system.

### Single scroll container

One scroll region per surface: the shell content area
(`.surface__content`, or `main` when the surface provides none).
AppShell enforces this — when a surface renders `.surface__content`,
the shell main stops scrolling underneath it.

No nested scroll — no scrollable card inside a scrollable page, no
double scrollbar — except the named exceptions, each marked in markup
so the benchmark counts it separately instead of as debt:

| Exception | Marker | Why |
|---|---|---|
| Editor | `data-usx-scroll-exception="editor"` | Code/text editing surface with its own viewport |
| Terminal / GridCore | `data-usx-scroll-exception="terminal"` | Terminal scrollback, teletext/grid canvas |
| Tables | `data-usx-scroll-exception="table"` or `.usx-table-scroll` | Wide tables scroll inline, never the page |
| Shell navigation | `data-usx-scroll-exception="navigation"` | AppShell sidebar / tab nav chrome |

An unnamed nested scroller is debt. Overflow is designed, not
discovered: below a class minimum columns stack in source order,
toolbar groups wrap, tables scroll inline, long words wrap
(`overflow-wrap: anywhere` on identifiers) — the page never scrolls
sideways.

## Elements

### Shared control sizing

| Token | Value | Used by |
|---|---:|---|
| `--usx-control-height-sm` | 40px | Small buttons/inputs, dense toolbars only |
| `--usx-control-height` | 48px | Inputs, pickers, standard buttons, toggle rows |
| `--usx-control-height-lg` | 56px | Primary actions |
| `--usx-control-padding` | 8px 16px | Inputs, pickers |
| `--usx-control-radius` | `--usx-radius-md` | Inputs, pickers, buttons |
| `--usx-control-border` | 1px solid border token | Inputs, pickers |

A row mixing an input, a picker, a secondary button and a toggle is
48px tall everywhere. Per-surface heights (32px settings rows, 36px
icon buttons, 44px dashboard controls) are debt; the benchmark's
element-height variance is how it is counted.

### Picker: chevron-down-in-a-box

Every dropdown is a select inside a picker wrapper — `USelectChevron`
in Vue, `.usx-picker` elsewhere — and carries the same affordance: a
chevron-down in its own boxed compartment at the inline end of the
control, full control height, divided by a border, on the variant
surface. Tokens: `--usx-picker-chevron-box-width` (48px, the control
height), `--usx-picker-chevron-size` (20px),
`--usx-picker-padding-inline-end` (box + inset, reserved so text never
runs under the chevron). A bare `<select>` is debt: CSS alone cannot
draw the box, and the benchmark counts bare selects and
chevron-box compliance per surface.

### Button hierarchy: Pico-style primary

Primary actions are larger, with generous padding, so rank reads from
size before colour:

| Rank | Class | Height | Padding |
|---|---|---:|---|
| Primary | `.usx-btn--primary`, `UButton variant="primary"` | `--usx-btn-height-primary` 56px | `--usx-btn-padding-primary` 16px 32px |
| Secondary | `.usx-btn`, `.usx-btn--secondary` | `--usx-btn-height` 48px | `--usx-btn-padding-secondary` 8px 24px |
| Small | `.usx-btn--sm` | `--usx-btn-height-sm` 40px | `--usx-btn-padding-sm` 8px 24px |
| Large | `.usx-btn--lg` | `--usx-btn-height-lg` 64px | `--usx-btn-padding-lg` 24px 48px |

Size comes from the class. A bare `type="submit"` gets primary colour
only and is debt until it declares its rank. Icon buttons are
content-sized atoms: square at `--usx-control-height`, no primary
padding. Chips and pills are the other named content-sized atoms.

### Toggles and cards

The toggle row shares `--usx-control-height`; track and thumb are
tokenised (`--usx-toggle-track-width/height`, `--usx-toggle-thumb-size`,
`--usx-toggle-thumb-travel`) so every switch is the same switch.
Cards share `--usx-card-padding` (24px, via
`--usx-page-card-padding`), `--usx-card-gap`, `--usx-card-radius` and
`--usx-card-border` on every surface.

## Reference adoption

- **AppShell** (`frontend-vue/src/layouts/AppShell.vue`): `usx-shell`
  root, `usx-scroll-region` main that yields scrolling to
  `.surface__content`, sidebar marked as the navigation exception.
- **Preferences** (`SystemSurface.vue`, Device + Identity tabs):
  `usx-page usx-page--2col` frame, card padding and control heights
  from tokens, no per-surface width/gap/height values.
- Global primitives (`main`, `.surface__content`, headers, tab bars,
  `.usx-card`, `.usx-grid`, buttons, inputs, pickers) consume the
  tokens, so unconverted surfaces align their outer padding and
  control heights before their own batch arrives. Their internal
  layouts remain their batch's work.

## Benchmark

`frontend-vue/scripts/usx-layout-benchmark.mjs` drives system Chrome
via Playwright against the dev server (default `127.0.0.1:5175`) at
360 / 768 / 1200 and reports, per surface:

- frame selector/class, content left/right/width, effective outer
  padding; **width alignment delta** and **padding variance** across
  surfaces per viewport;
- **nested scroll count** (scrollable regions nested inside another,
  named exceptions counted separately) and horizontal overflow;
- **element height variance** (distinct heights and range across
  inputs, pickers and standard buttons) with per-category compliance
  against the token heights;
- **chevron compliance** (selects with a chevron, and with the boxed
  compartment) and bare-select count;
- **action size compliance** (primary buttons at ≥56px with ≥32px
  inline padding).

Rows are appended to [USX-BENCHMARKS.md](USX-BENCHMARKS.md) in its
delta format. Unmeasured is never zero.
