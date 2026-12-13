# `c843c` workspace cleanup umbrella — disposition (2026-12-13)

Card: `c843c`, uDOS user-workspace cleanup and curated applications sprint
(umbrella narrative). Bounded verification-and-disposition pass only, in the
`67f9a`/`38478`/`c66c3` pattern: no product code, no test fix (S4 did not
fire — see S2), no new service/store/root, no live accounts, no canon writes,
no board rows moved. Pinned revision
`e7fa831f085ce441af880c9c7bce0949d5634c38` (clean `main`, one worktree).
Source plan: `docs/plans/CURATED_APPLICATIONS_CLEANUP_SPRINT_2026-11-09.md`
(dated addendum of this date in that file). Board record:
`docs/plans/UCORE_BACKLOG_DELIVERY_ORDER_2026-12-02.md` (2026-12-13 `c843c`
amendment).

Operator decisions D1–D8 from the plan round were not answered in this
session; each adopted below is the plan's recommendation, recorded so
dissent is easy. Final closure standard remains the board operator's.

## Verdict

`c843c` does not belong at Act 16 as dispatchable work. It stays in
"References, not work" (delivery order line 356: broad umbrella plans
`79cd1`, `5bf4a`, `119a9`, `c843c`, `233d0`, `9d9fe`) and is reclassified
**Backlog/Reference** (`autoReviewEnabled: false`) — the board operator
creates that state; this repo records the edges only and moves no rows
(`c66c3` precedent, 2026-12-12 amendment). Three reasons Act 16 is wrong:

1. Its constituents already occupy Acts/Waves before and after it
   (`ae2f0` K05, `a05d6` K08, `ec4f6` K03, `40b08` A03, `fdf6b` K01,
   `3f392` K13, `2bff7` K15, `38478`, `4f52c` F06, `9a836` N01) — the
   reverse-order defect the Bangle amendment corrected for `67f9a`.
2. Its evidence sits in Review, physically after it (`202a4`, `2c647`,
   `90aa6`, `791b3`, `22c21`, `1d243`, `6d43c`, `8707b`, `fb070`).
3. Its closeout sits in Plan, physically before it (`dff49` N07,
   `f1185` C08, `15a98` F07, `05a9a` F08).

Semantically the programme spans Waves 2–5 (N chain → C chain as the
A-series entry condition → A series → K series); no single Act slot can
represent that, and the constituent cards already occupy those waves.

## S1 — Source-gap confirmation (evidence table at pinned revision)

Every F/A/K ticket in the sprint doc mapped to its handover/evidence.
Classification: **shipped-bounded** (bounded pass on `main`, card explicitly
not closed or closing only on board disposition), **satisfied-by-code**
(evidence complete, board flip owed), **open** (owned remainder), or
**superseded prose** (dated addendum governs).

| Ticket | Card | Disposition at pinned revision | Evidence |
|---|---|---|---|
| F01/C01 | — | shipped (checkpoint) | sprint doc Foundation assessment; fresh-start archive checkpoint |
| F02/C02 | — | shipped-bounded; historical list/document migration unqualified | F02 checkpoints (2026-11-10) |
| F03/C12 | — | shipped-bounded; layered-Knowledge/story-Editor parity open | F03 consolidation checkpoint |
| F04/C03 | `2a4bc` | shipped (done `561e127`) | delivery-order `38478` amendment |
| F05/C11 | — | shipped; Vault/workflow bridges `[]` by design | F05 acceptance + 2026-12-10 checkpoint |
| F06/C02 | `4f52c` | disposition shipped; not every preview is production | F06 assessment row |
| F07/C08 | `15a98` | shipped-bounded; reader fullscreen/keyboard/narrow open | F07 assessment row |
| F08/C10 | `05a9a` | merged, CI green; **not release-certified** (no branch protection, clean-install/platform owed) | F08 assessment row; K07 finding |
| F09 | — | shipped (durable mission CRUD in uFlow `workflows.db`) | Mission/BitChat correction checkpoint |
| F10/A07 | `202a4`/`dc595` | shipped audit + 2026-12-13 sync continuation; stays Reference After `dc595`+`1683f` | `F10_MISSION_ID_QUEUE_AUDIT_2026-12-11.md` + addendum |
| F11 | — | open (layout parity owned by F03/F07 surface work) | sprint doc F11 row |
| A01/C04 | `688d3` | shipped-bounded | `APPS_A01_CATALOGUE_INSTALLER_2026-12-10.md` |
| A02/C05 | `22c21` | shipped-bounded, manual-only (live Docker proof 2026-12-11); unattended gated on `791b3` | `APPS_A02_APP_EXECUTOR_2026-12-11.md` |
| A03/C06 | `40b08` | **open** — reading-pack payload, Binder adoption, uninstall (`DELETE` 501) | A02 amendment followers |
| A04/C08 | `3290c` | **open** — reviewed packs/hardware qualification; tagged-pull plumbing exists | sprint doc A04 row + checkpoint |
| A05/C08 | `60784` | shipped (durable RoundtableQueue) | sprint doc A05 evidence |
| A06/C04 | `1683f` | shipped (registry lifecycle, enable/disable) | `APPS_A06_SKILLS_LIBRARY_2026-12-10.md` |
| A07/C07 | `dc595` | shipped via unified Queue + F10 | `test_unified_queue.py` (see S2) |
| K01/C13 | `fdf6b` | shipped-bounded; cadence is stored intent only | `K01_INTEREST_DIGEST_2026-12-11.md` |
| K02/C13 | `a22c6` | shipped (dedup/citation/layer contract) | sprint doc K02 evidence |
| K03/C13 | `ec4f6` | contracts shipped; **canon approval/release open** (`canon_approval.approved` stays `False`) | K12 amendment; K5 record |
| K04/C09 | `6efca` | shipped-bounded (local proof); live adapters deferred (`55528`/`a7e78`) | `K04_SNACKBAR_SYNC_QUALIFICATION_2026-12-10.md` |
| K05/C09 | `ae2f0` | shipped | `K05_RECONCILIATION_2026-12-10.md` |
| K06/C09 | `1d243` | shipped (manual HTML exchange only) | `K06_BOOKMARK_READING_LIST_EXCHANGE_2026-12-11.md` |
| K07/C14 | `6579c` | first pass shipped; `main` has no branch protection/ruleset | `K07_REPOSITORY_PUBLISHING_ALIGNMENT_2026-12-11.md` |
| K08/C10 | `a05d6` | shipped (docs-only) | `K08_SETUP_RECOVERY_QUICKSTARTS_2026-12-11.md` |
| K09 | `a46e5` | shipped-bounded, **satisfied-by-code** since 2026-12-11; board disposition owed | `K09_ENFORCE_ROLES_IDENTITY_2026-12-11.md`; K10/K11/K14 amendments |
| K10 | `8707b` | shipped-bounded (dry-run); qualified-by-code 2026-12-13; board flip owed | `K10_CURATION_PIPELINE_2026-12-11.md`; `fb070` closure amendment |
| K11 | `fb070` | closure pass shipped at pinned HEAD (CP1–CP3); board flips Done | `K11_SEED_USER_VAULT_CLOSURE_2026-12-13.md` |
| K12 | `90aa6` | shipped-bounded 2026-12-13; **not closed** (canon release owed) | `K12_ARCHIVE_RECONCILIATION_2026-12-13.md` |
| K13 | `3f392` | shipped-bounded; **not closed** (Google Studio backend deferred) | `K13_ADVANCED_TOOLS_CATALOGUE_2026-12-11.md` |
| K14 | `2c647` | shipped-bounded; digest-only (no Ed25519 root); **not closed** | `K14_DISTRIBUTION_PROFILES_2026-12-11.md` + re-verification |
| K15 | `2bff7` | local leg shipped; upstream leg deferred (`6d717`/`b1ecd`) | `K15_BITCHAT_NORMAL_MESSAGING_2026-12-11.md` |
| W03–W06 | `55528`/`a7e78` | **open** — live provider round-trips owed; proposal only in this snapshot | workspace/vault governance proposal |

**S1 conclusion:** no current source gap names `c843c` as dispatchable
work, so it remains Reference (delivery order lines 346–350). Every real
remainder above is an owned gap on its constituent card (right-hand
evidence column / "Deferred" below), recorded as edges/followers — not
implemented here, which would repeat the umbrella-before-its-work defect.

## S2 — Slice-1 demonstration regression (disposable fixtures only)

Existing suites only, against pinned `e7fa831…` (never re-seeding the
clean user Workflow; no live-account or canon writes):

- `MissionControlPanel.test.ts`, `NotebookBinderPanel.test.ts`,
  `WorkflowQueuePanel.test.ts` — **3 files / 13 tests passed**
  (Binder → task/document → shared Editor with conflict hash; Mission →
  Queue; stable IDs/source links survive the tested round-trips).
- `backend/tests/test_unified_queue.py` — **61 passed**
  (Mission-scoped Queue projection; `kind` vocabulary incl. roundtable /
  app-run / sync receipts from the F10/A07 continuation).

**S4 did not fire:** no defect surfaced, so no test-file fix was made and
no second test-only commit exists. `UCodeSurface.vue` untouched.

## Placement and edges (recorded; board operator creates)

`c843c` **After `791b3`** (hard — durable uFlow runs in Review; hard-before
any unattended/scheduled claim across the programme, `c66c3` precedent);
**After `688d3` A01 → `22c21` A02** (hard, transitive — A02 shipped
bounded/manual-only 2026-12-11; A03 `40b08` is hard After both);
**After `8707b` K10 + `90aa6` K12** (hard — layer/archive reconciliation
truth; `90aa6` hard-After `8707b`+`ec4f6`+`7e8b4`, all
satisfied-by-code, board flip owed); **After `ec4f6` K03** (hard for canon
closure — the edition contract K12/K14/`60bc8` Row 4 key off; approval
still open, blocks *canon closure*, not this disposition pass);
**After `f1185` C08** (hard, final — consolidation convergence point
`a80a9→c68be→1a80a→6d43c→f1185`; `38478` precedent is Done/Reference
after `f1185`); **After `98110` C01 Track uCorePub** (hard for closure —
publish/canon transport rows, `60bc8` closure precedent; physically after
Act 16, record the edge, do not move rows); soft/evidence **After
`c66c3`** (its amendment names `c843c` a follower; `c66c3` itself is
Reference, fallback "after `60bc8`, closeout audit only"), **After
`79cd1`** GridCore migration, **`60bc8`** (Review — edition evidence), and
**`202a4`** F10 (stays Reference, After `dc595`+`1683f`).

**Followers: none.** No supplied card gains a hard After on `c843c`
(delivery-order line 1288: disjoint-file parallel work). `233d0` (Act 17)
and `5bf4a` (Act 21) are parallel umbrellas listed alongside it at
line 356, not downstream of it.

**Explicit non-edges:** not After `38478` (parallel narrative,
Done/Reference after `f1185`); not After `55528` AV-03 / `a7e78` AV-04
(live-pilot evidence owed to K04/K05, not to this pass); not After
`4f52c` F06 (soft coordinate only); not hard-After `9a836` N01 /
`1d243` K06 / `2bff7` K15-upstream (soft or deferred legs); `c843c` is
**not** a predecessor of `ec4f6`, `90aa6`, `2c647`, `fb070`, `22c21`,
`40b08`, `791b3` (the `38478` non-edge list applied by analogy).

## Operator decisions recorded as recommendations (none taken on the board here)

- **D1 Closure standard:** keep Backlog/Reference pending constituent
  board flips (`f1185`, `fb070`, `90aa6` satisfied-by-code but not
  board-closed) — recommended default adopted here; Done/Reference now
  remains the operator's call on the same evidence.
- **D2 Live-board verification:** confirm labels/columns and flags for
  `688d3`, `1683f`, `dc595`, `60784`, `3290c`, `c68be`, `1a80a`, `2ecec`,
  `2a4bc`, `6579c`, `6efca` before creating any edge.
- **D3 Row move vs edges-only:** edges-only reclassification adopted
  (precedent of every amendment in the delivery order).
- **D4 `f919b` disposition** (marker `blocked`): accept squash history
  or name hunks to cherry-pick — owed, not this pass.
- **D5 K09 contradiction:** recorded reading — satisfied-by-code governs
  closure evidence (K10/K11/K14 amendments already treat `a46e5` as
  satisfied since 2026-12-11); board flip owed. Operator confirms.
- **D6 K14 trust root:** digest-only stands (K14 D2, inherited by the
  `fb070` closure pass) until the operator chooses an Ed25519 root;
  signing claims refused meanwhile.
- **D7 Branch protection** on `main` as the F08 protected-release gate —
  still absent (K07 finding); owed to `05a9a`.
- **D8 Pass scope:** docs disposition + S2 disposable-fixture re-run —
  done this round.

## Deferred to constituent cards/owners

A03 reading-pack payload + uninstall (`40b08`); A04 Ollama packs/hardware
qualification (`3290c`); F07 reader fullscreen/keyboard/narrow +
layered-reader parity (`15a98`); F08 release certification, clean-install,
branch protection (`05a9a`); K03 canon approval + K5 record
(`ec4f6`/`98110`); K09 closure qualification (Wizard/canon claims);
K13 promotions/Google Studio backend; K14 Ed25519 trust-root signing and
Sonic hardware leg; K01 unattended cadence/conditional fetching; legacy
list/board and historical-document migration; Vault/workflow uCode
bridges (`registered_bridges=[]`); W03–W06 live provider round-trips
(`55528`/`a7e78`); Linux adapters.

## Touch list and verification

- `docs/plans/CURATED_APPLICATIONS_CLEANUP_SPRINT_2026-11-09.md` — dated
  addendum only (history not rewritten; statement reconciliation below).
- `docs/plans/UCORE_BACKLOG_DELIVERY_ORDER_2026-12-02.md` — 2026-12-13
  `c843c` amendment (edges above; no rows moved).
- This handover. `docs/EXTENSION_REGISTER.md` untouched as sole C04
  authority.

Stale prose reconciled by the addendum (superseded, not edited in place):
"roles/curation/distribution remain open" (K09/K10/K14 bounded passes
shipped, unclosed pending board disposition); "Container execution
remains unqualified" (A02 bounded manual-only executor shipped with live
Docker proof; unattended still `791b3`-gated); consolidation kickoff
"Changes are local and uncommitted" (C-chain merged; N06 re-verified
2026-12-13). The status line "Slice 1 in progress; not release-certified"
is retained as historical — the certification half still holds (F08 open).

Rhythm evidence (see round record): home-path policy OK;
`scripts/validate_all.sh` and planning-governance gates exit 0;
`git diff --check` clean; S2 suites green as above. Frontend untouched
beyond running its existing suites, so no `audit:actions` regeneration
was needed. This handover cannot contain its own commit SHA — record it
in the round handoff (C08 precedent).
