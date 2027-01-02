---
name: setup-story
lane: udos
owner: MarkSmith
version: 0.0.0
description: "Guide manual setup as a step by step story with the exact entry for each step and a live proof at the end, when setup cannot be fully automated."
tier: deterministic
task: run-setup-story
max_input: 4000
output: step-proof
escalate_on: missing-secret-or-human-tap
---

# Setup story

## When to use a story

- Reach for a setup story whenever setup cannot be a fully automated installer. That covers steps that need a GUI session, a system permission, a keychain or secret store write, or an entry only the user can supply.

- Offer the story before handing over a block of terminal commands. A pasted sequence with several prompts is where entries get swapped, skipped or typed at the wrong prompt.

- Build the story into the product surface or a local browser page when the setup will recur. Keep a written story in the repo docs when a tool is not warranted yet, and link it from the readme.

## Preflight the target

- Check the effective state on the target before writing steps. Read the running config rather than the config file alone, such as effective SSH allow lists and listening ports, existing named items on that host and account, and the seed paths and schema versions actually installed.

- Separate GUI only steps from command line steps during preflight. A toggle that needs a desktop session or full disk access will fail over SSH no matter how exact the command is, so it belongs in the story as a manual step from the start.

- Treat a blocked seed or readiness step as a bug in the check before treating it as missing data. Look for the check pointing at a path the install does not use, or a validator that only accepts an older schema version than the one installed.

## Write each step

- Give one step at a time, with the exact thing to enter, where to enter it, and what the user should see when it worked. Doing the setup should also be using the feature for the first time.

- Name the value in the words the source uses, such as the account username rather than an email address, when the two differ. Most failed entries are the right value in the wrong form.

- Say whether redoing a step is safe before the user starts. When storing again overwrites cleanly, say so, so a mistake is a retry and not a worry.

- Keep secrets out of chat and terminal history. Route secret entry through a hidden prompt or the story page straight into the secret store, and never ask the user to paste a secret back as proof.

- Include the variable sheet or config the setup seeds, with the few values a new user is expected to edit. Show one edit taking effect as part of the story, so the sheet is understood rather than just installed.

## Build the story surface

- When the story lives in a product surface, label the tab Setup and title the content Setup Steps, with the total number of steps still to complete shown in that title area. Update the total as steps complete, so the count the user sees always matches the work left.

- Keep step numbers out of step titles. Show progress separately from the title, so renumbering after a step completes never leaves a stale number baked into a heading.

- Give each step a single viewport in the project story template, USX story templates for MarkSmith surfaces. One step fills the view, the next replaces it in place, and nothing in the flow opens a new page.

- Put the actual setup in the story page. The field, picker, toggle or verify control for the step lives on that step. A step that only describes setup happening elsewhere is instructions, not a story.

- Load the first outstanding step ready on the landing page. Clicking Setup lands the user on that step with its entry ready to use, with no start button, terminal command or extra navigation in between.

- Link out only to fetch what the step needs, and make it a button to the exact settings page, such as an API key page in the source service. Naming a settings path without a button leaves the user hunting, and the entry itself still happens back in the story.

- Test the progression, not just the rendering. Click through every step, complete one out of order where the story allows it, and check the story advances, renumbers and reaches a clean zero step state instead of sticking on the last or a completed step.

## Prove it live

- End the story with a proof step that exercises the real path, such as a whoami check, a search and a draft first write. Report the result on the same surface where the entry happened.

- Make errors specific enough to act on. Include the status and error code from the service, and check whether a failure sits in the entry, the route or a firewall rule before asking the user to re-enter anything.

- Verify each stored or created item by reading it back through the normal path on the target host and account, without printing secret values. The user tapping done is a claim to verify, not proof, so check the exact name including spaces and punctuation, count what is stored against what the story promised, and separate a sync delay or wrong device from an item that was never created.

## Fold the fix into the installer

- Turn every manual fix discovered during a live setup into part of the installation process in the same pass. An allow list entry, a licence agreement, an admin only removal, a browser extension sign in or a named shortcut that only exists in chat history will block the next host the same way.

- Give the installer four matching views where the product supports it. A dry run plan that lists each step as automatic or manual, an idempotent apply that never overwrites user data, a check that proves each step live, and the story that carries the manual steps with exact entries.

- Put identity choices the user makes during setup into the story as fields, such as a space name or theme pack. Save the choice with the other answers and show it in the review step so the installed result matches what the user picked.

## Hand over

- Never present a manual item as a bare done choice. When a queued item needs the user's hands, give the detailed steps with it, what to open, the exact files or values involved and where they go, and assume the item is unseen unless the user has completed it before.

- Offer the route where you do it yourself alongside the manual route when access allows it, such as the user forwarding a shared link or file for you to fetch and place. Let the user pick the route instead of assuming they will do it manually.

- Hand over the one place the story starts. In a product surface that is the Setup tab, with the first outstanding step already loaded. For a standalone local page it is the single link or command that starts it, plus how to stop it when done, and that starting step should be the only terminal step left.

- Consolidate overlapping installers and stories into one path. Two setup routes for the same product will drift, and the user will follow the stale one.

- After a successful run, record which steps still needed the user and which could be automated next. Shrink the story over time instead of letting it grow.

## Available connectors

- Use `muse.connector_search` to find other connectors and `muse.skill_search` to find related skills.

- If nothing here fits, look on the web for a maintained API or MCP server and set it up with [Custom Connectors and MCPs](/opt/muse/skills/custom-connector-setup/SKILL.md), or build a custom connector.

## Alternatives for better results

- Automate the step entirely when a supported installer, API or connector can do it with approval from the user. A story is for the steps that genuinely need hands, not a substitute for automation that exists.
