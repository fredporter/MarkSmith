---
name: usx-recipe
lane: udos
owner: MarkSmith
version: 0.0.0
description: "Apply and verify USX recipe styling on uDOS surfaces — AppShell hosting, UIcon and .usx-btn controls, semantic tokens, prose measure, column pages, display rule, click-flow, Presentation View, and the fixture, viewport, theme and state checks. Use when building, restyling or reviewing a recipe surface or a new reading page."
tier: deterministic
task: apply-usx-recipe
max_input: 8000
output: recipe-surface-proof
escalate_on: audit-gate-fail
---

# USX recipe styling

The canonical baseline is Wizard-owned Layer 0. Read it, never edit it from
a product checkout: `~/Public/global-knowledge/standards/USX-STYLE-SPEC.md`
(v1.1.0), `USX-STANDARDS.json` for scales and presets, and
`PROSE-STANDARDS.md` for document content. The shared `@udos/usx-tokens`
package implements the CSS; MarkSmith owns the renderers. Pick the recipe by ID
from `frontend-vue/src/recipes/manifest.json`: `task-list`,
`authoring-workbench`, `prose-document`, `card-matrix`, `settings-form`,
`story-form`, `system-page`, `alerts-suite`, `assistant-ui`,
`teletext-mode7`, `terminal-ansi`. Copyable recipes for names that have
no gallery renderer live in `frontend-vue/src/recipes/copy/`. For a
Gridcore Mode 1 or Mode 7 page use the uCode `gridcore-page` skill. For font
mismatches use usx-typography-audit.

A new reading page follows:

- `docs/USX-PROSE-SURFACE.md` — column layout, laptop / desktop / smart TV,
  9:16 as written, 4:3 collapse
- `docs/USX-DISPLAY-RULE.md` — standardised type, plus/minus, faces
- `docs/UCORE-PROSE-PRESENTATION-STORY-FORM.md` — Presentation View and Story Form
- `docs/USX-CLICK-FLOW.md` — catalogue, document, edit
- `docs/USX-LAYOUT.md` — live 1–4 column shells and 48px / 40px controls

## Apply

1. Host inside AppShell with GlobalToolbar navigation. A hosted surface
   does not add a second Dashboard or back bar; keep surface tabs for views
   within the surface.
2. Use `UIcon` (Material Symbols) for web action icons and `.usx-btn` for
   buttons. Links are for navigation. Label icon-only controls, preserve
   visible keyboard focus, and give destructive actions an explicit label
   and confirmation. Emojis are never action buttons.
3. Style only with shared semantic tokens: canvas, surface, text, border
   and status. Warnings use `--usx-color-warning`; amber CRT phosphor
   (`text-amber-*`) is prohibited outside a GridCore viewport. No raw hex,
   no literal font stacks — reference the `--usx-*` tokens so light and
   dark both stay legible.
4. Use the shared spacing, radius and typography scales, and the shared
   control and touch target sizes (48px, 40px small). Cards and fields
   reflow in the space available; the primary action stays reachable by
   keyboard and on narrow or touch layouts.
5. Document content follows the Prose policy: comfortable measure up to
   72ch, preserved heading hierarchy, code and tables. Keep reader chrome
   and editor controls outside the prose body. Status stays meaningful in
   words, not colour alone.
6. Express the example as structured data. Copyable recipes live in
   `frontend-vue/src/recipes/copy/`. Fixture copy, statuses and actions
   demonstrate layout; they do not establish product behaviour. If a
   recipe has no gallery renderer yet, copy the file in that folder and
   name the live owner surface on the card.

## New reading page

1. Wrap markdown HTML in `.usx-prose`. Prefer `.usx-prose-frame`. Use
   `DocumentArticle` or `DocumentRenderer` when those renderers already
   apply the wrap.
2. Declare a column page. Column layout is the page structure. Continuous
   reading text stays in one 72ch column.
3. Wider viewports map to laptop, desktop, and smart TV. Those wide sizes
   are typically **9:16**: about 2 pages side by side, each with 3 columns,
   6 columns total. Keep 9:16 as written. Once the viewport reaches 4:3,
   collapse to a single page with 1 to 3 columns depending on width.
4. Font size across viewports is standardised. User settings keep font and
   icon size plus/minus; Inter / Merriweather / JetBrains Mono; Press
   Start 2P and Bedstead as Gridcore faces that may also be used for Prose
   code; light/dark switcher stays.
5. Default reading is document view. When the document sets
   `uCore.view: presentation`, H2 starts a panel, one panel fills the
   viewport, and advance is Enter, Space, arrow, or tap.
6. Click-flow: catalogue, then document, then edit. Collapsible panels.
   Left to right. Named readers: side-reader after a card, and fullscreen
   reader with a left sidebar.

## Verify

Run deterministic checks before involving a model, from the MarkSmith
checkout:

```sh
python3 skills/usx-recipe/scripts/audit_gate.py
python3 skills/usx-recipe/scripts/check_page_skills.py
python3 skills/usx-typography-audit/scripts/scan.py --repo .
```

Then review the actual render, not a screenshot of the fixture:

- Widths: the canonical 360, 768 and 1200 CSS pixel review points plus
  fluid width. Also check the named display sizes and 9:16 / 4:3 as
  written in `docs/USX-PROSE-SURFACE.md`.
- Themes: light and dark, including muted text and border contrast.
- States: long and empty content, text wrapping, and the relevant loading,
  error or confirmation state.
- Input: keyboard order and visible focus, touch targets, and assistive
  technology behaviour in the working surface. The viewport switch is a
  layout check, not proof of touch or keyboard behaviour.
- Click-flow: catalogue, document, edit, collapse, and Presentation View
  advance when that view is in scope.

Record the recipe ID, fixture, viewport, theme, state and any failed check.
Keep the existing CI and review gates.

Escalate with the fixture, the exact failed check and the smallest relevant
diff.

## Audit gate (enforced)
No inline styling. Recipe components only (UIcon, .usx-btn, ListCardToggle, recipe manifest IDs), semantic --usx-* tokens only. Never invent styles inline or per-surface.
Gate: python3 skills/usx-recipe/scripts/audit_gate.py [--strict] [--files <changed>]
Fails strict on inline style=, raw hex, literal font-size/radius, text-amber outside GridCore. PRs touching frontend must pass --strict on changed files; full-tree report tracks legacy debt. Visual verification on actual surface required before claiming done.

## Shared header and Prose layout

- Use UsxTopRow for Workflow titles, actions and ListCardToggle. Put labelled
  selects directly in the actions slot. The component owns column placement,
  control sizing and reflow. Avoid panel overrides of its internal classes.
- Render a widget title once. Use the embedded panel's heading slot to keep
  its actions beside the heading. Keep instructions beside the relevant input.
- Use DocumentArticle or DocumentRenderer for prose. The renderer applies
  usx-prose-frame to align reader controls and content, and usx-prose to the
  reading body. Avoid a second typography wrapper in previews and exports.
- Use usx-prose-columns for independent groups. Continuous text stays in one
  measured column. Maintain shared grid rules in packages/usx-tokens/usx-prose.css.
- From frontend-vue run playwright test workflow-cleanup.spec.ts -g "USX header"
  and the UsxTopRow and AuthoringRecipeView tests. Check narrow
  and wide layouts in both themes before adding a new layout rule.
