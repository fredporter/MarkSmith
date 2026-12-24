# Skills — canonical home

This directory is the **canonical home** for the MarkSmith-family Muse
Code skills. Sync, never duplicate: every other copy is a mirror of what is
here (or of the owning repo named below), never a second source of truth.

## Ownership

| Skills | Canonical repo |
|---|---|
| knowledge-curation, muse-code-everyday, udos-documentation-index, udos-document-organisation, uflow-handoff, usx-recipe, usx-typography-audit | MarkSmith `skills/` (this directory) |
| late-shift-rotation, marksmith-flows, owning-system-diagnosis, popcorn-launchd-recovery, repo-rename-sweep, retire-or-keep-audit, setup-story, show-spend-sales-forecast, ui-surface-markup-audit | MarkSmith `skills/` (this directory) — canonical since 2026-12-24; the Agent Digital copies under `~/workspace/custom-skills/` (snake_case dirs) are mirrors. Edit here, then sync the mirror. |
| gridcore-recipe, teletext-graphics, teletext-page | uCode `skills/` |
| wordpress-php, wp-operations | wp-operations `skills/` |

## Install

SonicScrewdriver owns installation: `sonic host apply` validates, installs
(user scope) and enables all 21 skills from their owning repos into
`~/.config/muse/skills/` on each host, and `sonic host check` proves each
one present + activation `on`. Installed copies are mirrors; never edit them
in place — edit the canonical repo, commit, pull, re-apply.

Skill directory names are kebab-case and each `SKILL.md` carries `name` +
`description` frontmatter (Muse Code `muse skills validate` must pass).
