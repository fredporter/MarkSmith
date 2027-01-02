# Skills — MarkSmith canonical home

This directory is the canonical home for MarkSmith (uCore) skills after
the 2 January 2027 triage. Sync, never duplicate. Snackbar owns library
distribution. Other products own their own `skills/` folders.

## Ownership

| Skills | Canonical repo |
|---|---|
| ecosystem, owning-system-diagnosis, plought-decision, setup-story, udos-document-organisation, marksmith-documentation-index, weeknights-meal-binder, knowledge-curation, retire-or-keep-audit, repo-rename-sweep, usx-recipe, usx-typography-audit, ui-surface-markup-audit | MarkSmith `skills/` (this directory) |
| apple-snacks, snackbar-launchd-recovery | Snackbar `skills/` |
| betterbird, linux-systemd-recovery, home-ssh, google-lane, schedule-blocks | SonicScrewdriver `skills/` |
| gridcore-page, gridcore-recipe, teletext-graphics, teletext-page | uCode `skills/` |
| agent-digital-hub, show-spend-sales-forecast, marksmith-flows, wordpress-php, wp-operations | wp-operations `skills/` |
| late-shift-rotation, uflow-handoff, muse-code-everyday | MarkSmith `skills/_archived/` (archived, not deleted) |

`clean-ops`, `space-reclaim-dedupe`, and `bootable-media-proof` are still
waiting on canonical files.

## Install

Load the MarkSmith list from `config/product-roles.toml`. Full library
sync is Snackbar. Installed copies are mirrors; edit the canonical repo.

Skill directory names are kebab-case. Each `SKILL.md` carries `name`,
`lane`, `owner`, `version`, `description`, and model fields `tier`,
`task`, `max_input`, `output`, `escalate_on`.

## Every shell

`python3 scripts/generate_agent_shells.py` symlinks these canonical
skills into `.agents/skills`, `.claude/skills`, `.cursor/skills`,
`.grok/skills`, `.gemini/skills` and regenerates instruction files.
