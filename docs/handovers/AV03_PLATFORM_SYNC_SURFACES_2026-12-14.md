# AV-03 - Mac, Linux and Google/Android sync surfaces - handover evidence

Base: `039709eb0848af2ef5ebe611996554207bc14ab5` (clean, `main`, primary
checkout). Commits this round: `cee0e1bf` (CP1), `3c55e070` (CP2),
`d71e4343` (CP3), plus this handover. No branch, no worktree, no push,
no PR, no deployment, no live cleanup or publication. Fixtures only.
Scope note: this round implements the shared connector contract in
**uCore only**, per the round instruction not to edit outside this
repository. The owning adapter repos (uCoreMac, uCoreLinux, uCoreGoo)
plug into these shapes in their own rounds.

## Changed paths

| Path | What |
| --- | --- |
| `backend/app/services/platform_sync.py` | Shared AV-03 contract: stable profile-scoped ids, capability gaps (explicit, remedy-required), merge/conflict rules, both modes, observation-vs-verification, Mac monitor qualification, Documents-to-Binders preview, Linux parity fixtures (Drive/Firefox/Thunderbird), Mac-first onboarding gate |
| `backend/app/services/system_health.py` | `platform` block on the one health snapshot: available space, archive growth, recovery status, held reason; provider quotas kept separate and unsupported |
| `backend/app/services/system_notifications.py` | `resolve_deep_link`: profile-scoped internal links; expired/foreign run/policy targets fall back to `/system` |
| `backend/app/api/archive_sync_api.py` | `GET /api/platform/connector-contract`, `GET /api/system/notifications/{id}/link` |
| `frontend-vue/src/surfaces/system/SyncHealthPanel.vue` (+ test) | System Advanced-tab panel: health snapshot, open failed/blocked jobs, ack, deep-link with System-page fallback; wired into `SystemSurface.vue` |
| `backend/tests/test_platform_sync_av03.py` | 10 fixture tests (8 CP1 + 2 CP2) |

## Contract semantics (proven by fixtures)

- Stable ids: same provider record + owner + profile replays to the same
  id; another profile/owner isolates. Duplicate replay = `unchanged`.
- Merge: newer revision updates; same-revision divergence conflicts and
  preserves both sides; offline queues with the same id; incomplete
  scans hold records and never infer missing/deletion; unsupported
  capabilities report with a remedy.
- Observation is metadata: placeholder/observed states never claim
  provider sync; only a remote readback digest match verifies.
- Mac monitor qualification and Documents preview classify files,
  packages, placeholders, unsupported types and duplicate candidates;
  preview copies nothing.
- Linux parity: Drive folder, Firefox HTML and Thunderbird `.eml`
  fixtures parse to stable-id records; absent sources are named gaps.
- Onboarding: one free Gmail + one free GitHub account required; archive
  additionally requires a user-owned *private* GitHub vault remote and a
  sealed destination (visible iCloud Drive archives or Google Drive);
  live checkout stays local; offline/quota block only the archive leg.

## Tests run (exact commands)

```
cd backend && .venv/bin/python -m pytest tests/test_platform_sync_av03.py tests/test_storage_health_snapshot.py tests/test_archive_sync_av04.py -q -p no:cacheprovider
# 25 passed
cd frontend-vue && ./node_modules/.bin/vitest run src/surfaces/system/SyncHealthPanel.test.ts
# 2 passed
cd frontend-vue && ./node_modules/.bin/vue-tsc --noEmit
# exit 0
python3 scripts/check_home_path_policy.py   # Home path policy: OK (final check below)
```

## Remaining gaps (explicitly not proven this round)

- Live adapters in uCoreMac/uCoreLinux/uCoreGoo (Apple Mail/Notes/
  Contacts/Reminders/Safari, Linux Drive/Firefox/Thunderbird hosts
goo Drive/Gmail/Contacts/Tasks, Android staging): the contract,
  health block and deep links exist in uCore; adapter wiring and live
  qualification with disposable accounts are owning-repo rounds.
- Live iCloud Remove Download and a real signed-in iCloud/Google
  destination: fixture-proven semantics only (AV-04 carried the same gap).
- GitHub Actions upload with explicit grants: adapter work, blocked on a
  live authorized destination.
- Linux host boot/qualification and macOS permission prompts: host
  actions, out of fixture scope.

## Rollback

Revert `cee0e1bf`, `3c55e070`, `d71e4343` (and this handover). Each is
additive: new service module, added snapshot key and routes, one new
panel. No migrations or schema changes to existing stores; AV-01 Vault
history and AV-04 archive-sync state are untouched by the revert.
