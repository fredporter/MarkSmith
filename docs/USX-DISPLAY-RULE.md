---
title: USX display rule
tags: [usx, display, typography, fonts]
personal: false
status: canonical
date: 2026-12-26
---

# USX display rule

This is the display rule for new pages. Skills point here. Hub Device
Settings and Setup now carry font and icon plus/minus, and Prose code
can use JetBrains Mono, Press Start 2P, or Bedstead.

Related:

- [USX Prose Surface](USX-PROSE-SURFACE.md)
- [Gridcore page rule](GRIDCORE-PAGE-RULE.md)
- [Typography audit skill](../skills/usx-typography-audit/SKILL.md)

## Rule, as given

- Font size across viewports and devices is **standardised**.
- User display settings still allow **font and icon size plus and minus**.
- The user can still choose system or reading font: **Inter**,
  **Merriweather**, **JetBrains Mono**.
- **Press Start 2P** and **Bedstead** are the Gridcore faces.
- Those faces may also be used for **code in Prose**: JetBrains Mono,
  Press Start 2P, and Bedstead.
- The **light and dark switcher stays**, including Light, Dark, and System.

Bedstead is the teletext face (SAA5050). Press Start 2P is the terminal
face. The teletext face name is Bedstead.

## How a new page applies it

1. Use one standardised default type size. Laptop, desktop, and smart TV
   share that default. Do not invent a second hub type scale per display
   size.
2. User plus/minus sits on top of that default for font size and for icon
   size.
3. Interface and reading faces come from Inter, Merriweather, and
   JetBrains Mono, through `--usx-font-family-*` tokens.
4. Editor prose follows `--usx-font-family-ui`. Standalone readers keep
   `--usx-font-family-reading`.
5. Prose code uses JetBrains Mono by default, and may use Press Start 2P
   or Bedstead when the page names a Gridcore code face.
6. Gridcore Mode 1 text stays Press Start 2P. Mode 7 text stays Bedstead.
   Inter, Merriweather, and JetBrains Mono stay on Prose chrome.
7. Keep the light/dark switcher. Light and dark both stay legible through
   semantic tokens. System remains a scheme choice.

## Copy targets for settings chrome

Device Settings offer Light / Dark / System, interface font, reading
font, text size plus/minus, icon size plus/minus, and the Prose code
face. A new page reads the shared preference; it does not invent a
local font or size control.
