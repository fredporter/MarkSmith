---
title: USX pagination and columnisation — markdown reader standards
tags: [usx, pagination, columns, slides, teletext, frontmatter, prose]
personal: false
status: canonical
date: 2026-12-27
---

# USX pagination and columnisation

Fred, 2026-12-27. Formalises the pagination already implicit in the
markdown standards and readers, so one document paginates the same
way in Document mode, Slides mode, print and teletext. Related:
[USX reader modes](USX-READER-MODES.md),
[Presentation View & Story Form](UCORE-PROSE-PRESENTATION-STORY-FORM.md),
[USX prose surface](USX-PROSE-SURFACE.md), [USX layout](USX-LAYOUT.md).

Source is never rewritten. Every rule below is render-layer only;
the file stays portable markdown for other renderers.

## The breaks, in precedence order

| Author writes | Document mode | Slides mode | Print |
|---|---|---|---|
| `## Heading` (or `splitOn` level) | Section heading | **New slide**, heading is its index title | Heading |
| `---`, `***`, `___` on its own line | Section rule (`hr`) | **Explicit slide break** | **Page break** (`break-after: page`) |
| `###` and deeper | Sub-section | Stays inside the slide | Heading |
| Frontmatter fence `---` at file top | Metadata, never a break | Metadata, never a break | — |
| Break inside a fenced code block | Code | Code, never splits | Code |

Content before the first break is page/slide 1, titled by the
document title. A document with no breaks is exactly one page, so
the count is always accounted (`Slide X of Y`, `Y >= 1`, sidebar
index length equals `Y`).

This reconciles the two older rules: Story Form's "H2 starts a
panel" and Marp-style "`---` separates slides" are both honoured —
headings paginate implicitly, rules paginate explicitly — instead
of each reader picking one. `ignoreRules: always` (below) restores
the Story Form-only reading where rules are decoration.

## Frontmatter controls

Top-level or nested under `uCore:` / `panel:`; unknown fields are
ignored, invalid values fall back to the default, nothing is
rewritten (`parseReaderControls`, `frontend-vue/src/utils/readerSlides.ts`).

```yaml
---
view: document        # document | slides | presentation (default document)
splitOn: h2           # h1–h6 heading level that starts a slide
ignoreRules: auto     # always = --- is decoration, never paginates
columns: 1            # 1 | 2 | 3 text columns in Document mode
spread: single        # single | book (paired slides, below)
---
```

- `view: presentation` remains the authored Presentation View
  (Story Form spec): fixed viewport panels, overflow is an error.
  `view: slides` is the reader-side pagination of an ordinary
  document; the reader toolbar can switch either document between
  Document and Slides regardless of the declared default.
- `columns: 2|3` flows one article through balanced text columns
  (`.usx-prose--columns-*`, `--usx-page-gap` gutter, rule between,
  headings/code/tables never strand across a column break) and
  collapses to one column at or below 48rem. This is distinct from
  `.usx-prose-columns`, which lays out independent groups, and from
  page columns, which are shell structure around the prose measure.
  Slides mode is always one column: one slide, one measure.
- Typography follows the display rule throughout: standardised
  size, Inter/Merriweather reading faces, JetBrains Mono / Bedstead
  / Press Start 2P only where the surface names them.

## Book spread and teletext

`spread: book` pairs slides as a reading book — (1|2), (3|4), …
left to right, gutter `--usx-page-gap`, an odd last slide leaves
the right page blank, never re-centred. The toolbar count stays in
slides (`Slide X of Y`); the spread is a pairing of pages, not a
second pagination. Below 48rem the pair stacks in source order.

Teletext is the same spread at grid scale: classic 40×25 panels
side by side as a 2:1 book spread (81 columns with gutter, 29 rows
with nav), flipping left to right, clamped at the covers, odd page
blank right (`teletextSpread.ts`, mirroring uCode `spread.ts`).
Bedstead is the teletext face; page numbers are the index, and the
sidebar/index-only rule applies unchanged.

## Reader support

Implemented: `splitReaderSlides` (H2 + explicit breaks, fence-safe),
`parseReaderControls`, `bookSpread`, Document/Slides toolbar with
count, sidebar slide index, prose columns, book-spread rendering,
print page breaks — in Knowledge, uCode and Documentation readers
and the canonical `usx.css` prose contract, so published articles
paginate identically. Tests: `readerSlides.test.ts`,
`DocumentationSurface.test.ts`, `presentationView.test.ts`.
