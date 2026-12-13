# E1 `[d37f8]` — Mail census: classify and collate, delete nothing

Card `d37f8` · 2026-12-13 · pinned base `756223d7859acff94c87374aed014381439248ea`.
Engine checkpoint `f4a5c4491ec9f89508b21469a3d8846130ff48fc` (the next commit
adds this handover). Local `main` only; nothing pushed, no PR, no branch, no
worktree. No mailbox was read, moved, trashed or deleted.

## What was already on `main`

`backend/app/services/email_triage.py` (`census()`, `triage_file()`,
`write_collation()`, schema `ucore.email.triage/1`), CLI
`scripts/email_triage.py` (`--eml-dir`/`--eml-file`/`--out`/`--json`), and 12
tests in `backend/tests/test_email_triage.py` (engine commit `3dedc7e`). The
engine is read-only by construction: it reads `.eml` bytes, classifies into
`invoice`/`confirmation`/`report`/`stats`/`notification`/`noise`/`personal`,
detects `period` (daily/weekly/monthly/quarterly/annual) and `scope`
(part/whole), and writes text-only JSONL (attachments named, never embedded).
`host_pim.archive_apple_mail()`/`flag_apple_mail()` were never called.

## Gaps closed in this round (S1+S2, commit `f4a5c449`)

- S1 — `census()` in `backend/app/services/email_triage.py` now also returns:
  `redundant_list` (uid, sender, subject, received, `received_iso`,
  `size_bytes`, `redundant_reason` for every redundant record); `by_sender`
  (full sorted list, count+bytes); `by_age` buckets (`<30d`, `30-90d`,
  `90-365d`, `>365d`, `undated`) parsed from the `Date` header via
  `email.utils.parsedate_to_datetime`, with an ISO `received_iso` on each
  record; `by_class_sender` and `by_class_age` (bytes by class and
  sender/age); `reports_by_period_scope` (count+bytes per
  `"<period>/<scope>"` for class `report`, `None` → `unknown`); and
  `recoverable` kept as two separate numbers (`redundant_bytes`,
  `noise_bytes` — never summed). Existing keys (`by_class`, `redundant`,
  `top_senders`, `records`) unchanged. New tests pin each aggregation and the
  cross-foot invariants (age buckets = messages = `by_class` counts =
  `by_sender` counts; period-scope counts = report count).
- S2 — `scripts/email_triage.py`: `--report-out PATH` writes the full report
  JSON (complete `redundant_list`); `summarise()` adds recoverable, age and
  period×scope lines. Default `--json` behaviour unchanged (records truncated
  to 20 on stdout only).


## Census run (S3) — fixture export, mailbox still gated

No operator `.eml` export exists in this checkout and `~/Library/Mail` remains
TCC-blocked (`Operation not permitted`), so the honesty boundary of this card
is recorded plainly: the run below is over a deterministic 6-message fixture
export created for this round, **not** the operator mailbox. The real-mailbox
pass stays gated on S0 (Full Disk Access, Apple Mail automation consent, or an
operator `.eml` export under `$UDOS_HOME/runtime/mail-census/export/`).

Run (read-only; export hashed before/after, all 6 files `OK` — zero messages
moved, trashed or deleted):

```
python3 scripts/email_triage.py --eml-dir $UDOS_HOME/runtime/mail-census/export \
    --out $UDOS_HOME/feed/collation \
    --report-out $UDOS_HOME/runtime/mail-census/report.json
```

Aggregate results (fixture; subject-level detail stays in the `$UDOS_HOME`
report/JSONL only — this handover carries aggregates only, D4):

| Class | Messages | Bytes |
| --- | ---: | ---: |
| report | 2 | 525 |
| noise | 1 | 294 |
| notification | 1 | 291 |
| personal | 1 | 262 |
| invoice | 1 | 259 |
| **total** | **6** | **1,631** |

- Redundant: 1 message, 291 bytes — reason `event date passed (2026-11-05)`.
- Recoverable (reported separately, never summed): redundant 291 bytes;
  noise 294 bytes.
- Reports by period×scope: `daily/unknown` 1 msg / 260 bytes;
  `monthly/part` 1 msg / 265 bytes.
- Age: all 6 messages `<30d` (1,631 bytes); other buckets 0.
- Top sender by bytes: `shop@example.com` 4 msg / 1,110 bytes.
- Collation JSONL for feed/spool: `$UDOS_HOME/feed/collation/`
  (`mail-collation-<UTC stamp>.jsonl`, text-only, one record per message).

Before/after manifest:
`$UDOS_HOME/runtime/mail-census/export-manifest-before.sha256`
(`shasum -a 256 -c` clean after the run; export dir still holds exactly 6

## Board placement (unchanged — record edges, move no rows)

`d37f8` stays at Act 16. Edges per
`docs/plans/UCORE_BACKLOG_DELIVERY_ORDER_2026-12-02.md` (lines 1288, 1418–1422):
`d37f8` **After `233d0`** (soft-evidence, satisfied-by-code when `233d0`'s
collection definition lands — E1/E2 consume it; physical order is lane order,
not dependency truth); `e62b9` E2 **After `d37f8`** (soft — E1's collation is
sender evidence for E2); Plan closeouts `dff49`/`f1185`/`15a98`/`05a9a` **After
`d37f8`** (soft evidence consumers only). Explicit non-edges: not After `94e2c`
(Cronova cutover), not After `791b3` unless a scheduled census is later
claimed, not After `55528` AV-03 (live-pilot qualification lives there), no
hard edge to `f919b` (merge already an ancestor of `main`). No surrounding Act
row (`4f52c` Act 15, `e62b9` Act 17, `98110` Act 18) moved.

## Decisions still operator-owned (not taken here)

- D1 — Mailbox source for the real pass: `.eml` export (recommended) vs.
  Full Disk Access for a direct `~/Library/Mail` reader (new code).
- D2 — If direct read is wanted: JXA snippet limits of
  `host_pim.intake_apple_mail()`, or defer live reading to `uCoreMac`/`55528`.
- D3 — Account(s)/folders, whole mailbox vs Inbox only, any date floor.
- D4 — Evidence privacy: aggregates only committed (this handover); full
  redundant list stays in `$UDOS_HOME` report/JSONL.
- D5 — "Recoverable" definition: redundant-only vs redundant+noise (reported
  separately here; summing is a stated decision, not a default).
- D6 — Export location/retention under `$UDOS_HOME`; who deletes the raw export.
- D7 — Phase-result path: `$UDOS_HOME/runtime/rounds/d37f8/d37f8.json` (used
  here, per round instruction) vs the `b229c` chain dir of prior markers.

## Verification

- `cd backend && .venv/bin/python -m pytest tests/test_email_triage.py -q` — 20 passed.
- `python3 scripts/check_home_path_policy.py` — OK.
- Census run exit 0; `--report-out` JSON parses, `redundant_list` length equals
  `redundant.count` (1); collation JSONL has exactly `messages` (6) lines;
  export manifest verifies clean before/after.
- Frontend `vue-tsc`/tests: not applicable — no `frontend-vue/` file touched.

## Deferred (explicitly out of this card)

Any deletion/move/trash proposal or execution (needs a separate human-approved
batch card); a live Apple Mail/Gmail reader (belongs to `uCoreMac`/AV-03
`55528`); scheduled Cronova census runs (needs `791b3`/`94e2c`); feed/spool
ingestion of the JSONL via `backend/app/api/feed_api.py`; classifier tuning
from real-world false positives; the real-mailbox census itself (S0-gated).

## Retention & removal (owner: uCore Engineering)

Owning repository: **uCore** (`~/Code/uCore`). The fixture export, report and
manifest under `$UDOS_HOME/runtime/mail-census/` and the collation JSONL under
`$UDOS_HOME/feed/collation/` are runtime state, never committed. Removal: delete
`$UDOS_HOME/runtime/mail-census/` and the collation JSONL; no repo state depends
on them. When the operator supplies a real export (D6), the raw messages stay
under `$UDOS_HOME` only and are deleted by the operator after the census.

`.eml` files).
