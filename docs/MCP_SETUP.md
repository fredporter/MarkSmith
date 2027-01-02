> Canonical runbook is in uDocs; this local copy reflects only the active implementation.

# MarkSmith MCP, VS Code, and Cursor Setup

MarkSmith owns the local MCP gateway and Copilot model providers. The gateway
is read-only; it exposes workflow, binder, knowledge, instruction, and bounded
system/developer inventory APIs.

## VS Code MCP Server

- Server id: marksmith
- Source: backend/app/mcp/udos_mcp
- Command: node backend/app/mcp/udos_mcp/build/index.js
- Env: UCORE_URL=http://127.0.0.1:8484

The tracked `.vscode/mcp.json` starts this server from the MarkSmith workspace.
Cursor and Grok Build read the same gateway from `.cursor/mcp.json`
(`mcpServers.marksmith`, stdio). Self-hosted Cursor workers on this Mac also
read `~/.cursor/mcp.json`. The local API must be running at `127.0.0.1:8484`.
Available workflow tools include task listing/context, binder listing/reading,
knowledge search, and active agent instructions (`AGENTS.md`).

Before first use after cloning, install the gateway dependencies and compile
the ignored build output:

```bash
cd ~/Code/MarkSmith/backend/app/mcp/udos_mcp
npm ci
npm run build
```

## Copilot Models

```bash
cd ~/Code/MarkSmith/vscode-provider
npm run package
```

The `udos.ucore-models` extension is packaged as a 1.0 prerelease and connects
Copilot Chat to OpenRouter, DeepSeek, and Gemini. OpenRouter free models are
listed from its live catalog; the `openrouter/free` route is explicitly free.
Direct DeepSeek and Gemini models use their provider catalogs. API credentials
are read only from the SnackMachine Secret Store; do not put keys in VS Code
settings, workspace files, environment files, or chat.

Direct Gemini requires `GEMINI_API_KEY` (or `GOOGLE_API_KEY`) in the MarkSmith
SnackMachine Secret Store. Gemini through OpenRouter uses the OpenRouter key and
does not require a separate Gemini key. Add the direct key through the
Copilot models Setup Step in **System → Setup**; the Secrets tab remains
metadata-only and never displays values.

## Diagnostics

```bash
cd ~/Code/MarkSmith/backend/app/mcp/udos_mcp
npm ci
npm test

cd ~/Code/MarkSmith/vscode-provider
python3 -m unittest -v
```

Expected checks:

- the official MCP client initializes the compiled stdio server
- the exact read-only tool catalogue is advertised
- calls reach the expected owned API routes
- invalid input is rejected by the SDK schema
- model catalogs and completions use the provider selected in Copilot
- missing credentials or API failures are reported without logging key values
