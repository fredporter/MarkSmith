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
- All secrets in Snackbar Secret Store, referenced as
  `snackbar://<product>/<service>/<key>`. Never values in files, env
  files, chat, logs or commits. Missing secret = Setup Story step.

## Repo rules
- Work on `main`, one checkout, no worktrees for small fixes.
- Repository writes need Fred's approval each time; archiving/deleting a
  repo needs explicit per-repo approval. Never force-push.
- One venv per device: canonical `MarkSmith/backend/.venv`; family via
  PYTHONPATH. Needing a package = `uv add` there, never a new venv.
- Frontend: USX Recipe, no inline styling, audit gate + visual proof.
- Fun commit messages: a wink plus searchable, honest facts.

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

## Home network
- Tailscale is the private path between machines. Read live status from
  `GET /api/system/space/tailscale` or the Tailscale CLI. On this Mac the
  CLI may live inside `/Applications/Tailscale.app`.
- Use the names the tailnet actually reports: `wonderland`,
  `agentdigital`, and `everland`. `forge` is the legacy name for the
  Dell. Do not assume `dell-mint`, `cmmint`, or `imac` resolve.
- Read credentials from the Snackbar Secret Store by `snackbar://` name.
  List presence only. A missing secret is a Setup Story step.
- Vaults: `~/Documents/Vault`, `~/Documents/Shared`, and `~/Public`.
  Global knowledge stays Wizard-owned.

## Schedules
- Each device schedule is a uCode text block. See `docs/SCHEDULE_BLOCKS.md`
  and `skills/schedule-blocks/SKILL.md`.
- wonderland and agentdigital MarkSmith installs are independent.
  everland is the optional always-on hub. Without everland there is no
  home network. The Macs do not read each other's Cronova schedules.

## Verify
- Live proof before claiming done: health endpoint, tests, screenshot
  for UI. Own errors plainly. Check the system that owns the state.
