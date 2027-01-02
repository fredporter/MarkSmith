---
name: space-reclaim-dedupe
lane: udos
owner: MarkSmith
version: 0.0.0
description: "Scan, reclaim, and archive duplicate files in approved tranches, proving restore before reporting space freed."
tier: deterministic
task: reclaim-space
max_input: 6000
output: reclaim-report
escalate_on: unapproved-tranche-or-wrong-store
---

Canonicalised from Muse custom skill `space_reclaim_dedupe` on 2 January 2027.

# Space reclaim and dedupe

## Scan before touching anything

- Measure where the space actually sits before scanning for duplicates. Split the total by store, such as files, mail and photos in one cloud quota, because the obvious store can be the small slice and the reclaim belongs elsewhere.

- Verify which account, remote and owner a scan belongs to before trusting its numbers. A remote pointing at a work account, a stray shared drive setting or a missing config section produces a confident scan of the wrong place or a failure that looks like an empty store.

- Scan read only first and group by content hash and size, never by name alone. Report groups, redundant copies and reclaimable bytes above a stated size threshold, and keep sub threshold and sync intentional copies out of the headline saving.

- Separate exact duplicates from near duplicate families. A family of dated snapshots needs a keep latest or keep named decision from the user, while exact duplicates need only a canonical choice, and mixing the two overstates what dedupe alone can reclaim.

- Flag copies that other work references before proposing them. Project internal asset folders, shared files owned by other people, sync trees and dataless placeholders each need their own decision or exclusion, because removing a referenced copy breaks the project even when the bytes survive elsewhere.

- Use metadata only for mail and message stores. Sizes, dates, senders and attachment hashes find the large and duplicated items without reading bodies, and the scan tool should have no delete path at all until a tranche is approved.

## Run approved tranches

- Work in tranches the user approves one at a time, largest groups first, with a stated cap for a pilot. A proven pilot earns the next tranche, and approval for one root or store never carries to another.

- Reverify every copy live from the scan manifest before moving it. Files change between scan and tranche, so hash each copy again and drop any group that no longer matches.

- Archive the canonical copy to a content addressed store and verify its hash there before any source moves. Nothing goes to trash on the strength of a copy that has not been read back and matched.

- Leave a reference stub where a consolidated copy lived when a person or project may look for it. Name the canonical location and the project it belonged to, so relinking is a lookup rather than a search.

- Move redundant copies to recoverable trash with uniquely named entries. Same basename copies overwrite each other in a plain trash folder, so prefix each with a short hash and counter and count the trash entries against the receipts afterwards.

- Never permanently delete in a reclaim tranche. Recoverable trash plus a verified archive is the end state, and emptying trash stays a separate decision for the user.

- Make large transfers resumable per item with a receipt written as each item lands. Measure real throughput on a small batch first, and when the route would take days, stop with the manifest and a resumable script ready for a faster route instead of starting a transfer that cannot finish.

## Archive originals without multiplying them

- Keep originals with the work while it is active, then sweep them to one local archive leaving a stub, rather than storing a second copy beside every project from the start. Originals are the paper trail, so removing them too early creates drift, while syncing them to every cloud copy wastes bandwidth and quota. State which copies never leave the local network.

- Let the archive build until space is actually needed, and monitor its size instead of cleaning on a schedule. When cleaning is needed, select by project, protect work still in progress, move the selected items to recoverable trash, and log what moved where.

- Hold the no duplicates rule inside the archive itself. When an incoming file already exists there by hash, reference the archived copy in the feed or stub and send the new copy to trash instead of archiving it again. Within one session keep the latest version and only the earlier versions with a stated use, versioned by date and time.

## Watch an expiring export

- Preflight the landing before the download window opens. Verify the destination mount and free space, create the destination folder and settle the authenticated route on the host that will hold the archive, including any sign in step only the user can do, so a ready notice is a start signal rather than the moment blockers are discovered. Record the expiry date and keep download links out of every record.

- Write the check completion contract into the watch job itself when you create it, and propose the exact wording for approval when an existing job needs it. A scheduled worker follows its job body, so guidance held only in a skill may never reach the run that needs it.

- Judge each watch check by whether it established the current state, not by whether the transfer finished. A check that confirms the export state, tests the destination and finds a known blocker unchanged is a completed check with carried debt, and its report opens by saying so. Report the blocker once and stay quiet on repeats, because marking every unchanged check failed buries a real change in routine failures. Transfer completion is a separate outcome.

- Escalate against the time the transfer and verification will take, not against the expiry date itself. Estimate duration from the export size and the measured route speed, and raise the blocker again while there is still time to act when the remaining window approaches that duration plus a margin. No source deletion happens at any point in the watch, and completion still waits for a hash manifest and archive test of every part.

- Recompute the remaining window whenever watch runs pause or are skipped, instead of assuming the cadence continues. Measure from when runs actually restart to the expiry, and if that leaves less than the estimated transfer and verification time plus a margin, escalate once naming the expiry, the restart time and the action that would still fit. Where skipped runs are not made up later, a quiet pause can consume the margin without any check failing.

## Prove and report

- Prove restore before reporting a tranche done. Restore at least the largest archived object, match its hash, and verify stubs present, consolidated paths gone, trash entries size correct and canonicals still in place.

- Report reclaimed bytes honestly, including that space frees fully only when trash empties and that placeholder copies reclaimed nothing. Give the running programme total across tranches beside the tranche figure.

- Keep receipts where later tranches will find them, one line per consolidated copy with its hash, source, canonical and trash location. A receipt filed away from the archive cannot support a restore months later.

- Name what was skipped and why, with the decision that would unlock it. Skipped project folders, shared files and unauthenticated stores are findings with an owner, not silent gaps in the total.

## Available connectors

- [Google Drive](/opt/hatch/connectors/google_drive/CONNECTOR.md) for quota, file metadata and checksums when reclaiming cloud file space.

- [Gmail](/opt/hatch/connectors/gmail/CONNECTOR.md) for message size and attachment metadata when mail holds the large slice of a quota.

- Use `muse.connector_search` to find other connectors and `muse.skill_search` to find related skills.

- If nothing here fits, look on the web for a maintained API or MCP server and set it up with [Custom Connectors and MCPs](/opt/muse/skills/custom-connector-setup/SKILL.md), or build a custom connector.

## Alternatives for better results

- Archive a whole snapshot family to the always on host and keep only the newest in the cloud when exact duplicates are a small part of the saving. The family decision often reclaims several times what dedupe alone does.

- Summarise old mail conversations into contact and topic records before reclaiming them when the user wants the history kept. A centralised summary preserves what mattered while the large attachments go.
