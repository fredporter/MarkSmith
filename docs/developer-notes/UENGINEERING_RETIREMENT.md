# uEngineering retirement and wp-operations

Direction set 2026-12-16: uEngineering decoupled and retired; spawn-off is **wp-operations**, manual-only.

## Inventory (2026-12-16, local)

- `~/Code/uEngineering`: 66 top-level entries, large Python orchestration surface (engineering.py ~323KB, executor/sessions/board/planning/rounds/provider routes, extensive tests). Local-only repo (not on GitHub).
- `~/Code/wp-operations`: already exists — ACCESS.md, AGENTS.md, README, docs/, framework/, plugins/, sites/, skills/, image-library/, ARCHIVE/.

## Disposition

- Orchestration, planning, rounds, provider routing, model recipes/rankings: **retired** — Muse layer (agents/skills/feeds/goals) + MarkSmith missions replace them.
- Copilot MCP installer (`copilot_mcp.py`, doctor): fold into MarkSmith MCP setup docs; no separate installer product.
- Executor receipts/approvals/checkpoint patterns: keep as **specs** in MarkSmith governance, not as a running engine.
- wp-operations: **manual-only WordPress dev product. No auto-advance.** Every site change is operator-initiated, reviewed, receipted. Muse assists on request; scheduled jobs never mutate WordPress.
- Secrets: wp-operations credential files stay local, never in repos/vaults; move to Secure Vault/Keychain references.

## Sequence

1. This spec. 2. Freeze uEngineering (no new features); move local checkout to `~/Code/ARCHIVED/uEngineering` after Fred confirms no live sessions. 3. wp-operations AGENTS.md updated with manual-only rule. 4. MarkSmith docs absorb MCP installer + governance patterns.
