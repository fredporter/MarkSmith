# One .venv — critical system health metric

Fred, 2026-12-24: **one venv per device is a critical system health
metric.** A host with more than one venv in ~/Code is unhealthy.

Canonical: ~/Code/MarkSmith/backend/.venv (Python 3.12). All family
products run from it via PYTHONPATH/.pth, no per-repo venvs. The
canonical venv carries family CLI deps (Sonic: click, pyyaml,
pydantic, rich) declared in MarkSmith/backend/pyproject.toml and
locked in uv.lock — if a family tool needs a package, add it there
with `uv add` in `MarkSmith/backend/` (e.g. `cd ~/Code/MarkSmith/backend && uv add <package>`), never sprout a per-repo venv to get it. There are no alias symlinks to the canonical venv either (see Symlink rule).

## Check

```
PYTHONPATH=~/Code/SonicScrewdriver/cli \
  ~/Code/MarkSmith/backend/.venv/bin/python -m sonic.cli \
  host check --role <linux-host|apple-host|workstation> --json
```

Healthy: `venv_count: 1`, `venv_canonical_only: true`,
`extra_venvs: []`, `redundant_venv_symlinks: []`. ARCHIVED*/ and
Depot/ venvs are excluded from the count and reported separately.

## Symlink rule

No alias symlinks to the venv. A `.venv` (or `venv`) symlink in
another repo pointing at the canonical venv is redundant — reference
`~/Code/MarkSmith/backend/.venv/bin/python` directly in units,
scripts and PYTHONPATH instead. Same for old-name aliases
(`uCore` -> MarkSmith and friends): rename the reference, do not
keep a link alive. Broken alias symlinks under ~/Code are removed.

Exempt: symlinks inside the canonical venv itself
(`.venv/bin/python` -> the base interpreter and friends are how a
venv works), `node_modules/.bin`, Depot and ARCHIVED*/.

Audit: `sonic host check` reports `redundant_venv_symlinks`
(path -> target) for every `.venv`/`venv` symlink in the family
tree; healthy is `[]`. Removal receipts (path + target, so a link
can be recreated) live at
`~/Code/.udos/runtime/one-venv-symlink-receipt-YYYYMMDD.json`.

## Retire procedure

1. Verify the product runs from canonical (PYTHONPATH + health).
2. Move the extra venv to Trash with a dated name, never delete:
   `mv ~/Code/<repo>/.venv ~/.Trash/extra-venvs-YYYYMMDD/<host>-<repo>.venv`
3. Re-run host check: count exactly 1, health still ok.

Background python activities consolidate under launchd/systemd
agents using the one venv.
