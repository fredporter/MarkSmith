# First-time setup and quickstart

This is the beginner hub for first run.

## First 5 minutes

1. **Download → install:** get Sonic 0.1.0 from the one platform-detected
   GitHub Releases link (Linux `.deb` bootstrap; Mac `.command` launcher —
   verify its sha256). No release tag yet and the CmMint USB gate-1 proof
   is pending as of 2026-12-24, so 0.1.0 is pre-release. Sonic installs
   MarkSmith; on a Mac see [Install on macOS](INSTALL_MACOS.md).
2. **Setup Story:** open `http://127.0.0.1:5175/setup` and follow the
   in-browser Setup Story (Space name, USX theme, verbiage pack, profile).
3. **Health proof:** `curl http://127.0.0.1:8484/api/health` must return
   `{"status": "ok"}` and `http://127.0.0.1:5175` must load. If either
   fails, use [Recovery](RECOVERY.md) instead of reinstalling blindly.

Developer Mode tools (Cline 3.0.77 from Depot, Muse Code) are
optional and come after this works — see the README. Developer Mode lives
in Settings (Wizard workspace; user/developer tasks hidden from each
other); it is not called Advanced or Engineering mode.

Open [User Setup](http://127.0.0.1:5175/setup). You can revisit it from Settings → User Setup Story. For the Popcorn menu, Clipboard and Safari Dock app, see [Install Snackbar on macOS](SNACKBAR_MACOS.md). For local models, apps and skills, see *Offline models, apps and skills*.

## How to read the status labels

Every guide in this set labels what it describes with one of these statuses. They are the same words everywhere:

| Status | Meaning |
| --- | --- |
| **Installed** | Shipped on `main`, or provided by the host itself (for example Apple Intelligence on the iMac, reached from Linux via the Snackbar bridge) |
| **Supported** | Qualified, with the evidence named (a test, a handover, or a dated record) |
| **Manual** | An operator step you do yourself, in the open — nothing runs it for you |
| **Proposed** | Named future work (a card ID), not shipped; do not plan around it as if it works |
| **Unavailable** | Refused by the product (for example HTTP 410 or 501) with a reason; the guide says why |

## Make the workspace yours

1. Enter your name and email for the local profile.
2. Confirm the suggested city/region and country from the offline timezone catalogue. GPS is not requested.
3. Confirm the device timezone and choose a date format. Your operating system remains responsible for time and timezone.
4. Choose appearance and text size. USX is the only theme; Kingdom, Hitchhiker's Guide, Stranger Things, Lonely Planet and NetHack are Terminally verbiage variants only (wording/labels, no colour tokens).
5. Choose a starting workspace and, optionally, a calmer-day, focus or learning starter. Starters add four editable tasks; they do not schedule automations.
6. Local AI: there is no Ollama on the Dell (removed 2026-12-24); Linux uses Apple Intelligence on the iMac via the Snackbar bridge, fail-closed. Continue without AI is always supported. Configure connections later in Settings → Feeds. Feedmachine is Dell-canonical (Google lane Dell-only); Macs use the hosted-on-dell stub.
7. Review and finish. Continue saves story progress; Do this later lets you return without completing the profile.

Profiles and drafts are local. Selected connected data is exchanged only after you configure and run/enable its connection.

## Starter vault seed

A fresh User Vault starts with a small, offline seed: `Sandbox/README.md` (your first Binder, first note, capture-with-citation, and where things live) and `Memory/README.md`. The seed is a digest-pinned, CC0-1.0 package (`plates/vault/user_vault_seed.yaml` v3.1.0 beside its manifest); installing it never overwrites a file you edited — edited files are reported as conflicts and left untouched, and only files still byte-identical to what was installed can be upgraded. Ownership is recorded in `$UDOS_HOME/data/seed_install.json`; deleting it fails safe (edited files simply read as conflicts). Nothing auto-runs: the seed endpoint is explicit, authenticated, and previewable (`{"preview": true}` writes nothing), and it installs vault documents only — the technical starter tasks are no longer reseeded automatically. Details: the K11 handover (`docs/handovers/K11_SEED_USER_VAULT_2026-12-11.md`).

## Connect a small collection first

The steps live in one place — [Connect an account and sync](CONNECT_ACCOUNTS_AND_SYNC.md) — which is the single source for connection setup, the round-trip check, and the current qualification limits. This hub links there instead of restating the steps, so the two cannot drift apart.

The short version: for Google, complete [OAuth app setup](GOOGLE_OAUTH_SETUP.md) first (an installation-administrator step). Then, in Settings → Feeds, add the account with collection types chosen **before** sign-in, select one small disposable test list/group, pull it, and verify titles, dates and source links before broadening anything. Do not test with an important contact, calendar event or note.

Qualification, stated once here and in detail in the connect guide: selected-scope sync is **fixture-proven only** (one Reminders list push+pull, one Contacts group pull-only, against fakes of the native apps), the live disposable-Mac pilot is still operator-pending, and every provider therefore keeps `qualified: False`. Nothing in this quickstart claims qualified live sync.

In **Settings → Developer Mode** (Wizard workspace), choose **Show GitHub Actions** under **Secret Store → GitHub integration token**. It uses the GitHub CLI session on the MarkSmith host and shows Actions status for the selected repository and branch. All keys live in the Snackbar Secret Store only.

## Find your work

| Surface | Purpose |
| --- | --- |
| Workflow | Daily overview and next actions |
| Tasks | Local and imported tasks/reminders, organized into lists/groups |
| Vault → Contacts | Combined contacts with linked sources and duplicate review |
| Vault → Notes | Combined notes; open local Markdown in Editor |
| Snackbar → Clipboard | Browse recent copies and choose text for the next paste |
| Snackbar → Feeds | Monitored sources, directions and activity; promote actionable items to tasks |
| Binder → Research | Gather findings and connect them to work |
| Workflow → Queue | One view of work in progress: workflow runs, research, model downloads, app installs, sync and roundtable jobs |
| Binder / Editor | Organize content and work on the selected task or document |
| Knowledge / uCode | Read local knowledge and follow the user guide |

Mail and calendar items remain records/feed activity unless explicitly promoted or covered by an opted-in automation. Colour flags are shared local metadata and can trigger the optional create-task rule. Stars and VIP remain distinct; Apple Contacts VIP filtering uses a group you explicitly choose.

## Apple permissions

Apple connection discovery uses the native apps on macOS. Grant only the app access you intend to use. If discovery fails, check macOS System Settings → Privacy & Security and the relevant Automation/app permissions for the process hosting MarkSmith. The displayed process name can depend on how MarkSmith was launched. Return to **Settings → Feeds** and retry discovery after changing permissions; do not grant unrelated access.

Apple is a local adapter, not an OAuth login. iCloud account synchronization is managed by macOS and its apps. MarkSmith does not sign into iCloud separately.

## Pause, disconnect and review

Disable Sync automatically to stop scheduled polling. Disconnect also removes that connection’s local account token; local records remain. Revoke access in your Google account separately if you want to remove the grant at Google. Review conflicts through Keep local, Use incoming or Combine values. Duplicate suggestions require explicit review; a matching title does not prove identity.

Current limits: provider deletions do not propagate; Google notes are MarkSmith Markdown files in Drive rather than consumer Keep; rich Apple Notes/attachments are protected from plaintext replacement; Gmail supports import and read/star/flag changes, not sending. Background polling is bounded but does not yet use incremental cursors for every provider. See [implementation status](../plans/CONNECTIONS_AND_USER_SETUP_2026-11-09.md).

## Location and local seed data

The location step suggests a city and country once from the device's IANA timezone. It uses the host's offline `zone.tab` and `iso3166.tab` catalogue, with searchable country/city suggestions. These are timezone representative places, not a complete street-address directory. Saved answers, including intentionally cleared fields, are never replaced when resuming or when the device timezone changes.

uDOS represents location on grids. Choosing a listed place links its public seed point to a cell in an installed GridCore map using uCode's shared mapping functions. This is a place-seed reference, not measured GPS, a precise address, or a change to the device timezone. The profile stores the map ID/cell and selected place timezone; it does not store the representative latitude/longitude as a measured user location. Places outside installed map coverage are identified rather than assigned a fabricated cell.

The step also confirms that the Global Knowledge Library, canonical GridCore protocols, shared mapping implementation, map seeds and place catalogue are available. Expand Local seed data for details or Recheck after installing missing baseline material. Missing required data blocks this step; Do this later remains available. Checks are read-only and do not let a user setup form alter canonical knowledge or standards.
