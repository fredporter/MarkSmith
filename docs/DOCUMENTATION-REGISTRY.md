# Documentation registry — one canonical synced catalogue

Fred, 2026-12-28 (Batch B). `backend/app/services/documentation_registry.toml`
is the one registry covering every published library. It ships in git,
so everland, agentdigital and wonderland mirror the same catalogue —
sync, never duplicate. A library not present on a host is listed with
`available: false`, never silently absent (that was the 21-vs-26 host
disagreement).

Covered: Public roots (assets/doc-sites/editions/global-knowledge/
learning + host-local extras flagged `host_local`), guides, **all
product docs** (FeedMaster, PublishSmith, SnackMachine, wp-operations,
CogSocial, SnackMachine, Groovebox, HomeNook, full Sonic), binders,
**FeedMaster subscriptions, CogSocial Spaces (live + pending) and
Space feeds (not-yet-published labelled)**, **PublishSmith pages +
editions mirror**, **Beacon (:8495)** and **ovr (:8501)**, external
editions, Depot.

External editions repointed 2026-12-28: `udo.guide/editions/` and
`udo.place/editions/` returned 404 while both roots return 200. The
catalogue links the live roots and records
`editions_status = unverified-404-2026-12-28`; restore the `/editions/`
links only when editions actually publish there.

Surfaces:

- `GET /api/docs/wiki/libraries` — registry expanded on this host.
- `GET /api/docs/landing` — Recipe 4 Landing as the published face:
  grouped numbered lists (Libraries / Editions / Spaces / Feeds /
  Product documentation / Local services) with counts + tier labels,
  light/dark switcher, USX token classes, no inline styling.
  Stylesheet: `GET /api/docs/landing/usx.css` (the one USX bundle).
- PublishSmith `render_registry_landing()` renders the same face for
  static publication (udo.guide / udo.place home).

Module/snack definitions live in Sonic's `manifest/modules.toml`
(see SonicScrewdriver `docs/MODULE-MANIFEST.md`); `/api/modules`
enriches modules with manifest tier/deps/offline/min-RAM/exit-path.
