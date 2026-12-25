# USX stylesheet — one canonical file, local + cloud

Fred, 2026-12-25: one USX standard stylesheet for local and cloud.

## The file

`packages/usx-tokens/usx.css` — tokens + prose reader + light/dark/system in
one generated bundle. **Never edit it.** Edit a source and rebuild:

| Source | Owns |
|---|---|
| `packages/usx-tokens/tokens/*.css` | `--usx-*` token values (light defaults) |
| `packages/usx-tokens/themes/light.css` / `dark.css` | explicit theme overrides |
| `packages/usx-tokens/usx-prose.css` | `.usx-prose` reader prose contract |
| `packages/usx-tokens/usx-reader.css` | `body.usx-reader` standalone primitives (topbar, cards) |
| `packages/usx-tokens/VERSION` | version, synced with `package.json` |

```bash
python3 packages/usx-tokens/scripts/build_usx_css.py            # rebuild bundle + template copy
python3 packages/usx-tokens/scripts/build_usx_css.py --check    # stale-bundle gate
python3 packages/usx-tokens/scripts/build_usx_css.py \
  --copy-to ~/Code/Depot/usx --copy-to ~/Public/assets/usx      # pin + publish copies
python3 packages/usx-tokens/tests/test_usx_bundle.py            # contract tests
```

## Theme behaviour (no JS)

Light by default. Dark follows the OS via `prefers-color-scheme` (the builder
re-emits the `themes/dark.css` overrides under that media query). Pin a mode
with `data-theme="light"` or `data-theme="dark"` on `<html>`; `.dark` also
works for the app shell. `color-scheme` is set so form controls match.

## Consumers — same bytes everywhere

| Surface | How |
|---|---|
| MarkSmith frontend | `import "@udos/usx-tokens/usx.css"` in `frontend-vue/src/main.ts`, then c64/teletext/high-contrast themes, then `usx-standard.css` (app shell only; deliberately not in the bundle so reader pages scroll) |
| Public / Funnel (`~/Public`) | `assets/usx/usx.css`, one `<link>` in `index.html` (theme packs still layer after it) |
| GitHub Pages editions | copy `packages/usx-tokens/templates/gh-pages-edition/` (index.html + usx.css + .nojekyll) |
| Depot pin | `~/Code/Depot/usx/` — `usx.css`, `VERSION`, `sha256sums.txt`, `PIN.md` |

All copies are byte-identical and sha256-pinned; the tests fail if the bundle
is stale or the template copy drifts. Legacy per-token copies under
`~/Public/assets/usx/` remain for old pages but nothing new links them.

## Gate

USX gate (`docs/USX-GATE.md`) runs strict on the token-only sources
(`usx-reader.css`, template). The generated bundle is the token home, so it
contains the hex values by design and is exempt, like `tokens/*.css`.
