# One .venv — critical system health metric

Fred, 2026-12-24: **one venv per device is a critical system health
metric.** A host with more than one venv in ~/Code is unhealthy.

Canonical: ~/Code/MarkSmith/backend/.venv (Python 3.12). All family
products run from it via PYTHONPATH/.pth, no per-repo venvs. The
canonical venv carries family CLI deps (Sonic: click, pyyaml,
pydantic, rich) declared in MarkSmith/backend/pyproject.toml and
locked in uv.lock — if a family tool needs a package, add it there
with `uv add`, never sprout a per-repo venv to get it.

## Check

```
PYTHONPATH=~/Code/SonicScrewdriver/cli \
  ~/Code/MarkSmith/backend/.venv/bin/python -m sonic.cli \
  host check --role <linux-host|apple-host|workstation> --json
```

Healthy: `venv_count: 1`, `venv_canonical_only: true`,
`extra_venvs: []`. ARCHIVED*/ and Depot/ venvs are excluded from
the count and reported separately.

## Retire procedure

1. Verify the product runs from canonical (PYTHONPATH + health).
2. Move the extra venv to Trash with a dated name, never delete:
   `mv ~/Code/<repo>/.venv ~/.Trash/extra-venvs-YYYYMMDD/<host>-<repo>.venv`
3. Re-run host check: count exactly 1, health still ok.

Background python activities consolidate under launchd/systemd
agents using the one venv.
