---
name: repo-rename-sweep
lane: udos
owner: MarkSmith
version: 0.0.0
description: "Rename or archive fredporter repos and sweep local folders, references and descriptions so nothing points at the old name."
tier: deterministic
task: rename-sweep
max_input: 4000
output: rename-report
escalate_on: github-or-approval-needed
---

# Repo rename sweep

## Before renaming

- Search the repo and sibling repos for the old name and old checkout path. Count references and note live code paths separately from docs and archives.

- Check local folders on the paired Mac and GitHub visibility and archived state. Present the disposition before acting.

## Rename and archive

- Rename on GitHub through Settings, keep visibility unless the user changes it, and verify the redirect and badge.

- Rename the local checkout to match, move archived checkouts into ~/Code/ARCHIVED, and move published sites into ~/Public and vaults into Documents locations.

- Update the extension register and repo descriptions in the same pass. Use fun commit messages that still state the facts.

## After

- Watch for old scripts recreating the old folder. That means a stale path remains in code, config or a LaunchAgent.

- Verify local and remote names align and report remaining folds explicitly.
