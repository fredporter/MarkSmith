# Tailscale URLs and the fractal index

Idea assessed 2026-12-16: Tailscale MagicDNS/service URLs as the private addressing layer for a fractal URL index across MarkSmith/Snackbar/FeedMaster/ucode.

## Fractal principle

Same index shape at every scale: user -> device -> vault -> binder -> document -> cell. Every node addressable, every index lists children + receipts + access class. Private by default, explicit sharing, publish = promote.

## Tailscale mapping

- MagicDNS names: `marksmith.<tailnet>.ts.net`, `snackbar.<tailnet>.ts.net`, `feedmachine.<tailnet>.ts.net` via `tailscale serve` (tailnet-only HTTPS, real certs).
- Per-binder paths: `/binders/fst/`, `/binders/bs/`, `/vault/`, `/shared/<vault>/`, `/public/<edition>/` mirroring system locations.
- ACLs/tags mirror binder access classes (BW/Echo separate; FST/BS separate audiences).
- MCP streamable-HTTP endpoint lives on the tailnet name; Muse is a scoped tailnet client.
- Funnel only for deliberately public endpoints; default serve-only.
- ucode modes addressable: `/mode1/`, `/mode7/<page>`, `/mode9/<scene>` captures indexed like documents.

## Why it fits

Stable private URLs without public DNS or cloud hosting; identity from tailnet; works across Mac/iPhone/Muse VM; index can be generated markdown (INDEX.md per node) served read-only, Obsidian-compliant.

## Guardrails

No public exposure by default; ACL review before adding devices/users; secrets via SnackMachine store; index never lists content above requester access class.
