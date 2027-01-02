---
name: clean-ops
lane: udos
owner: MarkSmith
version: 0.0.0
description: "Apply MarkSmith family clean-operations rules before and after host, install, or dependency work."
tier: deterministic
task: run-clean-ops
max_input: 4000
output: clean-ops-findings
escalate_on: venv-or-secret-violation
---

Canonicalised from Muse custom skill `clean_ops` on 2 January 2027.

# Clean ops

Fred's clean-operations rules for the MarkSmith family estate. Check
these before and after any host, install or dependency work; a
violation is a finding to fix or queue, never to work around silently.

## One venv per device — critical health metric

- Exactly one venv per device: canonical
  `~/Code/MarkSmith/backend/.venv` (Python 3.12). Family products run
  from it via PYTHONPATH/.pth. No per-repo venvs, ever.
- The canonical venv carries family CLI deps (Sonic: click, pyyaml,
  pydantic, rich) declared in `MarkSmith/backend/pyproject.toml`,
  locked in `uv.lock`. A family tool needing a package means
  `uv add` there — never sprout a venv to get it.
- Check: `PYTHONPATH=~/Code/SonicScrewdriver/cli
  ~/Code/MarkSmith/backend/.venv/bin/python -m sonic.cli host check
  --role <linux-host|apple-host|workstation> --json` — healthy is
  `venv_count: 1`, `venv_canonical_only: true`, `extra_venvs: []`,
  `redundant_venv_symlinks: []`.
  ARCHIVED*/ and Depot/ are excluded, reported separately.
- No alias `.venv` symlinks; reference the canonical path
  directly. Old-name aliases are renamed, not linked; broken
  aliases are removed. Venv-internal links (`bin/python`),
  `node_modules/.bin`, Depot and ARCHIVED are exempt. Removal
  receipts at
  `~/Code/.udos/runtime/one-venv-symlink-receipt-YYYYMMDD.json`.
- Retire extras recoverably: verify the product runs from canonical
  first, move to `~/.Trash/extra-venvs-YYYYMMDD/<host>-<repo>.venv`,
  re-run check + `/api/health`. Never permanent-delete.

## Depot for third-party

- Third-party/bundled code lives in `~/Code/Depot/`, never vendored
  into product repos. Binaries via apt/brew are pinned in
  `Depot/<name>/PIN.md`: version, source, sha256 where applicable,
  purpose, date. Same layout/manifest/hashes on every host.
- Anything set up by hand lands in the documented installation
  process: `sonic host plan|apply|check|story` + Setup Story.

## Secrets only in the Snackbar Secret Store

- Namespaces `snackbar/<product>/<service>/<key>`; user and workspace
  secrets separate, never shared across workspaces. No new auth
  files, no .env secret lines. Metadata only to agents, fail closed.
- Never ask Fred to paste a secret into chat or Terminal; entry goes
  through a Setup Story storing it directly.

## Lean runtime

- "A well documented, lean runtime, over an overdeveloped
  undocumented product." Map what exists first; things earn their
  keep; keep/merge/retire with sizes and a recommendation.
- Fred's code stays lean and 100% local; leverage macOS, Apple
  Intelligence, Muse and other proprietary platforms. Open,
  inspectable, text-editable config; avoid hidden folders.
- Docs live in repo, centrally indexed. Sync, never duplicate:
  goals/missions, spaces/workspaces, feeds, interests, contacts and
  tasks each have one home the other side mirrors.

## Setup is a Story

- Manual setup is a step-by-step Setup Story: tab "Setup", title
  "Setup Steps" with total count, one step per viewport, Step 1
  loaded on landing, setup happens in that page, exact entry each
  time, no "Step N:" prefix, live proof at the end.
- USX recipe for styling: no inline styling, audit gate, visual
  verification on the rendered surface before claiming done.

## Approvals and lanes

- Repository writes (issues, PRs, commits, merges, pushes) need
  Fred's approval each time; archiving/deleting a repo needs
  explicit per-repository approval. Same for trashing/deleting
  local files — recoverable Trash first. Never force-push.
- Keep lanes apart: User Workflow show ops, Engineering Dev Flow,
  Echo separate. Dev Tasks stay out of Muse goal/task lists.
- "Remove"/"retire" is scoped to the surface named; confirm before
  extending it elsewhere.

## Verify live before claiming done

- Check the system that owns the state before calling work blocked,
  missing, unconnected or asleep. Health checks and real responses,
  not claims; own errors plainly.
- Report per device by name: synced, unreachable or out of scope.
  Silence about a device reads as synced when it is not.
- Leave work uncommitted and say so when Fred's tap is still owed,
  with the full diff list ready for that tap.

## Available connectors

- Use `muse.connector_search` to find other connectors and `muse.skill_search` to find related skills.

- If nothing here fits, look on the web for a maintained API or MCP server and set it up with [Custom Connectors and MCPs](/opt/muse/skills/custom-connector-setup/SKILL.md), or build a custom connector.

## Alternatives for better results

- When a check cannot run on a host, say which one and what weaker
  check replaced it instead of skipping it silently.

- Queue a report-only clean-ops audit (venv count, Depot pins,
  secret namespaces, dirty trees) when fix batches are blocked.
