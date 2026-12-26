# Copyable recipe: prose-document

New reading page. Follow `docs/USX-PROSE-SURFACE.md`, `docs/USX-DISPLAY-RULE.md`,
`docs/USX-CLICK-FLOW.md`, and `docs/UCORE-PROSE-PRESENTATION-STORY-FORM.md`.

Fixture: `prose-document.json`. Live owner: `DocumentRenderer` /
`DocumentArticle` on Knowledge and Documentation.

## Markup to copy

```html
<div class="usx-page usx-page--1col">
  <div class="usx-prose-frame">
    <article class="usx-prose">
      <h1>Article title</h1>
      <p>Reading body stays one measured column.</p>
      <pre><code>const face = "JetBrains Mono";</code></pre>
    </article>
  </div>
</div>
```

## Rules this copy carries

- Wrap markdown HTML in `.usx-prose`. Prefer `.usx-prose-frame`.
- Keep reader chrome outside the prose body. Use `.usx-btn` and `UIcon`.
- Page columns follow the Prose Surface rule: laptop / desktop / smart TV;
  wide sizes typically 9:16 with about 2 pages × 3 columns; at 4:3 one
  page with 1 to 3 columns by width.
- Reading measure stays `--usx-prose-width` (72ch).
- Standardised font size; user font and icon plus/minus; Inter /
  Merriweather / JetBrains Mono; Prose code may use JetBrains Mono,
  Press Start 2P, or Bedstead; light/dark switcher stays.
- Default view is document. `uCore.view: presentation` uses H2 panels.
- Click-flow: catalogue, then document, then edit, left to right.
  Library pages use the fullscreen reader with a left sidebar.
  Card libraries use the side-reader.

No inline styles. Semantic `--usx-*` tokens only.
