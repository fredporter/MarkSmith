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

## Docs one-style (v3.4.0)

The bundle also carries the Documentation surface, canonically, so local and
published articles are the same style from the same file:

| Piece | Canonical classes | Local source mirrored |
|---|---|---|
| Card catalogue | `.usx-docs`, `.usx-catalogue`, `.usx-catalogue-card` (+`__icon/__body/__title/__meta/__hint/__count/__actions`), `.usx-catalogue-list` | KnowledgeIndex topic/layer/library cards |
| LHS reader | `.usx-reader-layout` > `.usx-sidebar` + `.usx-reader-content` > `.usx-article.usx-prose` | LocalWikiReader wiki-body/sidebar/content/article |
| Sidebar | `.usx-sidebar` (+`__head/__filter/__nav/__group/__group-title/__outline`), `.usx-nav-list`, `.usx-nav-link[aria-current]`, `.usx-outline-link` | DocumentationSidebar |
| Prose | `.usx-prose` (unchanged contract) | DocumentArticle / wiki article |
| Published aliases | `nav.top-nav`, `div.layout`, `aside.sidebar`, `.section-label`, `.site-header/.site-main/.site-footer`, `.repo-card`, `.doc-row` | global-knowledge `_site` + docs-publish HTML, no markup change needed |

Published wiring: `~/Public/global-knowledge/_site/style.css` is now a single
`@import "/assets/usx/usx.css"`; `backend/app/services/docs_publish.py` writes
the canonical bundle bytes as its `assets/style.css` and marks pages
`body.usx-reader` with `.usx-prose` article bodies — its old forked palette is
gone. Local surfaces add the canonical classes alongside their scoped hooks
(DocumentationSidebar / DocumentationSurface / KnowledgeIndex / LocalWikiReader
were mid-edit in another lane when v3.4.0 landed; the classes are in the
bundle they already import, ready to adopt without a style fork).

## Gate

USX gate (`docs/USX-GATE.md`) runs strict on the token-only sources
(`usx-reader.css`, template). The generated bundle is the token home, so it
contains the hex values by design and is exempt, like `tokens/*.css`.
