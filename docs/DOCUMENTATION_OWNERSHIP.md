# Documentation ownership and publication

Edit product documentation in its owning repository. Publish reviewed
snapshots through the edition pipeline. Reorganised 2026-12-28 to the
Swiss-army vision ([VISION.md](VISION.md)); full old -> new map in
[MOVE-LOG-2026-12-28.md](MOVE-LOG-2026-12-28.md).

## Rules

1. General/user docs: owning repo `docs/` root or `docs/guides/`, clean
   and current.
2. Specs are contracts, separated from notes: indexed from
   `docs/specs/README.md` (MarkSmith) or the module docs index.
3. Developer notes (handovers, sprints, audits, ledgers, verification)
   live in `docs/developer-notes/` of the repo they belong to.
4. A doc about another module belongs in that module's repo; the old
   location keeps a redirect stub. Nothing is deleted in a move.

## Ownership

| Material | Owning repo |
| --- | --- |
| Vision, binders/missions, Documentation reader, USX, MCP, vault/workflow | MarkSmith `docs/` (+ `docs/guides/`) |
| Secret Store, standalone companion, snacks system spec, Popcorn, bridge | SnackMachine `docs/` |
| Feeds, CogSend/push-only social, media slots, role & boundary | FeedMaster `docs/` |
| Snack catalogue, boundary, inventory | SnackMachine `docs/` |
| Grid/teletext, GridUI rendering contract, grid algebra | uCode `docs/` |
| Distribution, Sonic host ops, CmMint, Depot, pathway | SonicScrewdriver `docs/` |
| Clean-edition publishing | PublishSmith `docs/` |
| Per-Space social config sheets | CogSocial `docs/` |
| Home server/console product | HomeNook `docs/` |
| Groovebox product | Groovebox `docs/` |
| WordPress dev engine (manual-only) | wp-operations `docs/` |
| Published knowledge library, layering/contribution spec | global-knowledge (`docs/specs/`, shelves) |
| Local-model shim | OllamaAddon `docs/` |

The Documentation reader uses the owning repositories directly.
Published output carries its source path, revision and canonical
destination; apply editorial changes upstream and rebuild the edition.
