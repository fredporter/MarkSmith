# Copyable recipe: story-form

Story Form document plus Presentation View. Full spec:
`docs/UCORE-PROSE-PRESENTATION-STORY-FORM.md`. Click-flow advance keys:
`docs/USX-CLICK-FLOW.md`.

Fixture: `story-form.json`. Live Setup owner: `StoryWizard`. Markdown
Story Form is the copy below. Setup wizard steps stay Typeform UX for
setup; a Markdown reading page copies this file.

## Markdown to copy

```markdown
---
uCore:
  view: presentation
  input: story-form
  panel:
    splitOn: h2
    ignoreRules: auto
    overflow: error
  nav:
    style: typeform
    showProgress: true
    allowBack: true
---

# Opening

Panel 0 is everything before the first H2.

## First panel

H2 starts this panel.

### Sub-point

H3 stays inside the panel.

## Second panel

Advance with Enter, Space, arrow, or tap. Back when allowed.
Progress reads `3 / 12`. No vertical scroll.
```

## Rules this copy carries

- Continuous Markdown. H2 starts a panel. H3 stays in the panel.
- Source thematic breaks are never rewritten.
- Slide wrappers are stripped from output only.
- Overflow default is error.
- Fallback ladder: native → headingDivider → render-layer synthesis →
  document warning `Presentation View unsupported; rendered as document.`
