> Canonical runbook is in uDocs; this local copy reflects only the active implementation.

# uCore MCP Setup

uCore exposes one self-hosted MCP stdio server. External developer
clients may connect to it, but their configuration is not part of uCore.

## Canonical MCP Server

- Server id: udos-mcp
- Source: backend/app/mcp/udos_mcp
- Command: node backend/app/mcp/udos_mcp/build/index.js
- Env: UCORE_URL=http://127.0.0.1:8484

The gateway advertises bounded read-only tools for system health, Developer
repositories and operations, workflow tasks, knowledge search, GridSmith, and
uSocial inventory.

## Start Sequence

```bash
cd /Users/fredbook/Code/uCore
pnpm run dev:backend
cd /Users/fredbook/Code/uCore/backend/app/mcp/udos_mcp && npm ci
```

## Diagnostics

```bash
cd /Users/fredbook/Code/uCore/backend/app/mcp/udos_mcp
npm test
```

Copilot CLI uses the same gateway through its user-owned MCP configuration.
uEngineering owns the installer and preflight:

```bash
cd /Users/fredbook/Code/uEngineering
python3 engineering.py copilot-mcp-status
python3 engineering.py copilot-mcp-install --pin
```

The installer replaces the retired `~/.continue/mcp-udos.py` entry while
preserving unrelated MCP servers. Pinning remains Plan-only: Copilot receives
read-only tools and an unchanged write/shell denial, and cannot become an Act
writer. A missing gateway, stale config, incomplete catalogue or unavailable
uCore backend fails admission before a session is inserted.

Expected checks:

- the official MCP client initializes the compiled stdio server
- the exact read-only tool catalogue is advertised
- calls reach the expected owned API routes
- invalid input is rejected by the SDK schema
