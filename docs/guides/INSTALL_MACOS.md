# Install MarkSmith on macOS

Audience: the person installing MarkSmith on a Mac for the first time. (Formerly uCore; old-name paths/URLs in archived docs are historical.) Status words
(*Installed / Supported / Manual / Proposed / Unavailable*) are defined once in
[First-time setup and quickstart](QUICKSTART.md) and used the same way here.

MarkSmith runs locally: a backend on `http://127.0.0.1:8484` and a
frontend on `http://127.0.0.1:5175`. Host roles: Dell = Linux host,
iMac = Apple host, MacBook = workstation. The Mac vault is
`~/Documents/Vault` (the Dell vault is `~/Vaults/User`; UnionFS is
retired). Feedmachine is Dell-canonical — its Google lane is Dell-only and
Macs get a hosted-on-dell stub, so do not install/configure a local
Feedmachine or Google lane on a Mac.

## First 5 minutes (easy install)

**Easy install is via Sonic 0.1.0** — one platform-detected download link
from GitHub Releases. On a Mac that is the `.command` launcher; verify its
published sha256 before running it. As of 2026-12-24 there is no release
tag yet and the CmMint USB gate-1 proof is pending, so 0.1.0 is
pre-release. Sonic installs/updates MarkSmith and records install
receipts. Then:

1. Open `http://127.0.0.1:5175/setup` and follow the Setup Story.
2. Health proof: `curl http://127.0.0.1:8484/api/health` returns
   `{"status": "ok"}` and `http://127.0.0.1:5175` loads.
3. Follow the [quickstart](QUICKSTART.md). If a step fails, stop and use
   [Recovery](RECOVERY.md) rather than re-running installers at random.

Developer Mode tools (Cline 3.0.77 from Depot, Muse Code) are
optional, after the above works. Keys go in the Snackbar Secret Store
only (Cline: `snackbar/cline/pass/api-key`).

## Maintainer source path

Clone + the repo's own setup script is the maintainer path, not the
beginner easy install:

```sh
git clone https://github.com/fredporter/MarkSmith.git
cd MarkSmith
bash scripts/setup.sh --help   # read what it does before running it
bash scripts/setup.sh
```

**Manual prerequisites** — `setup.sh` checks for these and stops with a named
error if one is missing; it does not install them for you:

| Prerequisite | Why | Typical source |
| --- | --- | --- |
| Homebrew | Package manager the other tools come from | <https://brew.sh> |
| Python 3.12 | The backend environment is Python 3.12 exactly | `brew install python@3.12` |
| Node.js 22+, pnpm 9+ | The Vue frontend | `brew install node@22`, `brew install pnpm` |
| uv | Synchronises the locked backend environment | `brew install uv` |
| git | Cloning and updates | Xcode Command Line Tools or Homebrew; the full Xcode IDE is **not** required |

## What `scripts/setup.sh` does (and does not do)

Status: **Installed** — shipped on `main` and read as written; no behaviour
here is claimed beyond the script text.

- **Verifies prerequisites**: Python 3.12, Node 22+, pnpm 9+, and uv. A wrong
  version stops setup before anything is written.
- **Creates the one canonical backend environment** at `backend/.venv` (Python 3.12; the only venv on the device — family products run from it via `PYTHONPATH`, no per-repo venvs, no alias symlinks; see [ONE-VENV.md](../ONE-VENV.md)) from
  `backend/uv.lock` and verifies it. It **refuses a symlinked** `backend/.venv`
  — a shared environment from another product is unsupported; see
  [Backend environment ownership and recovery](BACKEND_ENVIRONMENT.md).
- **Creates `UDOS_HOME`** (`logs/`, `data/`, `config/`) and syncs locked
  vendor modules when `vendor/sources.yaml` is present.
- **Installs frontend dependencies** with pnpm and builds the frontend if no
  build exists yet.
- **Installs launchd agents** for the server, frontend, menu bar app and a
  watchdog, then starts them. Your user services auto-start at login because
  of these agents, not because an installer daemon keeps running.
- **Removal:** `bash scripts/setup.sh --uninstall` removes the launchd agents
  and the `UDOS_ROOT` shell lines. It deliberately **keeps** `backend/.venv`
  and `node_modules`; the script prints the manual `rm -rf` commands for those
  paths. Uninstalling MarkSmith does not delete your `UDOS_HOME` data, your Vault,
  or your secrets — back them up yourself before any removal (see
  [Recovery](RECOVERY.md)).

## Scripts that are not the supported beginner path

Three scripts overlap. Only the first row is supported for a beginner install;
the others are recorded honestly so nobody has to guess what they do.

| Script | What it does, as read | Status for a beginner |
| --- | --- | --- |
| `scripts/setup.sh` | The supported path above: prerequisites check, owned venv, `UDOS_HOME`, launchd agents | **Supported** |
| `scripts/install.sh` | Also runs `setup.sh`, but first clones/updates the repo itself — on an existing checkout it runs `git reset --hard origin/<branch>`, discarding uncommitted work. It clones from the `uDosGo/uCore` organisation, which does not match the `fredporter/MarkSmith` remote used everywhere else (recorded stale by K07). | **Manual / maintainer-unverified** — do not use on a checkout with work you care about |
| `scripts/bootstrap.sh` | Installs Homebrew, Python, Node, pnpm and git, then clones and calls `install.sh`. Its documented form is `curl -fsSL … \| bash`: remote code runs with your permissions and no chance to read it first. | **Manual / maintainer-unverified** — if you use it, download and read it first; it is not presented here as the supported path |

These hazards are flagged, not fixed, by this card: script repair (org name,
`reset --hard`, trust wording) is deferred maintainer work, recorded in the
K08 handover. No installer in this repository is run by MarkSmith itself; installing
is always your manual step on the machine.

## After install

1. Confirm the frontend opens at `http://127.0.0.1:5175` and finish
   [first-time setup](QUICKSTART.md) in the browser.
2. Optional, same machine: the Popcorn menu bar, clipboard history and Safari
   Dock app — see [Install Snackbar on macOS](SNACKBAR_MACOS.md).
3. Local AI: no Ollama on the Dell; Apple Intelligence on the iMac is
   reached from Linux via the Snackbar bridge (fail-closed). You can also
   continue without AI. See
   [Offline models, apps and skills](OFFLINE_MODELS_APPS_AND_SKILLS.md)
   for its currency banner before trusting its Ollama sections.
4. Anything already broken? Go to [Recovery](RECOVERY.md) before reinstalling.
