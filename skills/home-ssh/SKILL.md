---
name: home-ssh
description: Repair login SSH across wonderland, agentdigital, and everland. Linux coordinates; each device authorizes published public keys; Setup handles the remaining device-local tap.
---

# Home SSH

Use this when login SSH between the home machines fails, a key was rotated, or a coordinator needs to rebuild the mesh.

## Roles

- `everland` is Linux and the coordinator. It reads published public keys, asks each MarkSmith host to authorize the others, then proves `ssh user@device`.
- `wonderland` and `agentdigital` publish their own login public keys and authorize peer keys locally.
- MarkSmith HTTP on `https://<device>.tailc7bdeb.ts.net:8443` is the coordination path while SSH is still refused.
- MCP tools `home.ssh.status` and `home.ssh.identity` are read-only. Writes stay on the MarkSmith API and Setup actions.

## Live checks

- Tailnet names: `GET /api/system/space/tailscale`. Trust `wonderland`, `agentdigital`, and `everland`.
- Local identity: `GET /api/home-ssh/identity`. Public key, unix user, and whether port 22 answers. Never a private key.
- Mesh: `GET /api/home-ssh/status`.
- Port 22 can be open while login still fails. That is an authorized_keys or username mismatch, not a sleeping machine.

## Repair

- On the machine in front of you, Setup → Authorize home-network SSH. That host fetches peer public keys and writes them to this account's `authorized_keys`.
- If a peer still runs older MarkSmith, `/api/home-ssh/identity` is missing. Open Setup on that device after it is running this build. Do not paste a private key.
- After every host publishes, run reconcile on everland: `POST /api/home-ssh/reconcile`. If this session is not on everland, ask everland MarkSmith to reconcile.
- Usernames come from each host's identity. Do not assume `fredporter` on every machine.
- A replaced login key invalidates any Setup copy that hardcoded the old public key. Always read the live identity.

## Setup story

- Keep a Setup step only for the device that must tap: authorize on that host, enable Remote Login if port 22 is closed, or pull this MarkSmith build.
- Clear a step only after live proof, never because a marker was typed.
