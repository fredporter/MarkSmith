---
title: How Editions Work
summary: Frontmatter, slugs, and where enquiries land.
date: 2026-12-26
---

# How Editions Work

An edition is one markdown file with a little frontmatter:

- `title` — shown in the index and the page title
- `summary` — one line for the index card and the markdown index
- `date` — newest editions list first

The file name is the slug: this page is `how-editions-work.md`, served
at `/editions/how-editions-work`.

## Enquiries

The enquiry form needs no JavaScript. Submitting it writes **one
markdown file** to a local inbox folder — no database in the pilot.
Agents can send the same enquiry through the `post_enquiry` MCP tool,
and it lands in the same inbox, marked `source: mcp`.

## Styling

Pages ship the canonical `usx.css` — USX tokens over the Depot-pinned
uico base — plus a small token-only companion stylesheet. No inline
styling, no client runtime, no hydration.
