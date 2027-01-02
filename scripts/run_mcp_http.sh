#!/bin/bash
# MCP token from SnackMachine Secret Store; b64 file values decoded.
# The value stays in this process. It is never echoed.
if [ "$(uname -s)" = "Darwin" ]; then
  RAW=$(security find-generic-password -a marksmith -s snackbar/marksmith/mcp/token -w)
else
  RAW=$(PYTHONPATH="${PYTHONPATH:+$PYTHONPATH:}$HOME/Code/Snackbar" python3 -c 'from snackbar.secrets import use; print(use("snackbar/marksmith/mcp/token","marksmith"), end="")')
fi
case "$RAW" in b64:*) export MCP_TOKEN=$(printf %s "${RAW#b64:}" | base64 -d | tr -d "\n");; *) export MCP_TOKEN="$RAW";; esac
export MCP_SCOPES=system.,snackbar.,knowledge.,flow.
export PATH=/opt/homebrew/bin:$PATH
exec node ~/Code/MarkSmith/backend/app/mcp/udos_mcp/build/http.js
