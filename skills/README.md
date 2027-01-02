# Skills — canonical home

This directory is the **canonical home** for the MarkSmith-family Muse
Code skills. Sync, never duplicate: every other copy is a mirror of what is
here (or of the owning repo named below), never a second source of truth.

## Ownership

| Skills | Canonical repo |
|---|---|
| knowledge-curation, muse-code-everyday, udos-documentation-index, udos-document-organisation, uflow-handoff, usx-recipe, usx-typography-audit, gridcore-page | MarkSmith `skills/` (this directory) |
| late-shift-rotation, marksmith-flows, owning-system-diagnosis, popcorn-launchd-recovery, repo-rename-sweep, retire-or-keep-audit, setup-story, show-spend-sales-forecast, ui-surface-markup-audit | MarkSmith `skills/` (this directory) — canonical since 2026-12-24; the Agent Digital copies under `~/workspace/custom-skills/` (snake_case dirs) are mirrors. Edit here, then sync the mirror. |
| google-lane, betterbird, feedmachine-hub, linux-systemd-recovery | MarkSmith for Linux Server |
| ecosystem, setup-story, owning-system-diagnosis, late-shift-rotation, schedule-blocks, marksmith-flows, home-ssh | MarkSmith shared kernel |
| apple-snacks | MarkSmith for Mac |
| gridcore-recipe, teletext-graphics, teletext-page | uCode `skills/` (page content). Host page rule: MarkSmith `gridcore-page`. |
| wordpress-php, wp-operations | wp-operations `skills/` |
| plought-decision, weeknights-meal-binder | MarkSmith `skills/` (this directory) — Ross adoption 2026-12-27, Approved-by: Fred; Agent Digital copies under `~/workspace/custom-skills/` (snake_case dirs) are mirrors. Edit here, then sync the mirror. |

## Install

SonicScrewdriver owns installation: `sonic host apply` validates, installs
(user scope) and enables the skills for this host's product role from
`config/product-roles.toml` into `~/.config/muse/skills/`, and
`sonic host check` proves each one present + activation `on`. Installed
copies are mirrors; never edit them in place — edit the canonical repo,
commit, pull, re-apply. New-page check:
`python3 skills/usx-recipe/scripts/check_page_skills.py`.

Skill directory names are kebab-case and each `SKILL.md` carries `name` +
`description` frontmatter (Muse Code `muse skills validate` must pass).

## Every shell

`python3 scripts/generate_agent_shells.py` symlinks these canonical
skills into `.agents/skills`, `.claude/skills`, `.cursor/skills`,
`.grok/skills`, `.gemini/skills` and regenerates all instruction
files incl. Cursor `.cursor/rules/universal.mdc`. Registry + install
proof: `GET /api/agent-shells/skills`; drift: generator `--check`.
