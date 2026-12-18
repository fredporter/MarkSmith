---
name: usx-recipe
description: Apply and verify USX recipe styling on uDOS surfaces — AppShell hosting, UIcon and .usx-btn controls, semantic tokens, prose measure, and the fixture, viewport, theme and state checks from the canonical USX style spec. Use when building, restyling or reviewing a recipe surface.
---
# USX recipe styling

The canonical baseline is Wizard-owned Layer 0. Read it, never edit it from
a product checkout: `~/Public/global-knowledge/standards/USX-STYLE-SPEC.md`
(v1.1.0), `USX-STANDARDS.json` for scales and presets, and
`PROSE-STANDARDS.md` for document content. The shared `@udos/usx-tokens`
package implements the CSS; uCore owns the renderers. Pick the recipe by ID
from `uCore/frontend-vue/src/recipes/manifest.json` (mirrored in
`tests/fixtures/recipe_manifest.json` for standalone runs): `task-list`,
`authoring-workbench`, `prose-document`, `card-matrix`, `settings-form`,
`story-form`, `system-page`, `alerts-suite`, `assistant-ui`. For character
canvas content use the gridcore-recipe Skill; for font mismatches use
usx-typography-audit. This Skill covers the surface around them.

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
6. Express the example as structured data in the uEngineering recipe
   fixture (`recipes/fixtures/`). Fixture copy, statuses and actions
   demonstrate layout; they do not establish product behaviour. If a
   recipe has no renderer yet, record that on the card — do not fake one
   in uEngineering, whose previews are illustrations.

## Verify

Run deterministic checks before involving a model, from the uEngineering
checkout with the uCore frontend on port 5175:

```sh
python3 ../uCore/scripts/check_content_contract.py \
  --root frontend-vue/src/recipes --root frontend-vue/src/surfaces/recipes
node scripts/verify_recipe_previews.cjs
```

Then review the actual uCore render, not a screenshot of the fixture:

- Widths: the canonical 360, 768 and 1200 CSS pixel review points plus
  fluid width; the scripted check covers 390 and 1280.
- Themes: light and dark, including muted text and border contrast.
- States: long and empty content, text wrapping, and the relevant loading,
  error or confirmation state.
- Input: keyboard order and visible focus, touch targets, and assistive
  technology behaviour in the working surface. The viewport switch is a
  layout check, not proof of touch or keyboard behaviour.

Record the recipe ID, fixture, viewport, theme, state and any failed check
on the Engineering card. If output needs a summary, pipe an approved
excerpt of up to 8,000 characters into `python3 engineering.py
summarise-local`.

Escalate with the fixture, the exact failed check and the smallest relevant
diff. Keep the existing CI and review gates; a passing illustration in
uEngineering is not evidence the uCore renderer is correct.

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
