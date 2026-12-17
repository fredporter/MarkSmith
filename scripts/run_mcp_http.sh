#!/bin/bash
export MCP_TOKEN=$(cat ~/Code/.udos/runtime/mcp-token)
export MCP_SCOPES=system.,snackbar.,knowledge.,flow.
export PATH=/opt/homebrew/bin:$PATH
exec node ~/Code/MarkSmith/backend/app/mcp/udos_mcp/build/http.js
