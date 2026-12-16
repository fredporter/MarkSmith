# Snackbar as a standalone product

Direction set 2026-12-16. Snackbar separates from MarkSmith core into its own local product.

## Standalone scope

- Apple Notes, Reminders, Calendar, Email -> Obsidian/markdown sync (per-binder collections, explicit selection).
- Clipboard management (Popcorn menu, local history, concealed/transient entries skipped).
- Sync state surface: `GET /api/snackbar/sync`, MCP tool `snackbar.sync.get`.
- 100% local: no cloud account, no Google adapter (uCoreGoo archived), Apple platform + Shortcuts + Apple Intelligence.

## With MarkSmith

- MarkSmith consumes Snackbar sync for binder tasks/contacts/notes; Muse layer assists/operates via MCP scoped tools.
- SnackMachine remains catalog/install; Snackbar owns sync engine and clipboard.
- uCoreMac Apple PIM pieces fold into Snackbar; uCoreMac archived.

## Extraction sequence

1. Inventory Snackbar code in MarkSmith backend/frontend; mark core vs product boundaries.
2. New repo `Snackbar`; move sync engine, Popcorn, clipboard with history.
3. MarkSmith depends on Snackbar via MCP/HTTP contract only; no shared mutable state.
4. Qualification: disposable Reminders list + Contacts group round-trip (K04) before Operate mode.
5. Locations/preferences per system locations spec (Vault/Shared/Public, Preferences/User).

## Guardrails

- Read-only snapshots until collections marked writable; conflicts to review, never silent overwrite.
- Contacts pull-only until qualified; mail Message-ID limits documented.
- No hidden folders for user content/config.
