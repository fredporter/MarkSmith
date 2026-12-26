# MarkSmith product roles

Locked 2026-12-26. One repository, two install roles. Skills stay in
`skills/<name>/SKILL.md`. Each role loads the shared list plus its own
list from `config/product-roles.toml`.

## MarkSmith for Linux Server

First Linux Server release. Simplified hub on `everland`.

- Cloud: Google (Drive, Docs, Gmail). Chrome is the daily-ops browser.
- Mail and news: Betterbird.
- Hub services: Feedmachine, WordPress / PublishSmith, HomeNook,
  SonicScrewdriver (Linux, terminal-first, Mode 1 and Mode 7 reader).
- Host lifecycle: systemd.
- Skills: shared kernel plus `google-lane`, `betterbird`,
  `feedmachine-hub`, `linux-systemd-recovery`, `gridcore-page`.

Linux Server does not load Apple snacks, iCloud adapters, Groovebox,
launchd recovery, or the Mac engineering skill pack.

## MarkSmith for Mac

Apple product on `wonderland` and `agentdigital`.

- Cloud: iCloud. macOS owns the account. MarkSmith does not sign in
  separately.
- Apple snacks: Shortcuts, Apple Intelligence, contacts / notes /
  reminders PIM sync, Keychain-backed secrets.
- M4+ infrastructure: Apple Intelligence first for writing and
  summarise. Ollama addon only on M4 or newer. Live catalogue:
  `agentdigital` has `apple-m4-plus`; `wonderland` has Apple snacks
  and iCloud without that gate.
- Mac host work: launchd recovery, Groovebox, Mac Collections.
- Skills: shared kernel plus Apple snacks, launchd recovery, Muse,
  USX, documentation, knowledge curation, uFlow handoff, and the
  remaining Mac engineering / user-workflow skills.

Macs may view Feedmachine and the Google lane as hosted-on-`everland`.
They do not own those services.

## Shared kernel

Vault and binder, Snackbar secrets, MCP, Tailscale federation, Setup
stories, schedule blocks, and home-network diagnosis.

## Module gates

| Module | Linux Server | Mac |
| --- | --- | --- |
| google-plugin, feedmachine, HomeNook, SonicScrewdriver, wp-operations | yes | no |
| apple-snacks, Groovebox | no | yes |
| ollama-addon | no | `agentdigital` only |
| marksmith, snackbar, ucode, global-knowledge | yes | yes |

## Out of this lock

IRC / mIRC as an agent bus stays an exploration. HomeNook remains the
Linux living-room product name. PRs that rename home-network device ids
or add Linux SSH coordination stay on their own branches.
