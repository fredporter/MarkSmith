---
name: owning-system-diagnosis
lane: udos
owner: MarkSmith
version: 0.0.0
description: "Check the system that owns the state before calling work blocked, missing, unconnected or asleep, then land queued work when access returns."
tier: any
task: diagnose-owner
max_input: 4000
output: owner-and-next-check
escalate_on: owner-unreachable
---

# Owning system diagnosis

## Name the owner before the verdict

- Identify which system owns the state in question before calling anything blocked, missing or unconnected. A social workspace, scheduler, secret store, binder and device each keep different parts of the truth.

- Treat an empty adjacent store as a clue, not proof. Credentials entered in an app dialog can live encrypted in that app database while a separate secret store looks empty, and the connection can still be active.

- Check inside the owning system itself. Read its accounts or workspaces, active flags, last scheduler tick and last successful run before asking the user to set anything up again.

- Separate the possible states in your report. Not set up, set up in another store, set up but stale and blocked by permission need different fixes, and only the last one is blocked.

- Fix any story, record or checklist that encoded the wrong diagnosis in the same pass. A corrected call that leaves the old setup steps standing will send the user through work that is already done.

## Split reachability into layers

- Check a remote machine layer by layer. Device presence, network path, SSH authentication, service port and app route can each fail while the others work.

- Say the machine is asleep only when the evidence points there. When one layer fails, name that layer and the exact check that failed instead of naming sleep as the cause.

- Weigh signs the user is active on the machine. A message sent from it or a surface they are looking at outranks a failed SSH path as evidence about whether it is awake.

## Queue work and land it on return

- Record approved work that cannot land yet as an ordered queue. Keep the approval scope, the trigger that unblocks it and the verification each item needs.

- Land the queue in order when access returns, before offering new work. Report each item as landed, held or failed, with the check that proves it.

- Carry the queue across chats and summaries until it lands. Work mentioned once as queued and never listed again is effectively dropped.

## Report what you checked

- Name where you checked and what you found there. A verdict without its source cannot be weighed against the next conflicting signal.

- Correct an earlier wrong call plainly and say what changed the picture. Then continue the original task from the corrected state instead of restarting setup.

## Available connectors

- Use `muse.connector_search` to find other connectors and `muse.skill_search` to find related skills.

- If nothing here fits, look on the web for a maintained API or MCP server and set it up with [Custom Connectors and MCPs](/opt/muse/skills/custom-connector-setup/SKILL.md), or build a custom connector.

## Alternatives for better results

- Prefer the owning system read only status and history views over its config screens. They show whether work is running without risking a change to a setup that already works.
