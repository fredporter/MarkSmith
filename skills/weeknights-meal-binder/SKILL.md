---
name: weeknights-meal-binder
lane: udos
owner: MarkSmith
version: 0.0.0
description: "Plan weekly dinners from a local markdown recipe binder (sections, remembered star ratings, cook log) and aggregate a department-sorted grocery list."
tier: any
task: plan-dinners
max_input: 6000
output: meal-and-grocery-binder
escalate_on: missing-recipe-binder
---

# Weeknights meal binder

Recipe book + weekly meal planner as a local markdown binder,
Weeknights-style (Ross order #4, adopted 2026-12-27). Build, don't
adopt: no weeknights.org account, no recipe data on vendor servers —
Vault/binder is source of truth, assistant does the planning work.

## Binder shape

- One recipe binder (book); sections are folders or index headings
  (e.g. weeknight, slow, vegetarian, baking). One recipe = one
  markdown file from `templates/recipe.md`: frontmatter (title,
  section, serves, time, rating, last_cooked, tags), ingredients as
  `- qty unit item [department]`, method, notes.
- Ratings are remembered: after cooking, log date + stars (1–5) +
  one-line verdict in the recipe's cook log; update `rating` /
  `last_cooked` frontmatter. Favourites surface first when planning;
  low-rated recipes get suggested rarely and flagged.
- Photo/OCR intake: Fred sends a recipe photo or link; agent
  transcribes into the template, quantities normalised, department
  tagged per ingredient, source credited. Never invent quantities —
  mark unreadable ones `?` for Fred to confirm.

## Plan the week

- A week is a list of dinners in any order — no day slots
  (`templates/week.md`). Default 5 dinners; ask only if Fred's
  pattern that week is unclear. Balance: time, protein, repeats
  (not cooked in last 2 weeks unless rated 5), use-up ingredients.
- Present the list for a tap/word approval before writing the
  grocery list. Swaps are one-line edits to the week file.

## Grocery list

- Run `templates/grocery.py week.md recipes/` (stdlib only): it
  aggregates ingredient lines across the week's recipes, merges
  same item+unit, and prints a list sorted by department
  (produce, meat, dairy, pantry, frozen, other).
- Check pantry staples with Fred before finalising; export the list
  as markdown he can take shopping (or hand to the groceries skill
  for an online order — that skill owns ordering, this one planning).
- Printable packet on request: week list + each recipe on its own
  page, grocery list last. Markdown first; PDF only if asked.

## Available connectors

- Use `muse.connector_search` to find other connectors and `muse.skill_search` to find related skills.

- If nothing here fits, look on the web for a maintained API or MCP server and set it up with [Custom Connectors and MCPs](/opt/muse/skills/custom-connector-setup/SKILL.md), or build a custom connector.

## Alternatives for better results

- Hosted Weeknights trial only as a personal experiment, knowing
  data leaves the house; the binder stays canonical either way.
