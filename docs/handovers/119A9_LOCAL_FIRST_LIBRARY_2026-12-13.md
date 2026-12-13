# [119a9] uDOS local-first library and spatial delivery — handover

13 December 2026 · bounded Gate 0/1 verification-and-gap-closure pass on
`main` (baseline `7414cf1`). Plan: `docs/plans/LOCAL_FIRST_LIBRARY_DELIVERY.md`
(status addendum 2026-12-13). Board amendment:
`docs/plans/UCORE_BACKLOG_DELIVERY_ORDER_2026-12-02.md` (Amendment
2026-12-13, `119a9`). No branch/worktree; one checkout throughout.

## What shipped (commit per checkpoint)

| CP | Commit | Subtask | Acceptance (all green in-round) |
| --- | --- | --- | --- |
| 1 | `3c87b519` | S1 shared fixture + path hygiene | `test_spatial_tap`, `test_feed_uflow`, `test_publish_binder` on `backend/tests/fixtures/local_first/fixture.json`; `check_home_path_policy.py` exit 0 |
| 2 | `d3eb020e` | S2 scoped typed library | `test_catalogue_is_profile_scoped` (two profiles, forged-scope ignored, generic missing); `test_reference_catalogue`, `test_api_library_references`, `test_library_index` green |
| 3 | `918dbac6` | S3 tap join + Spool + durable handshake | restart still denies revoked peer/replayed nonce; `read_spool(search=spool_receipt)` finds the tap; replay/denied taps not spooled |
| 4 | `f377a089` | S4 Feed→Binder→Tomb slice | `test_local_first_slice.py`: review-only RSS → topic catalogue hit → promote once (retry = same task) → tap resolves waypoint+binder → Tomb with no `private_author_key`/absolute paths, relative links intact |
| 5 | this commit | S5 browser + S6 closeout | `vue-tsc` exit 0; Playwright `e2e/local-first-library.spec.ts` 4/4 (intercepted fixtures); docs/capability gates |

## Operator decisions taken in-round (board flips still owed)

- Q1 record-edges-only + semantic reclassification (physical move = rejected option B); confirm `98110`/`791b3`/`2c647` live columns before creating edges; checkpoint-release inclusion in `05a9a` is the operator's call.
- Q2 `reference_catalogue` is the typed-projection owner (AV-02), not `library_index`.
- Q3 references search/resolve/rebuild are session-profile-scoped (own scope + `public`; Wizard additionally reads legacy `user` rows; client `scope` honoured only inside entitlement). File-FTS `/api/library/search` deliberately left as-is.
- Q4 repo-canonical test fixture; the live-pilot Shared copy is operator-installed. Rollback: delete `$UDOS_HOME/data/spatial_taps.sqlite3` + Tomb output + the Shared fixture; Spool is append-only.
- Q5 Wizard fixture pilot kept; private front-matter now stripped **before** compile.
- Q6 Spool taps: accepted-only, one entry per first-accepted tap.
- Q7 intercepted-fixture Playwright sufficient for this pass; the live desktop browser pass (20 Nov, still pending) remains operator evidence.
- Q8 broken root `tests/test_library_index.py` → skip-with-rationale stub.

## Deferred (not qualified — global `qualified: False` unchanged)

Gate 3 (live RSS qualification, Drone/Google Tasks reads, `udo.guide`/`udo.place` preview + mock receipts, WordPress/Quartz/Jekyll beyond existing paths, uCode Local parity, BBC BASIC OSCLI host callback) and Gate 4 (Hex enrolment, tap-triggered Hex, Crypt/Drone lifecycle) stay behind `ec4f6` K03 / `2c647` K14 / `a46e5` K09 / `791b3`. Also deferred: real NFC hardware/radio/enrolment (AV-03), GridCore-coordinate waypoints and nearby search (after `79cd1`), durable waypoint/marker store + CRUD UI, packaged offline reader (`40b08`).

## Edge list (≡ backlog amendment)

After `119a9`: none hard (slice is the predecessor). `119a9` is After:
`f919b`, `9a836` (satisfied-by-code); Gates 3–4 only: `ec4f6`, `2c647`,
`a46e5`, `791b3`; soft: `a80a9`, `79cd1`, `40b08`, `60bc8`. Successors:
`15a98` (soft), `05a9a` (hard iff in checkpoint release), `a7e78` (soft).
No edge: `94e2c`, `dff49`, `f1185`, `55528`. No board rows moved.
