---
name: ecosystem
description: Orient in the MarkSmith home ecosystem before inventing a workflow. Read the matching skill first, then check live Tailscale, MCP, vault, and home-network state.
---

# Ecosystem

Use this before starting work that touches another machine, a vault, MCP, Tailscale, or the home network. Read the skill that matches the task before writing a new procedure.

## Skills first

- Canonical skills are `skills/<name>/SKILL.md`. List that directory and read the matching skill.
- Shell skill folders are mappings of the same files. Do not fork a second copy.
- If a skill covers the task, follow it. If none does, say so and use the owning doc or live API.
- Do not invent hostnames, vault paths, tokens, or peer roles.

## Live checks

- MarkSmith health: `http://127.0.0.1:8484`.
- Space and Tailscale: `GET /api/system/space` and `GET /api/system/space/tailscale`.
- Tailscale CLI on this Mac may be `/Applications/Tailscale.app/Contents/MacOS/Tailscale` when `tailscale` is not on `PATH`.
- Trust the live tailnet names. A product id such as `dell-mint` is not proof that hostname resolves.

## Vaults

- Personal vault: `~/Documents/Vault`.
- Shared overlays: `~/Documents/Shared`.
- Public documents: `~/Public`.
- Vault markdown is the source of truth for binders. Write only the binder or workspace the task names.
- Global knowledge is Wizard-owned. Ask the running product which root it serves. Do not edit the canon from a product checkout, and do not create a second copy when the expected path is absent.

## MCP

- Gateway id `marksmith`.
- Local stdio: `node backend/app/mcp/udos_mcp/build/index.js` with `UCORE_URL=http://127.0.0.1:8484`.
- Cursor reads `.cursor/mcp.json`. The local API must be running.
- HTTP MCP is tailnet-only. The token stays `snackbar://marksmith/mcp/token`.
- Default tools are read-only. Setup: `docs/MCP_SETUP.md`.

## Home network

- CMMint is the optional always-on Linux backbone. The product device id is `dell-mint`.
- Without CMMint there is no home network.
- MarkSmith on the MacBook and MarkSmith on the iMac are independent. They do not read each other's schedules. A Mac may talk to CMMint. CMMint may read the Mac schedule summaries when a named federation transport is recorded.
- Cronova stays host-local and loopback.
- Spaces are `wonderland`, `agentdigital`, and `everland`. See `docs/SPACE.md`. A Space name and a Tailscale hostname can match; confirm that on the live tailnet before treating them as the same machine role.
