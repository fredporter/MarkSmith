# Copyable recipe: teletext-mode7

Mode 7 teletext page. Follow `docs/GRIDCORE-PAGE-RULE.md`.

Fixture: `teletext-mode7.json`. Live owner: `/ucode?tab=teletext`.

## What to copy

- Mode 7. Tall text cell 12×20. Face: Bedstead.
- Traditional page: 40 columns × 25 rows.
- Smart-TV fill: two traditional pages side by side.
- Toolbars above and below the panels, filling leftover space.
- Markdown library pages wrap to the column (38 body columns on a
  classic page).
- Graphic blocks, sprites, glyphs, and layers are the same objects as
  Mode 1. Only the text cell changes.

## Page sketch

```
[ toolbar above — fills leftover TV space ]
[ 40×25 Bedstead page ] [ gutter ] [ 40×25 companion page ]
[ toolbar below — fills leftover TV space ]
```

Library open path: index, then library list, then column document page.
Fastext and page numbers stay on the page. Click-flow still moves
catalogue, then document, then edit.

Root: `.gridcore-surface`. Tokens: `--gridcore-*`. Host chrome: USX
Recipe. No inline styles.
