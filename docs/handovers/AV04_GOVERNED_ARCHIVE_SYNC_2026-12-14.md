# AV-04 · Governed recurring archive sync — handover evidence

Base: `9b239c9b139ca3486e0c407ced13cf56d2133de3` (clean, `main`, primary checkout).
Commits this round: `9d472c87` (CP1+CP2), `b02bfb9e` (CP3+CP4), plus the CP5
wiring commit. No branch, no worktree, no push, no PR, no deployment, no live
cleanup or publication. Fixtures only.

## Changed paths

| Path | What |
| --- | --- |
| `backend/app/services/archive_sync.py` | Policy/run/checkpoint engine (single flight, pause/revoke re-read per item, storage admission at admission + checkpoints, bounded exponential backoff, offline replay, `sync` vs `sync_archive`, git dirty/conflict preservation) |
| `backend/app/services/system_notifications.py` | Durable deduplicated System notifications (profile+workflow+reason episodes, ack ≠ resolve, verified-recovery resolution, allowlisted deep links with System-page fallback) |
| `backend/app/services/archive_index.py` | Git-backed versioned archive index (commit, paths, sizes, sha256, restore locators, digest), Actions-style validation, injected push/readback (fixture bare remote default), Binder pilot: SPOOL seal → index → push/readback → fresh-checkout byte-for-byte restore |
| `backend/app/services/space_recovery.py` | Separate Mac space recovery: preview (placeholders = already evicted, Depot/archive categories refused) and explicit authorized Remove Download with verified-restore evidence, re-hash before removal, restart-safe batch state, before/after filesystem free space |
| `backend/app/api/archive_sync_api.py` + `routes.py` | Profile-scoped policy/run/notification endpoints (pause/resume/revoke/run-now/run-due, ack/resolve with verified evidence) |
| `backend/app/services/maintenance_scheduler.py` | Archive-sync cadence rides the existing scheduler tick (no second scheduler); failures are logged, never raised into the cycle |
| `backend/tests/test_archive_sync_av04.py` | 10 fixture tests (see below) |

## Tests run (exact commands, from `backend/`)

```
.venv/bin/python -m pytest tests/test_archive_sync_av04.py -q -p no:cacheprovider
# 10 passed in 0.63s
.venv/bin/python -m pytest tests/test_preservation_gate.py tests/test_spool_package.py tests/test_storage_health_snapshot.py tests/test_workflow_gate_a.py -q -p no:cacheprovider
# 53 passed
.venv/bin/python -m pytest tests/test_maintenance_scheduler.py tests/test_vault_sync.py tests/test_workflow_run_control.py tests/test_workflow_run_durability.py -q -p no:cacheprovider
# 47 passed
python3 scripts/check_home_path_policy.py   # Home path policy: OK
```

Coverage highlights: overlapping wakes admit one run and supersede the
second; pause/revoke stop cleanly (and a revoked terminal run is recorded);
sync mode captures no history; offline remote failure schedules bounded
backoff (30 s → 60 s … capped 3600 s) and resume re-captures only the
uncheckpointed item; remote readback mismatch is a conflict, never an
eviction; storage denial blocks at admission/checkpoint with source bytes
intact; notifications dedupe by episode, external deep links fall back to
`/system`, ack is not resolve, a succeeded run resolves with evidence, and
records survive a fresh store instance; git index + bare-remote
push/readback verifies before `eviction_authorized`; dirty git paths block
eviction and are preserved; the Binder pilot restores 3 files byte-for-byte
from the sealed SPOOL package alone; Remove Download refuses without
explicit authorization/evidence, leaves `.icloud` placeholders, and records
before/after free space (filesystem delta honestly 0 under a fixed probe).

One real defect was found and fixed by the fixture run: the single-flight
claim held the store lock across `put_run()`, deadlocking the running
thread's checkpoint. The claim now releases the lock before writing the
superseded record.

## Remaining gaps (explicitly not proven this round)

* Live GitHub ad a private account: push/readback ran against a local bare
  `file://` remote fixture; Actions upload with explicit grants and
  `actions/upload-artifact` evidence remain adapter work blocked on a live
  authorized destination.
* Live iCloud Remove Download on macOS: the placeholder semantics are
  fixture-proven; a real signed-in iCloud folder needs its own reviewed
  round (no live data touched here).
* Provider sync (AV-03 surfaces in uCoreMac/uCoreLinux/uCoreGoo): unchanged;
  their adapters plug into the injected `remote` callable.
* Frontend System-surface rendering of the new notifications: the API is
  complete; the Vue panel wiring is follow-up work outside this checkpoint.
* `vue-tsc`: no frontend files changed this round, so no type-check was run.

## Rollback

Revert the three AV-04 commits (`9d472c87`, `b02bfb9e`, CP5) — each is a
self-contained addition with no migrations or schema changes to existing
stores; the routes and scheduler hook are additive and disappear with the
revert. Durable JSON state under `UDOS_HOME/runtime/archive-sync/` and
`UDOS_HOME/runtime/system/notifications.json` can be deleted without
affecting Vault history, which remains authoritative in AV-01 form.
