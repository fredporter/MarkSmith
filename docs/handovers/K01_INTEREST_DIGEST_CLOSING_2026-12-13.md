# K01/C13 — opt-in interest digest preferences (gap-closure pass)

Card: `fdf6b` K01 / C13 · "Persist opt-in interests and project preferences"
Date: 2026-12-13 · Branch: `main` (pinned base `4649eb4d`, no branch/worktree)
Plan: CP1–CP4 gap-closure of the bounded first pass shipped 2026-12-11
(`docs/handovers/K01_INTEREST_DIGEST_2026-12-11.md`). Operator decisions
D1–D7 were not answered in this round; the plan's recommendations were
taken: D1 execute cadence (Option B tick), D2 rolling period, D3 defer
mission field, D4 accept estimate labelling + enqueue deadline, D5 defer
Binder-projection UI, D6 close on this evidence (board flip is the
operator's), D7 confirm live board before creating any edge.

## What shipped

| Subtask | Commit | Content |
| --- | --- | --- |
| CP1 | `4820ec9e` | Budget honesty: `plan_digest` (all states) and `/limits` gain `estimated: true`, `estimated_bytes_per_item` (64 KiB) and `research_fetch_cap_bytes` pinned by test to `ResearchQueue.MAX_FETCH_BYTES` (2,000,000); planner skip reasons for network/storage say "estimated"; panel copy labels network/storage estimates with the per-item fetch ceiling. No cap behaviour change. |
| CP2 | `862c7f87` | `max_time_seconds_per_run` enforced as an enqueue-loop deadline in the run path; items past the deadline are recorded in `plan["skipped"]` ("per-run time budget reached while queueing"); `last_run_job_ids` matches what was actually enqueued. Clock behind module-level `_monotonic` for deterministic tests. |
| CP3 | `4e2bdfc6` | Unattended cadence: `run_digest_for_owner` extracted (shared by HTTP and tick, identical server-side guards); pure `digest_due` (rolling daily 24h / weekly 7d from `last_run_at`; manual/disabled/paused/malformed fail closed; missed runs catch up once on wake); `run_due_interest_digests` enumerates `load_identity().profiles` with per-profile failure isolation; hooked into `MaintenanceScheduler.run_cycle` beside `sync_due_connections` (standing-grant tick pattern, no new scheduler/store/allowlist). |
| CP3b | `58aeca68` | Panel copy: cadence is no longer "stored intent" — daily/weekly state their rolling unattended periods with a last-run line; intro rewritten. |

## Evidence

- Backend: `test_interest_profile.py` 13 passed (incl. estimate labelling +
  fetch-cap pin, `digest_due` matrix); `test_interest_api.py` 7 passed
  (incl. CP2 deadline partial-enqueue); `test_interest_cadence.py` 6 passed
  (tick runs once then no-ops, paused never enqueued, one profile's failure
  doesn't block others, missing Binder refused before enqueue, catch-up once);
  neighbours `test_maintenance_scheduler.py` 27 passed.
- Frontend: `InterestsSettingsPanel.test.ts` 3 passed (load+plan with estimate
  copy, run POST, pause-all); `vue-tsc` gate re-run in the final checks.
- Note: an intermediate CP3 draft raised `web.HTTPException(status=...)`
  (invalid aiohttp kwarg); status mapping now uses the specific HTTP classes
  (400/403/409) — all suites green after the fix.

## Honest ceilings / deferred (unchanged in kind)

- **Network/storage budgets are planner estimates** at 64 KiB/item. The
  K02-owned fetcher reads up to 2,000,000 bytes/job, so worst-case actuals
  (~20 MB for a 10-item run at the 5 MiB ceiling) exceed the estimates —
  now labelled everywhere instead of presented as hard budgets. Hard
  per-byte enforcement inside fetch stays K02-owned.
- **Time budget bounds the enqueue phase only** — it is not a fetch/summary
  deadline; ResearchQueue job execution keeps its own contracts.
- **Cadence runs on the maintenance tick of the process that hosts uCore**
  (rolling period from `last_run_at`, host-local now). No fixed local hour /
  weekday scheduling, no timezone field (D2 deferred).
- No conditional fetching/ETag (K02), no RSS/feed sources, no mission field
  (D3 deferred), no Binder-projection UI consumer (D5 deferred; API-only),
  no uFlow-workflow admission for digests (upgrade path if the tick proves
  insufficient).
- This pass closes the evidence for `fdf6b` subject to the operator's board
  flip (D6) and live-board confirmation (D7); `4a28b` umbrella closure
  follows its own rule (`98110` + `7e8b4` + `ec4f6` + `fdf6b` evidence).
