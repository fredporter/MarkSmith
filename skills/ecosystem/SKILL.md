---
name: ecosystem
lane: udos
owner: MarkSmith
version: 0.0.0
description: "Orient in the MarkSmith home ecosystem before inventing a workflow. Read the matching skill first, then check live Tailscale, MCP, vault, and home-network state."
tier: any
task: orient-ecosystem
max_input: 4000
output: live-check-plan
escalate_on: unknown-host-or-missing-skill
---

# Ecosystem

Use this before starting work that touches another machine, a vault, MCP, Tailscale, or the home network. Read the skill that matches the task before writing a new procedure.

## Skills first

- Canonical skills are `skills/<name>/SKILL.md`. Load the list for this product role from `config/product-roles.toml`. Linux hosts run MarkSmith for Linux Server. Macs run MarkSmith for Mac.
- Shell skill folders are mappings of the same files. Do not fork a second copy.
- If a skill covers the task, follow it. If none does, say so and use the owning doc or live API.
- Do not invent hostnames, vault paths, tokens, or peer roles.

## Live checks

- MarkSmith health: `http://127.0.0.1:8484`.
- Space and Tailscale: `GET /api/system/space` and `GET /api/system/space/tailscale`.
- Tailscale CLI on this Mac may be `/Applications/Tailscale.app/Contents/MacOS/Tailscale` when `tailscale` is not on `PATH`.
- Trust the live tailnet names. Current device names are `wonderland`, `agentdigital`, and `everland`. `forge` and Dell are legacy names for Linux. A product id such as `dell-mint` is not proof that hostname resolves.
- Secrets stay in the SnackMachine Secret Store. List names and presence only. SSH key passphrases, when needed, are `snackbar://ssh/<device>/id-passphrase`. The HTTP MCP token is `snackbar://marksmith/mcp/token`. A missing secret is a Setup Story step.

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

- `everland` is Linux and the optional always-on backbone. The product device id is `everland`. `dell-mint`, `forge`, and Dell are legacy names for that machine.
- `wonderland` is the MacBook. The product device id is `wonderland`. `macbook` is the legacy product id.
- `agentdigital` is the iMac. The product device id is `agentdigital`. `imac` is the legacy product id.
- Without everland there is no home network.
- MarkSmith on wonderland and MarkSmith on agentdigital are independent. They do not read each other's schedules. A Mac may talk to everland. everland may read the Mac schedule summaries when a named federation transport is recorded.
- Cronova stays host-local and loopback.
- Spaces use the same three names. See `docs/SPACE.md`. A Space name and a Tailscale hostname can match; confirm that on the live tailnet before treating them as the same machine role.
- Login SSH across those three machines is SonicScrewdriver `skills/home-ssh/SKILL.md`. everland coordinates; each device authorizes published public keys.
