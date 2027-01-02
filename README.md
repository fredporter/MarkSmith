# MarkSmith

MarkSmith is the local-first vault/binder companion: calm USX UI, governed
backend APIs, Obsidian-compatible vault indexing, missions/tasks, and clean
edition publishing. (Formerly uCore — old-name references in archived docs
are historical; do not use `uCore` paths or clone URLs.)

## First 5 minutes (easy install)

Easy install is via **Sonic 0.1.0** — one platform-detected download link
from GitHub Releases (no release tag yet as of 2026-12-24; the CmMint USB
gate-1 proof is still pending, so treat 0.1.0 as pre-release):

1. **Download** Sonic 0.1.0 for your platform from the one GitHub Releases
   link: Linux `.deb` bootstrap, or Mac `.command` launcher (verify its
   published sha256 before running it).
2. **Install** with Sonic, which installs/updates MarkSmith and the family
   products and records install receipts.
3. **Setup Story:** open the frontend and follow the in-browser Setup Story
   (Space name, e.g. `dell-mint`, USX theme, verbiage pack, accounts) —
   setup happens in that page, one step at a time.
4. **Health proof** — both must answer before you configure anything:

   ```bash
   curl http://127.0.0.1:8484/api/health   # backend, expect {"status": "ok"}
   # frontend: open http://127.0.0.1:5175
   ```

Then read the [quickstart](docs/guides/QUICKSTART.md). Mac details:
[Install on macOS](docs/guides/INSTALL_MACOS.md). Broken already?
[Recovery](docs/guides/RECOVERY.md).

Optional, only after the above works — **Developer Mode** tools (in
Settings; Wizard workspace; user and developer tasks are hidden from each
other): Muse Code. Developer Mode is the name — not "Advanced" or
"Engineering" mode. All keys live in the SnackMachine Secret Store only.
Never paste a
key into chat, a config file, or an `.env` line.

## Current reality (2026-12-24)

- **Ports:** backend `8484`, frontend `5175`.
- **Host roles:** Dell = Linux host, iMac = Apple host, MacBook =
  workstation. FeedMaster is **Dell-canonical** (its Google lane is
  Dell-only); Macs get a hosted-on-dell stub, not a local FeedMaster.
- **One venv:** exactly one per device —
  `~/Code/MarkSmith/backend/.venv` (Python 3.12). Family products run from
  it via `PYTHONPATH`; no per-repo venvs and no alias symlinks. Add a
  dependency with `uv add` in `backend/`, never by sprouting a venv.
  See [ONE-VENV.md](docs/ONE-VENV.md).
- **Vaults:** Dell `~/Vaults/User` (UnionFS retired); Mac
  `~/Documents/Vault`.
- **Theme:** USX is the only theme. Kingdom, Hitchhiker's Guide, Stranger
  Things, Lonely Planet and NetHack are Terminally **verbiage variants
  only** — wording/labels, no colour or style tokens.
  See [THEME-PACKS-AND-ACCOUNTS.md](docs/THEME-PACKS-AND-ACCOUNTS.md).
- **Local AI:** no Ollama on the Dell (removed 2026-12-24). Linux uses
  Apple Intelligence on the iMac via the SnackMachine bridge, fail-closed.
- **Secrets:** SnackMachine Secret Store only — no new auth files, no `.env`
  secret lines.

## Architecture & ownership

| Component | Location | Responsibilities |
| --- | --- | --- |
| MarkSmith shell & host | `frontend-vue` | USX UI shell, Mission Control, document edition review |
| Backend | `backend/` | Governed APIs, missions/tasks, vault indexing, publishing |
| Knowledge library | `backend/app/knowledge/` | Filesystem-first vault discovery/indexing/search over the configured vault roots (per-host paths above) |
| SnackMachine | standalone repo | Apple sync, clipboard, SnackBar, Secret Store |
| FeedMaster | standalone repo, Dell-canonical | Feeds/newsreader/social; Macs use the hosted-on-dell stub |
| SonicScrewdriver | standalone repo | Distribution: install/update, Depot, host checks |

## Development (maintainers)

Baseline: Python 3.12, Node.js 22+, pnpm 9+. The supported beginner path is
the Sonic install above; a source checkout is the maintainer path:

```bash
git clone https://github.com/fredporter/MarkSmith.git
cd MarkSmith
bash scripts/setup.sh --help   # read first; setup.sh is macOS/launchd-oriented

# backend: http://127.0.0.1:8484
pnpm dev:backend
# frontend: http://127.0.0.1:5175
pnpm dev
```

Verify: `curl http://127.0.0.1:8484/api/health`, open
`http://127.0.0.1:5175`, and
`backend/.venv/bin/python scripts/check_backend_environment.py`.
See [backend environment](docs/guides/BACKEND_ENVIRONMENT.md) and
[ONE-VENV.md](docs/ONE-VENV.md) for the locked Python setup. The full
Xcode IDE is not required.

Fail-closed governance: capabilities are registered explicitly and fail closed; loose runtime scripts, fake users, compatibility shims and duplicated MCP facades are unsupported.

## Documentation

- [User guides](docs/guides/README.md) — quickstart, install, recovery
- [Docs index](docs/README.md) and [central index](docs/INDEX.md)
  (generated; see its banner for currency)
- [Modules](docs/MODULES.md) · [Goals/Missions/Library](docs/GOALS-MISSIONS-LIBRARY.md)
  · [Muse sync](docs/MUSE-SYNC.md) · [FeedMaster](docs/FEEDMACHINE.md)

## License

MIT — see [LICENSE](LICENSE).

## Vision (2026-12-28)

MarkSmith is the markdown librarian and orchestrator of the family: binders, missions and the Documentation reader over your vaults.

Part of the Swiss-army library: Skills, Snacks and markdown (memory) that
users arrange their way; break-off modules that just work standalone,
including cut-down installs on older machines; offline-first with the
user and home network at the centre; Sonic Screwdriver for Terminal
ops, CmMint for Desktop, Macs first-class; Depot-pinned third-party
software so outsourced pieces are no maintenance; rid proprietary where
a lean open replacement does the job. Canonical statement:
`~/Code/MarkSmith/docs/VISION.md` (github.com/fredporter/MarkSmith,
`docs/VISION.md`). Developer notes live in `docs/developer-notes/`,
separated from general docs and specs — see the docs index.
