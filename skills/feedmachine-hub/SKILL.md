---
name: feedmachine-hub
description: Run FeedMaster, CogSend, WordPress, and HomeNook as Linux Server hub services on everland, with Macs as hosted-on viewers only.
---

# FeedMaster hub

Use this on MarkSmith for Linux Server. FeedMaster, CogSend, social
vault, WordPress, and HomeNook live on the always-on Linux host.

## Ownership

- `everland` hosts FeedMaster. Macs get the hosted-on stub and the
  tailnet URL. They do not register FeedMaster routes.
- WordPress credentials are collected on Linux only.
- HomeNook is the Linux living-room product, including Samba.
- Secrets stay in SnackMachine. List presence only.

## Live checks

- `GET /api/modules?device=dell-mint` (legacy id for everland)
- FeedMaster social workspaces on Linux
- Setup stories: FeedMaster / CogSend, PublishSmith WordPress,
  HomeNook Samba, Linux desktop apps

## Docs

- `docs/FEEDMACHINE.md`
- `docs/DEVICE-MODULES.md`
- `docs/PRODUCT_ROLES.md`
