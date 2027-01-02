---
name: muse-code-everyday
lane: udos
owner: MarkSmith
version: 0.0.0
description: "Operate the pinned Depot Muse Code CLI (everyday plan) manually and interactively — verify the Depot artifact, sign in with device OAuth, check usage before starting, then hand the resulting diff to the normal verification and review flow. Use when running Muse Code, planning work against the everyday allowance, or retiring the install. Never for queue, Cronova or automated dispatch."
tier: any
task: muse-code-archive
max_input: 4000
output: muse-cli-proof
escalate_on: muse-code-paused
---

# Muse Code Everyday

Meta's Muse Code subscription runs interactively from the binary uEngineering pins in Sonic Depot. It is a manual tool for an operator sitting in the target checkout; it is never dispatched by the queue, Cronova or an automated round, and it holds no API key. `muse_code.py` clears `META_` and OpenRouter keys from the launcher environment, sets `MUSE_NO_AUTO_UPDATE=1`, and isolates login, config and cache under `UDOS_HOME/runtime/engineering/muse-code`. The launcher is `engineering.py muse {status,login,usage,start,version,help}`; running it with no action prints `status`. The operating reference is `docs/ENGINEERING_TOOLCHAIN.md` (§ "Muse Code Everyday on Apple Silicon"); routing consequences live in `docs/dev/PROVIDER_FALLBACK.md` (§ "Scheduling Muse Code Everyday"). This Skill is the working procedure those documents point at.

## Preconditions

1. Confirm the pinned artifact before anything else, from the uEngineering checkout: `.venv/bin/python engineering.py muse status`. This re-verifies `~/Code/Depot/depot_manifest.json` against the pinned `muse-code-1.4.28-R10562.1-darwin-arm64` record and SHA-256 on every launch. Any size or checksum mismatch stops the session: re-provision the artifact from Sonic Depot, and never bypass the check, edit the pin to match an unverified file, or run a binary from `~/Downloads`.
2. Check login state and remaining allowance with `muse login` (device OAuth in the browser; the first login needs Meta approval) and `muse usage` before planning. Allowance is roughly 10–50 prompts per five hours, rolling, shared with other subscription surfaces. Plan around the lower bound, and treat `muse usage` output — not an estimate — as the budget. Usage checks consume no model turn.
3. Work in the primary checkout of the repository Muse should touch, on `main`, after `git pull --rebase --autostash` and `git status`. No branch and no worktree for a Muse session; uEngineering does not start sessions in another repository's checkout for you.

## Run

1. Note `muse usage` and the starting `git status` in a terminal kept beside the session, or on the card the work belongs to.
2. Start the interactive session from the target checkout: `.venv/bin/python ../uEngineering/engineering.py muse start` (from uCore, SonicScrewdriver or any linked checkout), or `engineering.py muse start` inside uEngineering itself. `muse start` with no extra arguments opens the REPL; pass `-p` prompts or file arguments only when the card calls for them, and count every prompt against the allowance.
3. Keep the session bounded to the card in front of you. Muse edits with full local access inside that checkout; review what it touches as you go, and stop the session rather than letting it wander into a second card's scope.
4. When finished — or when usage runs out mid-task — run `muse usage` again and `git status`. A partial edit is normal: record where it stopped, leave the tree so the next contributor can see the intent, and resume inside the same allowance window or after it resets. Do not fall back silently to the metered `muse-free` Direct Meta API route; it is separately billed and only for queue routes that name it.

## Verify and hand off

1. Review the diff yourself before anything is committed: `git status` and `git diff` in the target checkout. Muse output is untrusted until read.
2. Verify with the repository's own checks and the `uengineering-local-verification` Skill (`python3 scripts/verify_local.py PROFILE`). Muse's own claims of success are not verification.
3. Record on the card: usage before and after, files touched, the verification command and result, and any follow-up the session could not finish. Commit and push from that checkout on `main` once the checks pass; attribution stays honest — Muse's edits are reviewed work by whoever commits them.
4. If the session changed skills, recipes, standards references or documentation, say so in the commit and on the card so the next round updates the same documents rather than drifting from them.

## Failure modes

- Depot record missing or mismatched: stop; re-provision the pinned artifact and re-run `muse status`. Never hand-edit the manifest or the pin.
- Binary will not exec or reports the wrong version: the Depot copy is the only supported one. `muse version` should report 1.4.28-R10562.1; otherwise re-provision.
- Auth expired or revoked: `muse login` again and approve in the browser. Never substitute `META_API_KEY` or an OpenRouter key to keep going.
- Limit reached mid-task: stop, note `muse usage`, and resume after the displayed reset. Applying the `muse-code-everyday` queue recipe already holds automatic dispatch and leaves saved routes untouched; clearing it does not resume Muse.
- Platform other than Apple Silicon macOS: the pinned artifact cannot run; use the normal queue routes instead.

## Retire

Sign out inside Muse Code, remove `UDOS_HOME/toolchains/uengineering/muse-code-1.4.28-R10562.1-darwin-arm64`, and follow Sonic Depot's retention procedure for the 463 MB artifact. Preserve session data under `UDOS_HOME/runtime/engineering/muse-code` unless removal was explicitly requested. Binary upgrades follow the same rule: register the new versioned artifact in Depot, then update the pin and this Skill's version reference together.
