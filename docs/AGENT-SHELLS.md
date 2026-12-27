# Agent shells — MarkSmith driven by other agents

Universal system, verified 2026-12-25, Cursor + skills registry +
ecosystem map added 2026-12-27. Registry: `config/agent-shells.toml`
· API: `GET /api/agent-shells` (+`/skills`, `/ecosystem`,
`/instructions`, `POST /generate` confirm-gated) · Generator:
`python3 scripts/generate_agent_shells.py [--check]` · Panel: System
→ Advanced (Developer Mode) Agent connections, also Sonic surface.

## Verdicts (brief corrected)
- **Muse Code** primary executor (existing). **Codex** batch/BYOK —
  OpenRouter + DeepSeek verified. **Gemini** research shell — consumer
  free tier ended 2026-06-18, paid only, no OpenRouter/DeepSeek.
  **Grok** daily alternative — reads AGENTS/CLAUDE/MCP, BYOK unverified.
  **wizolt** BYOK (DeepSeek documented) but tiny, **no sandbox**.
  **Claude Code** design reference, proprietary. **Cursor** IDE shell, generated `.mdc` rule + `.cursor/skills`. **Copilot CLI** backup,
  AI-credit billing, BYOK env verified.
- **Mivia**: watchlist — repo 404, install/MCP/OpenRouter unverifiable;
  `pip install mivia` is a different product.
- **Gary**: excluded — hosted marketing SaaS, no CLI/MCP/skills shell.

## One source of truth
`docs/agent-shells/UNIVERSAL.md` generates `AGENTS.md`, `GEMINI.md`,
`CLAUDE.md`, `.cursor/rules/universal.mdc` (alwaysApply frontmatter)
and `.github/muse-instructions.md` (same body). Canonical skills
`skills/<name>/SKILL.md` are symlinked by the generator into
`.agents/skills` (Codex/Gemini/Grok/Cursor/Copilot), `.claude/skills`
(Claude Code, which reads nothing else), `.cursor/skills`,
`.grok/skills` and `.gemini/skills`; wizolt/Muse read canonical
`skills/` directly. Never forked copies; `--check` proves no drift.
Ecosystem map (lanes/hosts/repos/products) lives in the registry and
renders to `docs/ECOSYSTEM-MAP.md`.
Agents read `skills/ecosystem/SKILL.md` before inventing Tailscale, MCP,
vault, or home-network steps.

## MCP per shell
Gateway `marksmith` stdio `node backend/app/mcp/udos_mcp/build/index.js`,
`UCORE_URL=http://127.0.0.1:8484`; HTTP tailnet-only, token
`snackbar://marksmith/mcp/token`. Generated configs:
`GET /api/agent-shells/{id}/mcp-config`. Secrets only as
`snackbar://` references; keys enter via Setup Stories.

## Install plan (Depot-pinned, user-local, no sudo)
Pins: `~/Code/Depot/agent-shells/PIN.md`. npm `--prefix ~/.local` for
gemini/codex/grok/claude/copilot; `uv tool install wizolt`.
Proven on Dell 2026-12-25: gemini 0.74.1, codex-cli 0.180.0,
grok 1.0.116, wizolt 0.85.2 (no keys/spend; auth via stories).
Sonic host plan/check carries the same registry for new hosts.
