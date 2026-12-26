# Copyable recipes

Named recipes that had no recipe-gallery renderer now have a copyable
recipe here. A new page copies the markdown and the JSON fixture. Live
owner surfaces stay the working feature until a later alignment pass
mounts a gallery renderer.

| Recipe | Copy | Fixture | Live owner |
| --- | --- | --- | --- |
| `prose-document` | [prose-document.md](prose-document.md) | [prose-document.json](prose-document.json) | Knowledge / Documentation reader (`DocumentRenderer`, `DocumentArticle`) |
| `story-form` | [story-form.md](story-form.md) | [story-form.json](story-form.json) | Setup `StoryWizard`; Presentation View spec |
| `settings-form` | [settings-form.md](settings-form.md) | [settings-form.json](settings-form.json) | System preferences |
| `alerts-suite` | [alerts-suite.md](alerts-suite.md) | [alerts-suite.json](alerts-suite.json) | Workflow Queue curtain and shared toasts |
| `teletext-mode7` | [teletext-mode7.md](teletext-mode7.md) | [teletext-mode7.json](teletext-mode7.json) | `/ucode?tab=teletext` |
| `terminal-ansi` | [terminal-ansi.md](terminal-ansi.md) | [terminal-ansi.json](terminal-ansi.json) | `/ucode?tab=terminal` |

Rules those copies follow:

- [USX Prose Surface](../../../docs/USX-PROSE-SURFACE.md)
- [Click-flow](../../../docs/USX-CLICK-FLOW.md)
- [Display rule](../../../docs/USX-DISPLAY-RULE.md)
- [Presentation View and Story Form](../../../docs/UCORE-PROSE-PRESENTATION-STORY-FORM.md)
- [Gridcore page rule](../../../docs/GRIDCORE-PAGE-RULE.md)

Manifest: [`../manifest.json`](../manifest.json). Declarations:
[`../recipes.ts`](../recipes.ts).
