# Clean / archive — Lane D — 2026-12-24

Fred approved 2026-12-24 20:13 Brisbane: "all 3, but clean and go, all
systems, archived old content". Archive, never delete. Every host has a
dated archive with a manifest (original path, archive path, reason, and
per-file sha256 in `MANIFEST.json`); restore is moving the archive path
back to the original path.

## Archives

- Dell-Mint `~/Archive/2026-12-24-lane-d/` — legacy `~/skills` (86
  entries, 391 files) and `~/.agents/skills/vault-manager`. The weekly
  `knowledge-research-agent` crontab line was repointed into the archive
  (original crontab preserved as `crontab.before.txt`).
- MacBook `~/Archive/2026-12-24-lane-d/` — `~/Code/.cline/skills` (8),
  `~/.cline/skills` (1), `~/Code/.udos/skills` (pycache remnants), 3
  docs-mirror maintainer skill duplicates and 6 runtime-preview skill
  duplicates. Toolchain/plugin `SKILL.md` copies under
  `Code/.udos/toolchains` were left untouched (Muse install lane);
  26 `SKILL.md` already under `Code/ARCHIVED` were verified and left.
- iMac `~/Archive/2026-12-24-lane-d/` — no legacy skill surface found;
  archive holds the pre-change `modules.toml` backup + manifest.

## vault-manager decision

Unregistered and archived, not registered. Its UnionFS/Vibe-secret
instructions contradict the SnackMachine Secret Store rule, and its function
is duplicated by the `vault_sync` builtin and the
`udos-document-organisation` repo skill. Registering stale secret
handling would be worse than archiving it recoverably.

## Developer gate for unsettled builtin skills

`backend/app/skills/registry.py` now developer-gates any builtin skill
whose catalogue risk is `destructive` or whose lifecycle is unsettled
(not `active`/`keep`: review/split/merge/move), plus the existing
developer lane. That is 26 unsettled skills (17 destructive), 28 gated in total with the two active developer-lane skills,
including `reset_database` and `spool_destroy`. User scope is denied at
the one run path (`run_skill_by_id`); developer scope may still run
them, with confirmation/authority checks unchanged. `list_skills`
projects `developer_gated` so surfaces can present the gate honestly.

## Module registry contradictions

- `modules.toml` on all three hosts now carries explicit per-device
  enablement for every applicable module (originals backed up in each
  host archive). Apple snacks are explicit `false` on dell-mint and
  never presented for Linux; Linux-only modules are explicit `false`
  on the Macs. The `ollama-addon` line was left to its owning lane.
- `SonicScrewdriver-current` (Dell checkout name) now resolves in
  `modules_api.list_modules`, so SonicScrewdriver is presented on
  dell-mint instead of silently dropping out of its own device list.
- SnackMachine on Dell was running outside its disabled systemd unit:
  the orphan process was the last running copy of the archived
  `uServer/services/snackmachine` (editable install pointing at a path
  that no longer exists; code recoverable under
  `~/Code/ARCHIVED-2026-12-24/uServer/`). The orphan was stopped and
  `snackmachine.service` left disabled, so no process runs outside a
  unit and nothing unrecoverable was lost. The current SnackMachine
  repo is the `snackmachine_ext` extension, not that service.
