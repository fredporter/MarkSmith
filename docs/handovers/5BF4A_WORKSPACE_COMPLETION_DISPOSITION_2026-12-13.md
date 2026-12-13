# `5bf4a` workspace completion sprint — disposition (2026-12-13)

Card: `5bf4a`, Workspace completion sprint — 2026-11-10 (umbrella narrative).
Bounded verification-and-gap-closure pass only, in the `38478`/`c843c`/`233d0`
pattern: no product code, no new service/store/root, no live accounts, no
canon writes, no board rows moved. The one gap closure was test/CI only
(S3, commits `606832cb` + `7229483b`). Pinned revision
`f22c275b425ebcff24234e24ab15a070fa52d75d` (clean `main`, one worktree;
`git pull --rebase --autostash` already up to date). Source plan:
`docs/plans/WORKSPACE_COMPLETION_SPRINT_2026-11-10.md` (dated addendum of
this date in that file). Board record:
`docs/plans/UCORE_BACKLOG_DELIVERY_ORDER_2026-12-02.md` (2026-12-13 `5bf4a`
amendment). Operator decisions D1–D6 from the plan round were not answered
in this session; each adopted below is the plan's recommendation, recorded
so dissent is easy. Final closure standard remains the board operator's.

## Verdict

`5bf4a` does not belong at Act 16 as dispatchable work. It stays in
"References, not work" (delivery order line 356: broad umbrella plans
`79cd1`, `5bf4a`, `119a9`, `c843c`, `233d0`, `9d9fe`) and is reclassified
**Done/Reference after `f1185`** (board operator creates that state; this
repo records the edges only and moves no rows — `38478` precedent). Why
Act 16 is wrong: its constituents already shipped before it (`9a836` N01
Act 4, `a80a9` C04 Act 6 via N06, `7e8b4` C02 Act 5 disposition-only,
`ec4f6` K03 Act 7), its closing evidence sits after it (`6d43c` N06 Review,
then `dff49` N07 / `f1185` C08 in Plan), and Act 16 cannot represent a
Wave-2 programme converging at `f1185`. The 2026-12-13 `98110` amendment
already keys "physically-next `5bf4a` Act 17 (parallel umbrella)" off
`a80a9`/`7e8b4`/`ec4f6` directly; supplied Act 16 vs cited Act 17/21 drift
stands unresolved for the operator (see D2).

## S1 — Evidence map (every N01–N07 row + Rounds 1–4)

Classification at pinned `f22c275…`: **shipped** (checkpoint + code/test on
`main`), **satisfied-by-code** (evidence complete; board flip owed),
**open-owned** (remainder belongs to a named constituent card). No claim
from doc prose alone.

| Row | Card | Disposition at pinned revision | Evidence |
|---|---|---|---|
| N01 Vault remapping + legacy navigation | `9a836` | shipped; 11 Dec closeout + 12 Dec verification rounds recorded | sprint doc N01 closeout/verification; `workspaceRoutes.test.ts` 19 + `workspaceRedirect.test.ts` 9 (S2 green); `e2e/vault-n01.spec.ts` (S2 green) |
| N02 Shared Workflow presentation + Binder rename | `e3da7` (Wave-2 chain name; re-confirm live, D2) | shipped at `e3da7`; Chromium matrix rotted by 2026-12-09 surface rework, repaired this pass (S3) | sprint doc N02 checkpoints; `MissionControlPanel.test.ts` 4 (S2 green); `e2e/workflow-cleanup.spec.ts` 19 cases re-pointed + now in CI |
| N03 W01/W02 inventory + operation matrix | `d903f` (idem) | shipped | sprint doc N03 checkpoints; `capabilities.py` single contract; `check_connection_capability_matrix.py --check` exit 0 (S2) |
| N04 Dedicated collection views + feed parity | `13473` (idem) | shipped | sprint doc N04 checkpoint; `WorkspaceSurface.vue` (170 lines); `records` provider guard + `project_feed` provenance |
| N05 Governed sync + recovery qualification | `efaca` (idem) | shipped-bounded (fixture-level); live rounds open-owned below | sprint doc N05 checkpoint; run-control cancel, `sync_plan`, disconnect retention; `test_k05_reconciliation`, `test_maintenance_scheduler` (S2 green) |
| N06 Close consolidation C04/C06/C07 | `6d43c` | shipped closeout 2026-12-13; board flip owed | `N06_CONSOLIDATION_CLOSEOUT_2026-12-13.md` |
| N07 Source review/publication + closeout | `dff49` | **open-owned** — this pass is its local evidence input only; closeout itself pending | Plan-lane card; converges at `f1185` |
| Round 1 Source + integration | — | satisfied-by-code (re-run this pass, S2) | counts at pinned SHA below |
| Round 2 Disposable local workspace | — | satisfied-by-code (fixture matrix) | `workflow-cleanup.spec.ts` 19 cases + `vault-n01.spec.ts`, now in CI |
| Round 3 Google live read-only | `55528` AV-03 / K04 / K05 | **open-owned** — disposable fixtures unidentified | sprint doc Round 3; no live calls made |
| Round 4 Platform + release review | `a7e78` AV-04 | **open-owned** | sprint doc Round 4; Linux stays truthfully unavailable |

**Weaknesses carried in the prose:** "Twelve Chromium fixture cases"
(sprint §Qualification follow-up) is superseded by the 19-case N02
checkpoint — the dated addendum reconciles it without rewriting history;
doc test counts (298→299→319) already drift and are superseded by the S2
counts at pinned SHA.

## S2 — Gate re-run at pinned SHA (no edits before S3)

- `check_connection_capability_matrix.py --check` exit 0 ("matches the
  declared adapter contract"); `check_home_path_policy.py` OK;
  `check_documentation_guides.py` exit 0; backend environment (owned venv,
  Python 3.12) OK. `qualified: False` unchanged (`capabilities.py:267,279`).
- Focused backend set — `test_connection_providers`,
  `test_connection_collection`, `test_connections_api`, `test_binder_engine`,
  `test_binder_api`, `test_k05_reconciliation`,
  `test_maintenance_scheduler`: **125 passed**.
- Frontend: `vue-tsc` exit 0 (the gate). Focused `workspaceRoutes` (19) +
  `workspaceRedirect` (9) + `MissionControlPanel` (4) = 32 passed; full
  suite **524 passed / 112 files**.
- Chromium: `vault-n01.spec.ts` **passed** (390px keyboard-only).
  `workflow-cleanup.spec.ts` **failed 19/19** — not a product defect:
  every failure was locator drift against the intentional 2026-12-09
  surface rework (`2de07052` mission-intake unification, `d0f7ddaf` Tasker
  simplification), which superseded the spec's last green run at `e3da7`
  (2026-12-04). The spec was never in CI, so nothing caught the rot.
  Error contexts proved the app rendered correctly under the stale
  locators (e.g. heading "Garden" where the spec waited for "Tasks").

## S3 — Gap closure (conditional, smallest)

**(b) Spec repair first (commit `606832cb`).** `workflow-cleanup.spec.ts`
re-pointed at the current flows with the same N02 assertions: Binder-tab
rename via `BinderActions` (fail→retain edit→retry→reload keeps
`binder=garden`), intake wizard (`Research question or objective` →
outcome/tasks → "Create mission and Binder") into the mission Queue,
`TasksPanel` 503 error + Retry recovery, queue empty states with
keyboard refresh, editor WorkspaceTree present (15754 C1 inverted the
old count-0 assertion), promoted-feed duplicate-text scoping (Editor +
Reader both render the body). Fixture-only; no production file touched.
Re-run: **20/20 passed** (19 workflow + 1 vault) in 27.1s; `vue-tsc`
still 0. No defect in `capabilities.py`/`engine.py`/`WorkspaceSurface.vue`
surfaced — the matrix was wrong, the product was not.

**(a) CI wiring (commit `7229483b`).** `.github/workflows/ci.yml`
frontend-build job now runs `playwright test e2e/workflow-cleanup.spec.ts
e2e/vault-n01.spec.ts` after the Format Smith step (same Chromium
install), with a `workspace-browser` artifact upload. This closes the
sprint doc's named residual ("The matrix is still not wired into CI").
Per-SHA CI run for `7229483b` is recorded in the round handoff (this
commit cannot contain its own run URL); the local mirror of the new step
passes. `check_all.sh` left unchanged — Playwright stays a CI step with
the Format Smith precedent, not a local `check_all` step.

## Placement and edges (recorded; board operator creates)

**Hard-for-closure After `f1185`** (final; `38478` precedent verbatim:
"`f1185` is the follower of `38478`'s work; `38478` closes after
`f1185`"). Evidence predecessors (satisfied-by-code, hard for closure):
`9a836` N01, `a80a9` C04 (via N06), `7e8b4` C02 (disposition-only),
`ec4f6` K03. Closing sequence: `6d43c` N06 (Review) → `dff49` N07 (Plan)
→ `f1185` C08 (Plan); `dff49` has no direct C04 edge and converges only at
`f1185`. Soft coordinates only: `55528` AV-03 / `a7e78` AV-04 (live-pilot
evidence owed to K04/K05/AV-03, not to this pass); `a46e5` K09 / `2c647`
K14 hard only for live/Drone claims (fixture enforcement shipped).

**Followers: none.** No card gains a hard After on `5bf4a`.
**Explicit non-edges:** not After `38478` (parallel narrative); not
hard-After `55528`/`a7e78`/`98110`; `5bf4a` is **not** a predecessor of
`ec4f6`, `90aa6`, `2c647`, `fb070`, `22c21`, `40b08`, `791b3` (the `38478`
non-edge list). **ID gap to confirm (D2):** the Wave-2 chain names
`e3da7` N02 → `d903f` N03 → `13473` N04 → `efaca` N05, absent from the
supplied lanes (only `9a836`/`dff49` present); the delivery order
(lines 309–312) already flags operator confirmation. No edges invented
to them here. Fallback if an Act umbrella row must be retained: after
`60bc8`, closeout audit only — not recommended (`c843c` precedent).

## Operator decisions recorded as recommendations (none taken on the board here)

- **D1 Closure standard:** close Done/Reference after `dff49`+`f1185`
  evidence (recommended; `38478` pattern). Retained-as-audit remains
  the operator's call on the same evidence.
- **D2 Board truth:** confirm live position/full IDs of `5bf4a` (Act 16
  vs 17 vs 21 drift), `dff49`, `f1185`, `6d43c`, `55528`, and whether
  `e3da7`/`d903f`/`13473`/`efaca` exist, before creating any edge.
  Edges-only, no row moves.
- **D3 CI wiring:** taken this round (S3a) — the doc's own named residual.
- **D4 Live fixtures:** unidentified; Rounds 3–4 stay deferred regardless;
  this pass made no live calls either way.
- **D5 WordPress:** origin/credential/HubSpot mapping unconfirmed; the
  whole section stays deferred to `60bc8`/`98110`/`ec4f6`.
- **D6 Apple Mail key migration:** deferred to recovery qualification
  (recorded non-unique `messageId()` risk); changing it alters replica
  keys and does not belong in this pass.

## Deferred to constituent cards/owners

Live qualification Rounds 3–4 (disposable Google/Apple fixtures;
`55528`/`a7e78`); remote Drone enrollment, independently authenticated
principals, profile-switch auth (K09/K14 separate security qualification);
Linux native adapters (no registered provider; truthful unsupported
state); Apple Mail Message-ID identity-key migration; per-field
round-trip/field-loss fixtures; WordPress task endpoint/Forminator/
HubSpot mapping (`60bc8`/`98110`/`ec4f6`); Contacts/VIP/Binder-link panel
(verify-by-K05 `ae2f0`, not a new build); seed plates (`fb070`), content
migration (`90aa6`), installed canon (`7e8b4`), branch protection
(`05a9a`) — untouched.

## Touch list and verification

- `frontend-vue/e2e/workflow-cleanup.spec.ts` — S3b spec repair only.
- `.github/workflows/ci.yml` — S3a CI wiring only (mirrors Format Smith).
- `docs/plans/WORKSPACE_COMPLETION_SPRINT_2026-11-10.md` — dated addendum
  only (history not rewritten).
- `docs/plans/UCORE_BACKLOG_DELIVERY_ORDER_2026-12-02.md` — 2026-12-13
  `5bf4a` amendment (edges above; no rows moved).
- This handover. `WorkspaceSurface.vue`, `capabilities.py`, `engine.py`
  and `UCodeSurface.vue` untouched.

Stale prose reconciled by the addendum (superseded, not edited in place):
"Twelve Chromium fixture cases" (§Qualification follow-up) → 19-case N02
matrix, re-pointed and CI-wired this round; "The matrix is still not
wired into CI" (N02 checkpoint) → wired at `7229483b`; doc test counts
298/299/319 → S2 counts at pinned SHA (125 focused backend, 524 frontend).
The header "Live provider and release qualification remain open" stands.

Rhythm evidence: capability-matrix/home-path/documentation-guides/backend-
environment checks exit 0; `vue-tsc` exit 0; full frontend suite 524 passed;
Chromium 20/20; `git diff --check` clean. No live Google authorization,
Apple permissions or WordPress writes. This handover cannot contain its
own commit SHA or CI run URL — record both in the round handoff.
