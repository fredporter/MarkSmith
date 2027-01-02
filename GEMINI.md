<!-- GENERATED from docs/agent-shells/UNIVERSAL.md by scripts/generate_agent_shells.py — edit the source, regenerate. -->
# MarkSmith — Universal agent contract

One contract, every shell: Muse Code, Codex, Gemini, Grok, wizolt,
Claude Code, Copilot, Cursor. Registry: `config/agent-shells.toml`.
Guide: `docs/AGENT-SHELLS.md`. Ecosystem map: `docs/ECOSYSTEM-MAP.md`
(lanes/hosts/repos/products, generated from the registry).
Regenerate every shell file + install skills:
`python3 scripts/generate_agent_shells.py` (`--check` for drift).

## Lanes
- User Workflow (shows/email) and Engineering Dev Flow (MarkSmith family)
  stay separate. Echo/Barrel Well separate again.
- Coding agents: advanced development/backend + building the skillset.
  User functions: Skills + low-power agents.

## Vault / Binder boundaries
- Vault is source of truth for binder markdown; mirrors in Binder/<slug>/.
- Read: Vault, Binder, Shared. Write: only the binder/workspace the task
  names. Never merge FST and Baby Shark audiences.
- No media/PDFs/binaries into Vault or git. Originals by UID reference.
- Personal contact details stay in material addressed to Fred.

## Secrets
- All secrets in SnackMachine Secret Store, referenced as
  `snackbar://<product>/<service>/<key>`. Never values in files, env
  files, chat, logs or commits. Missing secret = Setup Story step.

## Repo rules
- Primary checkouts sit on `main`, clean — for running the software and
  approved merges, not agent editing. See Guardrails below.
- Repository writes need Fred's approval each time; archiving/deleting a
  repo needs explicit per-repo approval. Never force-push.
- One venv per device: canonical `MarkSmith/backend/.venv`; family via
  PYTHONPATH. Needing a package = `uv add` there, never a new venv.
- Frontend: USX Recipe, no inline styling, audit gate + visual proof.
- Fun commit messages: a wink plus searchable, honest facts.

<!-- guardrails:v1 — canonical text in SonicScrewdriver docs/GUARDRAILS.md; keep in sync -->
## Guardrails — protected main, agent sandboxes (Fred, 2026-12-27)

These rules bind every shell: Cursor, Codex, Gemini, Grok, Claude Code,
Copilot, wizolt, Muse Code and any other agent. Hooks in `.githooks/`
enforce the mechanical parts; the rest is on you. Full text:
`SonicScrewdriver/docs/GUARDRAILS.md`. Live status:
`sonic host guardrails check`.

- **Never commit or push directly to `main`.** Work in a sandbox worktree:
  `sonic host guardrails sandbox <repo> <shell> <slug>` creates
  `~/Code/.sandboxes/<repo>/<shell>-<slug>` on branch
  `agent/<shell>/<slug>` from current main. One task, one sandbox, one
  branch. Report the branch + test proof; Fred (or Agent Digital with
  Fred's approval) merges to main from the primary checkout.
- **Landing on main** needs Fred's explicit approval for that merge, then
  `MARKSMITH_APPROVED_MAIN=1` and an `Approved-by: Fred` commit trailer.
  Never forge the trailer or the env var; every bypass is logged to
  `~/Code/.guardrail-log.jsonl`. Standing exception: authorised late-shift
  batches in `global-knowledge`/`uCode` only, with
  `MARKSMITH_LATE_SHIFT=1` and a `Late-shift: authorised` trailer.
- **Never rebase `main`** (or rebase onto it), never force-push, never
  amend/rewrite a commit you did not author in this session, never
  `--no-verify` to dodge a hook. Fix the cause in the sandbox.
- **Never touch SSH keys**: do not generate, delete, rename, re-register or
  edit `~/.ssh`, `authorized_keys`, GitHub keys or SSH config. Key work is
  Fred's, via the Setup Story. Same for Tailscale identity and signing keys.
- **No Setup Story bloat**: stories stay lean — one internally-scrolling
  slide panel per step, outputs inside panels, no new step/screen/field
  without Fred's approval. Prefer deleting story surface over adding it.
- **Destructive = approval first**: deleting/trashing files, dropping
  branches/worktrees, `git reset --hard`, `git clean`, schema/data
  migrations, repo archive/delete, production deploys and anything
  irreversible need Fred's explicit approval naming the target.
- **Backup before risky ops**: before merges, migrations, mass edits,
  renames or cleanups run `sonic host guardrails backup <repo>` (bundle +
  diff + status snapshot under `~/Code/.guardrail-backups/`) and state the
  restore path in your report.
- **Secrets**: SnackMachine Secret Store only, referenced as
  `snackbar://<product>/<service>/<key>`. Never values in files, env files,
  chat, logs or commits. Missing secret = Setup Story step, not a workaround.
- **Verify before claiming done**: fast tests run in pre-commit; run the
  repo's full suite + live proof (health endpoint, rendered UI screenshot
  for frontend) before asking for a merge. USX Recipe for frontend: no
  inline styling, audit gate + visual proof.
- **Leave main checkouts clean**: primary checkouts sit on `main`, clean.
  If you find one dirty or on another branch, stop and report — do not
  stash, reset or "tidy" someone else's work.
<!-- /guardrails:v1 -->

## Skills routing
- Canonical skills live in `skills/<name>/SKILL.md` (registry:
  `GET /api/agent-shells/skills`). The generator symlinks them into
  `.agents/skills/`, `.claude/skills/`, `.cursor/skills/`,
  `.grok/skills/` and `.gemini/skills/` — one source, never copies.
  Cursor rules: generated `.cursor/rules/universal.mdc` (alwaysApply).
- Read `skills/ecosystem/SKILL.md` before work that touches Tailscale,
  MCP, vaults, or the home network.
- Check for a skill before improvising a workflow. If none matches, say
  so and use the owning doc or a live check. Do not invent hostnames,
  paths, tokens, or peer roles.

## MCP
- MarkSmith MCP gateway `marksmith`: stdio
  `node backend/app/mcp/udos_mcp/build/index.js`,
  env `UCORE_URL=http://127.0.0.1:8484`; HTTP tailnet-only with token
  `snackbar://marksmith/mcp/token`. Read-only tools by default.
- Cursor reads `.cursor/mcp.json`. The local API must be running.

## Route-as-MCP
- One route, three faces: HTML for people, Markdown for agents
  (Accept: text/markdown), MCP tool per described route. Standard:
  docs/ROUTE-AS-MCP.md; live index GET /api/route-descriptors,
  MCP bridge GET /api/route-descriptors/mcp-tools.
- New route = handler + one descriptor in
  backend/app/api/route_descriptors.py (id, method, path, summary,
  inputs schema, faces, auth scope, lane, write policy). MCP face is
  read-only; write routes are propose or write-on-tap with no MCP
  tool. Descriptors are metadata only, never secret values.

## Home network
- Tailscale is the private path between machines. Read live status from
  `GET /api/system/space/tailscale` or the Tailscale CLI. On this Mac the
  CLI may live inside `/Applications/Tailscale.app`.
- Use the names the tailnet actually reports: `wonderland`,
  `agentdigital`, and `everland`. `forge` is the legacy name for the
  Dell. Do not assume `dell-mint`, `cmmint`, or `imac` resolve.
- Read credentials from the SnackMachine Secret Store by `snackbar://` name.
  List presence only. A missing secret is a Setup Story step.
- Vaults: `~/Documents/Vault`, `~/Documents/Shared`, and `~/Public`.
  Global knowledge stays Wizard-owned.

## Schedules
- Each device schedule is a uCode text block. See `docs/SCHEDULE_BLOCKS.md`
  and SonicScrewdriver `skills/schedule-blocks/SKILL.md`.
- wonderland and agentdigital MarkSmith installs are independent.
  everland is the optional always-on hub. Without everland there is no
  home network. The Macs do not read each other's Cronova schedules.

## Verify
- Live proof before claiming done: health endpoint, tests, screenshot
  for UI. Own errors plainly. Check the system that owns the state.
