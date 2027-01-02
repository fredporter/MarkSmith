# MarkSmith Documentation

Clean layout since 2026-12-28: general docs here and in `guides/`,
specs indexed in `specs/`, developer notes in `developer-notes/`
(handovers, sprints, audits — not mixed into general docs). Docs about
another module live in that module's repo; see
[DOCUMENTATION_OWNERSHIP.md](DOCUMENTATION_OWNERSHIP.md) and
[MOVE-LOG-2026-12-28.md](MOVE-LOG-2026-12-28.md). Historical material:
`archive/`. MarkSmith was formerly uCore — old-name references in
archived/historical docs are provenance, not current paths.

## Start here (user-facing)

| Doc | Purpose |
| --- | --- |
| [2027-STRIP-AUDIT.md](2027-STRIP-AUDIT.md) | 2027 strip map (Brief 3) |
| [2027-STRIP-EXECUTE.md](2027-STRIP-EXECUTE.md) | 2027 strip execute notes (Brief 6) |
| [VISION.md](VISION.md) | The Swiss-army library vision (canonical, 2026-12-28) |
| [guides/README.md](guides/README.md) | Canonical user guides (quickstart, install, recovery) |
| [guides/QUICKSTART.md](guides/QUICKSTART.md) | First 5 minutes: Sonic install → Setup Story → health proof |
| [MODULES.md](MODULES.md) | Settings → Modules toggles; arrange your modules |
| [PRODUCT_ROLES.md](PRODUCT_ROLES.md) | MarkSmith for Linux Server and MarkSmith for Mac |
| [GOALS-MISSIONS-LIBRARY.md](GOALS-MISSIONS-LIBRARY.md) | Goals = missions = binders, same UID |
| [MUSE-SYNC.md](MUSE-SYNC.md) | Muse ↔ MarkSmith sync map (sync, never duplicate) |
| [DISTRIBUTION-FAMILY.md](DISTRIBUTION-FAMILY.md) | Sonic/Snackbar/FeedMaster/MarkSmith roles |
| [DOCUMENTATION_OWNERSHIP.md](DOCUMENTATION_OWNERSHIP.md) | Which repo owns which docs |

## Specs (contracts, separated from notes)

See [specs/README.md](specs/README.md) — the spec index. Spec files
keep their long-standing paths (code comments cite them); module-owned
specs live in the owning repo.

## Developer notes

See [developer-notes/README.md](developer-notes/README.md) — handovers,
sprint plans, audits, ledgers, verification reports, plus
`handovers/`, `plans/` and `archive/` for older material.

## Current reality (2026-12-28)

Backend `8484`, frontend `5175`. Land names: everland (Dell, always-on
Linux), agentdigital (iMac, always-on Apple), wonderland (MacBook
workstation). Macs first-class. Easy install via Sonic 0.1.0 (one
platform-detected link; pre-release). Developer Mode in Settings (user
and developer tasks hidden from each other) — not Advanced/Engineering
mode. One venv per device (`MarkSmith/backend/.venv`). No Ollama on
everland; Apple Intelligence via the agentdigital SnackMachine bridge,
fail-closed; one production model (qwen3.5:9b) on the iMac. Secrets in
the SnackMachine Secret Store only — see SnackMachine `docs/SECRET-STORE.md`.
FeedMaster is everland-canonical; social is push-only, drafts only.
HomeNook and Groovebox are products, kept.
