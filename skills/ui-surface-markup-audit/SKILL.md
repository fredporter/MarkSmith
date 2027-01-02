---
name: ui-surface-markup-audit
lane: udos
owner: MarkSmith
version: 0.0.0
description: "Audit and fix a UI surface against its design recipe in batches, verifying every markup item on the rendered surface before claiming it done."
tier: deterministic
task: audit-markup
max_input: 6000
output: markup-batch-proof
escalate_on: rendered-item-fail
---

# UI surface markup audit

## Audit against one standard

- Read the project design recipe and layout rules before touching a surface. For MarkSmith surfaces that standard is the USX Recipe with GridCore layout rules, and it outranks habits from other surfaces. New reading pages also follow `docs/USX-PROSE-SURFACE.md`, `docs/USX-DISPLAY-RULE.md`, `docs/USX-CLICK-FLOW.md`, and `docs/UCORE-PROSE-PRESENTATION-STORY-FORM.md`. New Gridcore pages follow `docs/GRIDCORE-PAGE-RULE.md`.

- Audit the whole surface against that standard first, then fix in batches. Patching one markup note at a time drifts, because each note gets solved locally and the surface stops holding together.

- List every markup item the user left before starting. Keep that list as the checklist the batch is judged against, including items that turn out to need no change.

- Capture the identity of the element the user pointed at. Keep its route, component or selector, tag or role, visible text and size or bounds with the note, so the fix targets that element and not a neighbour.

- Trust the user over a feedback payload that disagrees with them. When a note labels a large button as an icon, re-derive the element from the rendered page before editing, and treat the payload itself as a bug to fix.

- Write the end state as a pair for each item. Name what must be present and what must be absent, such as icon toggles present and long buttons absent, so an inverted fix cannot pass as done.

## Fix the batch, not the note

- Check the route and shell around a component before changing the component. A redirect, a duplicate card declaration or a shell level control can make a correct component invisible or unreachable.

- Search sibling surfaces for the same pattern before fixing one instance. Apply the recipe the same way everywhere the pattern appears, or say plainly why one surface differs.

- Separate the states of each item while working. Applied and seen, applied but not yet seen, queued for a later pass and already correct are four different states, and a report that mixes them reads as done when it is not.

## Verify on the rendered surface

- Treat a merged pull request, a green build, a health check and a 200 response as evidence about code, not about what the user sees. None of them proves a change renders.

- Open or screenshot the actual surface at the address the user is looking at, after restarting whatever serves it. Check each checklist item there, including the click path the user described, not just the landing view. The shared click-flow is catalogue, then document, then edit, with collapsible panels moving left to right. Named readers are the side-reader after a card, and the fullscreen reader with a left sidebar. Presentation View advance is Enter, Space, arrow, or tap, with progress such as `3 / 12`. A Mode 7 library page is the Gridcore reader for the same markdown.

- Sweep every tab or sibling surface the item names and list the ones you checked. A dashboard pass does not close an item that also lives on other tabs, where the old pattern often persists.

- Verify both halves of each end state pair on the rendered surface. The new element rendering while the old one remains is a partial fix, and the old one removed while the new one is missing is an inverted fix.

- Stop claiming batches when the shell itself fails to load. A reload error on every page is a shell or served build fault to fix and recheck first, not a surface item to report around.

- When the user reports a change is not visible, believe the report and recheck the rendered surface before suggesting a cache refresh. Check the router, the restart, the served build and the cache in that order, and name which one was wrong.

- Run a basic geometry pass on the rendered surface at small, medium and large viewport widths before claiming any batch. Look for controls overlapping fields or text, empty boxes or containers with nothing in them, and content spilling past its viewport, since a shell toolbar can fit at desktop width while pushing its right hand controls entirely off screen on a phone. These are recipe basics, and the user should never be the first to see them.

- Screenshot verify geometry hits before reporting them. Clipped scroll containers produce overlap hits that are not real faults, and the screenshot separates a covered control from a false positive.

- Interact with the surface during that pass. Focus each input and check for a single focus line rather than a double highlight, and advance any stepped or tabbed state to confirm it moves instead of sticking. Passing end to end tests do not prove any of this geometry.

- Say which checks were visual and which were code only. A code audit cannot prove viewport, theme or state rendering, so leave those items open for the next markup pass by the user instead of closing them.

## Check the gate itself

- Audit the audit gate before trusting its count. Separate legitimate hits such as token definitions in theme files and variables that merely share a name with a banned pattern, and report the adjusted debt beside the raw count.

- Search for the patterns the gate cannot see, such as framework style bindings that never appear as a literal style attribute. A clean gate over the patterns it knows says nothing about the ones it misses.

- Check whether claimed gate rules are actually implemented and whether output truncates. A rule named in docs but absent from the script, or a hit list cut off part way, makes a passing run weaker than it looks.

- Run the strict gate on recently changed files as well as the full tree. Full tree debt shows where the surface stands, while the recent change run shows whether new work is adding to it.

## Report the batch

- Account for every markup item by name in the report. Give each one its state, applied and seen, applied but not yet seen, queued, or already correct with the evidence.

- Name the surface and address the user should open to check, and the one interaction that proves the main change. Do not make the user hunt through surfaces to find what changed.

- Carry queued items into the next batch explicitly. An item mentioned once as queued and never listed again is effectively dropped.

## Available connectors

- Use `muse.connector_search` to find other connectors and `muse.skill_search` to find related skills.

- If nothing here fits, look on the web for a maintained API or MCP server and set it up with [Custom Connectors and MCPs](/opt/muse/skills/custom-connector-setup/SKILL.md), or build a custom connector.

## Alternatives for better results

- Schedule recurring style enhancement runs against the recipe when the user approves them, with reports first and fixes behind the usual approval gate. Small narrow checks catch token, spacing and icon drift between markup passes.

- Ask the user to mark up one surface at a time and finish that surface before starting the next. A finished surface the user has seen beats small changes spread across many surfaces.
