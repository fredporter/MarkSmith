# @udos/usx-tokens

**USX Design Token System v3.4.0** — shared CSS custom properties for uDos surfaces.

Used by:
- **MarkSmith** (`@marksmith/frontend`) — vault, editor, skills and documentation
- **HomeNest** (`homenest-console`) — 10-foot living-room media + automation console

## Canonical bundle: usx.css (local + cloud)

One generated stylesheet — tokens + prose reader + light/dark/system —
shipped byte-identical to MarkSmith, `~/Public` (Funnel) and GitHub Pages
editions (`templates/gh-pages-edition/`), sha256-pinned in `~/Code/Depot/usx/`.
Never edit `usx.css`; edit `tokens/`, `themes/light|dark.css`, `usx-prose.css`
or `usx-reader.css`, bump `VERSION` + `package.json`, then
`python3 scripts/build_usx_css.py --copy-to ~/Code/Depot/usx --copy-to ~/Public/assets/usx`.
Full contract: `docs/USX-STYLESHEET.md` in MarkSmith.

## Architecture

```
@udos/usx-tokens/
├── tokens/              ← Canonical CSS custom property definitions
│   ├── tokens-color.css      ← --usx-color-primary, --surface, --border, etc.
│   ├── tokens-components.css ← --usx-radius, --card-padding, --tab-border
│   ├── tokens-spacing.css    ← --usx-spacing-xs → 2xl
│   ├── tokens-touch.css      ← --usx-touch-min touch targets
│   ├── tokens-layout.css     ← --usx-page-* frame/columns (docs/USX-LAYOUT.md)
│   ├── tokens-elements.css   ← --usx-control-*/btn-*/picker-*/toggle-* sizing
│   └── tokens-typography.css ← --usx-font-size, --family, --weight
│
├── themes/              ← Theme overrides (swap variable values only)
│   ├── dark.css
│   ├── light.css
│   └── high-contrast.css
│
├── home-nest/           ← 10-foot console additions
│   ├── console-grid.css      ← 12-column TV grid, poster wall, launcher tiles
│   ├── controller-focus.css  ← dpad/gamepad focus rings, button hints
│   └── media-player.css       ← Now-playing bar, transport, seek, volume
│
├── usx-standard.css     ← Layout primitives (surfaces, cards, tabs, buttons)
├── usx-prose.css        ← Prose contract: markdown, longform, citations, callouts
└── README.md
```

## Usage

### In any uDos Vue surface

```css
/* Import in order: PicoCSS base → tokens → theme → standard → optional */
@import '@picocss/pico';
@import '@udos/usx-tokens/tokens/tokens-color.css';
@import '@udos/usx-tokens/tokens/tokens-components.css';
@import '@udos/usx-tokens/tokens/tokens-spacing.css';
@import '@udos/usx-tokens/tokens/tokens-touch.css';
@import '@udos/usx-tokens/tokens/tokens-typography.css';
@import '@udos/usx-tokens/themes/dark.css';
@import '@udos/usx-tokens';
```

### In template

```html
<div class="usx-surface">
  <header class="surface__header">
    <h1 class="surface__title">My Surface</h1>
  </header>
  <main class="usx-main">
    <div class="usx-card">
      <p>Content using var(--usx-color-on-surface)</p>
    </div>
  </main>
</div>
```

## Design Philosophy

1. **PicoCSS is the base framework.** USX tokens layer on top as the canonical variable system.
2. **Zero hardcoded values.** Every color, spacing, radius uses `var(--usx-*)`.
3. **Themes only override variable values** — they don't change CSS rules.
4. **HomeNest extends, never forks.** Console additions live in `home-nest/` and import AFTER the core tokens.

## Publishing

```bash
cd packages/usx-tokens
npm version patch  # or minor / major
npm publish --access public
```

## Version History

| Version | Date | Changes |
|---------|------|---------|
| 3.5.0 | 2026-12-27 | Ross adoption: Depot-pinned uico 0.12.0 (MIT) as base layer under USX (`vendor/uico.css` + `tokens/tokens-uico.css`; existing unlayered USX tokens override, no value changes) and drab 8.0.4 reader styles (`reader/drab-reader.css`, published/reader only). Approved-by: Fred. |
| 3.4.0 | 2026-12-25 | Docs one-style in the bundle: card catalogue, LHS reader layout, sidebar, article prose + published-article aliases, identical local Documentation and online. |\n| 3.3.0 | 2026-12-25 | Canonical `usx.css` bundle: tokens + prose + reader, light/dark/system, Depot pin, Public/Funnel + GitHub Pages copies. |\n| 3.2.0 | 2026-11-23 | `usx-prose.css` published as the Prose contract: token-only markdown, reading stack `--usx-font-family-reading`, `--usx-line-height-code`, citation chips, callouts on status tokens. |
| 3.0.0 | 2026-07-08 | Extracted from uCore `frontend-vue/src/styles/`. Added HomeNest 10-foot console additions. Added PicoCSS peer dependency. |