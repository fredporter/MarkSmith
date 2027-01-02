---
name: late-shift-rotation
lane: udos
owner: MarkSmith
version: 0.0.0
description: "Run authorised overnight work as a rotating set of verified batches, advancing past a blocked batch and carrying sync debt until each device catches up."
tier: any
task: late-shift-archive
max_input: 4000
output: batch-report
escalate_on: late-shift-halted
---

# Late shift rotation

## Set the rotation contract

- Record the authorised batches, their order, the cadence and the state file that carries the rotation between runs. One run does one batch, so a long night is many small verified landings rather than one large one.

- Keep write batches and report only batches distinct in the contract. A report only batch never merges, pushes code fixes or widens its own scope.

- State the approval scope per batch. Standing authorisation to commit and push one kind of batch does not cover another kind, a new repo or a destructive step.

- Record resource constraints the user set, such as local model first or no cloud grunt work, in the contract itself. A run that cannot meet them reports that instead of quietly substituting a route the user ruled out.

## Run one batch

- Pull first and check the tree is clean before editing. Report a dirty tree and leave it untouched rather than overwriting work that may belong to the user or another run.

- Pick the queued or thinnest item in the batch lane and finish that one item. Mark planned or unwritten entries as planned in place instead of padding them into fake depth.

- Verify with the checks that own the content, such as index rebuild, privacy and link checks, catalogue validity or the test suite. When a check cannot run on the host, say which one and what weaker check replaced it.

- Commit and push only where the contract authorises that batch, then confirm local and remote agree and the tree is clean. Leave the batch uncommitted and say so when approval is still owed.

## Sync and carry the debt

- After pushing, pull the same work on the other devices in the contract and report each device by name as synced, unreachable or out of scope. Silence about a device reads as synced when it is not.

- Keep an explicit sync debt list when a device is unreachable. Name the exact commits and report files it owes so the next run can clear the debt instead of rediscovering it.

- Check for a renamed host or a changed network name before calling a device asleep. A helper pointing at the old name fails exactly like a sleeping machine.

- Clear sync debt first when a device returns, before adding new work for it. Verify copied reports by hash and pulled trees by head commit, then say the debt is cleared.

## Handle a blocked batch

- Stop the batch cleanly when a safety check, permission or missing decision blocks it. Do no partial edits, verification scripts, commits or sync inside the blocked area, and record what remains queued.

- Ask the blocking choice once and record it as a pending decision in the rotation state. Re-asking the same choice on every run while the user is asleep turns autonomy into nagging.

- Advance the rotation to the next batch that can proceed and keep the blocked item at the head of its own lane. One blocked lane should not stall lanes that are authorised and able to run.

- Surface the pending decision once in the morning review or when the user is next active, with the queued work it unblocks. Authorisation for other batches never overrides the stop that blocked this one.

## Report the run

- Report the batch, what changed, the verification results, the commit or report location, sync state per device and which batch runs next. Keep counts honest about what was checked and what was not.

- Queue report only findings into the lane that owns the fix, with the evidence attached. A finding filed where no later batch will meet it is effectively dropped.

## Available connectors

- Use `muse.connector_search` to find other connectors and `muse.skill_search` to find related skills.

- If nothing here fits, look on the web for a maintained API or MCP server and set it up with [Custom Connectors and MCPs](/opt/muse/skills/custom-connector-setup/SKILL.md), or build a custom connector.

## Alternatives for better results

- Rotate to a report only audit batch when write batches are blocked or exhausted. Audits keep the night useful and queue tomorrow fixes without needing new approval.

- Shrink the batch when runs keep timing out or failing verification. A smaller batch that lands cleanly beats a larger one that leaves debt and half written state.
