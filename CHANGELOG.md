# Changelog

## Unreleased
- Removed the ctrl/right-click browser markup feedback tool (overlay, diagnostics/screenshot capture, `POST /api/markup-note`, `@zumer/snapdom`) at Fred's direction — no longer needed. Archived markup notes preserved untouched; `GET /api/health` unchanged.
- Setup alignment is local: shared markers and per-device state summaries sync device-to-device over the tailnet (stored locally, never in git); catalogue fingerprint flags template drift; git carries templates/code only, no state, secrets or key material.
- Setup Steps simplified: 16 stories/56 steps to 14/42, per-device steps only, one click / paste / manual with copyable command, jump menu, parked stories named not counted.
- Preparing first stable release: licence, docs index, Reader collation.
