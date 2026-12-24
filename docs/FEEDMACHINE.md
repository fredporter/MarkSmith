# Feedmachine

> **Current hosting (2026-12-24):** Feedmachine is **Dell-canonical**;
> its Google lane is Dell-only. Macs get a hosted-on-dell stub — do not
> install/configure a local Feedmachine or Google lane on a Mac. Secrets
> via the Snackbar Secret Store only.

Direction set 2026-12-16: uCoreConnect renamed **Feedmachine**; uSocial merges into it; udos-social is a vault, not code.

## Role

Universal incoming and outgoing feeds and parsing, binder-scoped:
- Incoming: Flicket/Promotix sales, Meta/Google Ads insights, WordPress posts, social feeds, RSS/Atom/JSON Feed, email/WhatsApp task intake parsing.
- Outgoing: social publishing queues, edition feeds (udo.guide/udo.place), partner/PR distributions, Muse Feed inputs.
- Parsing: one catalogue of feed contracts (from uCoreConnect scaffold) describing REST reads + candidate MCP tools per binder; normalised markdown records with receipts into binders.

## Family fit

- **Snackbar**: local Apple sync/clipboard/secret store; Feedmachine uses Snackbar secrets, never its own auth files.
- **MarkSmith**: binders consume Feedmachine records; MCP tools `feed.*` scoped per binder.
- **SnackMachine**: catalog/install. **Feedmachine**: feeds. Naming pair intentional.
- **uSocial**: social workspaces/media/queue/connections/feed (already MCP tools `social.*`) merge in as Feedmachine social module.
- **udos-social**: a vault -> `~/Documents/Shared/udos-social` (explicit sharing; publish to ~/Public only when editions are public).

## Sequence

1. Rename uCoreConnect -> Feedmachine (GitHub + local). 2. Import uSocial as social module; archive uSocial repo. 3. Feed contracts for Flicket/Meta first (10:00 spend-and-sales). 4. Outgoing social queue behind approval gates. 5. Muse Feed + weekly editions as consumers.

## Guardrails

Read-only first; outgoing publishing approval-gated; binder access separation; secrets only via Snackbar store; no invented figures — unavailable stays blank.
