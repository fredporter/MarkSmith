# Space

Workspace became Space (Fred, 2026-12-25). Space settings live in
System > Space Setup (`/system?tab=space`); old workspace links
(`?tab=workspace`, `?tab=workspace-settings`, Feedmachine
`?section=workspace*`, `social-connect`) redirect there.

## Spaces

| Space | Stable id | Mode |
|---|---|---|
| wonderland | fredporter | User |
| agentdigital | fitzroysttheatre | User |
| everland | wizard | Developer Mode only |

Live machine names match those Spaces: wonderland is the MacBook, agentdigital is the iMac, and everland is the Dell. `forge` is the legacy SSH name for the Dell.

Stable ids keep data and secret namespaces
(`snackbar/feedmachine/<id>/*`); only user-visible names changed.
Aliases resolve both ways (`resolveSpace` frontend,
`resolve_space` backend `space_api.py`).

## Config tabs

System > Space has three config tabs:

- **Spaces** — roster plus the uSocial Space settings controls
  (Cloudflare, CogSend, vault, feed defaults). Settings write to the
  selected Space; user and Space secrets stay in separate lists.
- **Tailscale** — this device, peers, MagicDNS names and Serve
  mappings (read-only from the Tailscale CLI), plus editable
  config-sheet values (`tailscale_device_name`,
  `tailscale_serve_port`, `tailscale_bridge_port` in the variables
  store). Applying a rename or Serve change to Tailscale itself is
  the GUI/sudo step named in the tab.
- **CogSocial** — per-Space CogSend secret presence (presence only,
  never values), drafts-only. CogSocial is the Linux/Dell social
  lane; on macOS the tab says so honestly and links to Feedmachine
  Social.

API: `GET /api/system/space`, `GET /api/system/space/tailscale`,
`GET /api/system/space/cogsocial`.
