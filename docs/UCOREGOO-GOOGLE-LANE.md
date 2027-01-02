# uCoreGoo Google Lane — retired from MarkSmith (2027 strip)

The Google workspace, studio and `/api/google/*` lane are removed from
MarkSmith. Sonic owns that lane. Historical contract notes follow.

# uCoreGoo Google Lane — MarkSmith Google Surface (2026-12-24)

Fred approved **Option A** on 2026-12-24: revive the uCoreGoo concept as a
MarkSmith Google surface on Dell, with Google as Dell's iCloud-equivalent.
Review background: HomeNook `docs/UCOREGOO-REVIEW.md`.

## Principle: one cloud per host role

- **Macs = iCloud** `~/Documents` (vault user + shared content).
- **Dell = Google mirror** for `~/Documents` + `~/Documents/Shared` only.
- **Dell stays canonical** for `~/Public` publishing and vault publishing.
- Never both clouds syncing the same tree — that is a conflict/duplicate
  factory. Markdown remains source of truth; Docs is an editing view/export.

## The revived contract (unchanged from archived uCoreGoo)

- No credentials, no OAuth, no mailbox/calendar reads, no Drive writes in
  the MarkSmith backend surface.
- Editor links are built locally; opening one uses Fred's browser session.
- Secrets, if ever needed (Betterbird app password, rclone config), live in
  the SnackMachine Secret Store — age store on Linux — referenced as
  `snackbar://<namespace>/<service>/<key>`, never in code, config sheets, or
  API responses.
- Capability reporting is state/reason/remedy and fail-closed: a missing
  remote or tool reports `unavailable` with the remedy, never fake-ready.
- Gemini/Gems/Imagen stay simulated/absent unless Fred asks; a key would go
  in the Secret Store, not the repo.

## Backend surface (this lane)

`backend/app/api/google_lane_api.py`, aiohttp, registered in
`backend/app/api/routes.py`. Backend only — frontend styling is the Codex
lane per Fred's standing division of labour.

- `GET /api/google/editor-links?title=&query=&doc_id=&sheet_id=&folder_id=&gmail_query=&account=`
  Docs/Drive/Gmail/Sheets/Calendar deep links built locally. Google ids are
  validated (`[A-Za-z0-9_-]{1,128}`); anything else is a 400, never
  interpolated into a URL. `account` selects the Google account index
  (`/u/N`), clamped 0–9.
- `POST /api/google/editor-links` — same, JSON body.
- `GET /api/google/lane/status` — honest lane status: probes rclone
  (remote count only, names never exposed), Betterbird, Chrome/Firefox,
  and the Documents/Shared/Public roots; returns per-capability
  state/reason/remedy plus the contract flags (`credentials: false`).

Tests: `backend/tests/test_api_google_lane.py`.

## Lane pieces and owners

1. **Drive sync** — rclone mirror `~/Documents` + `Shared` ↔ Drive,
   checksum, keep-both conflicts, personal fail-closed, receipt per run.
   Mirror-first, dry-run before any bisync. (Parallel lane.)
2. **Docs web apps** — editor-links surface opens Docs/Sheets in a Chrome
   app window. (This lane: backend links; surface UI is Codex lane.)
3. **Betterbird** — Gmail IMAP + NNTP newsgroups feeding the FeedMaster
   parser; app password in the age store. Local-first mail cache; cloud
   Gmail remains label/fallback per Fred's standing rule. (Parallel lane.)
4. **Gmail connector** — Agent Digital tagging/reporting unchanged; no
   draft automation change (Fred stopped drafts 2026-12-23).

## Risks and gates

- Drive conflicts if Macs also Drive-sync the same folders: forbidden.
- rclone bisync misconfiguration: mirror-first, dry-run, receipts, keep-both.
- Google account lock = Dell cloud lane down: local canonical copies remain.
- Privacy: `personal: true`, `Personal/`, `private/` never sync to Drive;
  checker gate before any sync run.
- Betterbird profile bloat and IMAP-vs-Gmail-labels divergence: watch,
  connector remains the tagging truth.
