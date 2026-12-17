#!/bin/bash
# MCP token from Snackbar secret store; b64 file values decoded.
RAW=$(security find-generic-password -a marksmith -s snackbar/marksmith/mcp/token -w)
case "$RAW" in b64:*) export MCP_TOKEN=$(printf %s "${RAW#b64:}" | base64 -d | tr -d "\n");; *) export MCP_TOKEN="$RAW";; esac
export MCP_SCOPES=system.,snackbar.,knowledge.,flow.,wp.
export PATH=/opt/homebrew/bin:$PATH
exec node ~/Code/MarkSmith/backend/app/mcp/udos_mcp/build/http.js
