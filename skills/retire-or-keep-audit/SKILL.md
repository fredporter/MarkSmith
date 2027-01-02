---
name: retire-or-keep-audit
lane: udos
owner: MarkSmith
version: 0.0.0
description: "Audit repos, modules and features for keep, merge or retire decisions, scoping every removal to the surface the user named before anything is stripped."
tier: any
task: retire-or-keep
max_input: 8000
output: disposition-report
escalate_on: scope-or-approval-needed
---

# Retire or keep audit

## Map before judging

- Inventory what exists before recommending a disposition. Record size, last real use, running agents or services, live references and the config that wires each item in.

- Separate runtime use from mentions. A tool named in docs, a config file owned by another repo, or a service running under its own agent is not evidence the item under audit uses it.

- Read the item's own README, spec or design notes before calling it dead. A deliberate module with a stated purpose is a keep candidate until its purpose is weighed, even when it is not used yet.

## Scope every removal

- State the surface a removal applies to in the proposal itself. Removing a feature from one app, menu or runtime says nothing about the same idea living elsewhere.

- Ask whether a removed capability needs a standalone or manual home before treating the concept as gone. Removal from an automated runtime and removal everywhere are different decisions.

- Keep the kinds of removal distinct. Hiding a surface, disabling an agent, archiving a repo, trashing files and deleting data each need their own explicit call.

- Confirm scope before extending a removal to a second surface, repo or product. Approval for one strip does not carry to the next.

## Present the disposition

- Give each item one disposition with its evidence. Use keep, merge into a named home, retire, or nice to have if it earns its keep.

- Name the test an unproven item must pass to stay, such as a named workload or a quality bar. Unproven alone is not a retire verdict for something the user deliberately built or likes.

- Order the next steps the way you would do them and stop at the decision the user owns. Carry out the approved step without re-asking it, then present the following step fresh.

## Verify the strip

- Check live state after a removal. Confirm the remaining services answer their health checks and the removed routes or agents are gone only where the scope said they should be.

- Watch for old paths, folders or agents reappearing after a rename or strip. That means a stale reference remains in code, config or a launch agent.

- Report remaining references honestly and say which are intentional history. Never report a surface clean from memory when a live check was not possible.

## Available connectors

- Use `muse.connector_search` to find other connectors and `muse.skill_search` to find related skills.

- If nothing here fits, look on the web for a maintained API or MCP server and set it up with [Custom Connectors and MCPs](/opt/muse/skills/custom-connector-setup/SKILL.md), or build a custom connector.

## Alternatives for better results

- Disable before deleting when the cost of keeping an item is low. A disabled agent or archived repo can be revisited, while deleted data cannot.

- Fold a small item into its natural neighbour instead of retiring it outright when the capability is still wanted in one place.

- Revisit nice to have items against the test named for them on a set date, rather than letting them drift into permanent must haves.
