# C08 consolidation closeout — `f1185` CI-evidence re-verification (2026-12-14)

Card: `f1185`, C08 · Closeout and handoff (consolidation sprint
2026-11-10). Bounded re-verification + docs closeout only: no product
code, no CI-workflow change, no extension packages, no GK/canon writes,
no live accounts, no sibling-repo edits. Pinned revision
`c3d49482bf0f19d0c3488d9f54119262e98aec40` (clean `main`, one worktree,
HEAD verified in-session; `git pull --rebase --autostash` reported
"Already up to date"). Source plan:
`docs/plans/CONSOLIDATION_SPRINT_2026-11-10.md`; board record:
`docs/plans/UCORE_BACKLOG_DELIVERY_ORDER_2026-12-02.md` (this round's
dated amendment below).

C08 already shipped as `eda480e68f5163b06a7a902d69b38eb280cb3dbc`
(2026-12-05) and was re-verified 2026-12-12/12-14
(`CONSOLIDATION_CLOSEOUT_2026-12-12.md`,
`CONSOLIDATION_38478_REVERIFICATION_2026-12-14.md`). This pass is the
CI-evidence closeout pass the re-opened card's "submit for CI again"
feedback calls for (N06 precedent): it re-verifies the C01–C08 evidence
chain at the pinned `main` and records remote/CI receipts. It does not
re-implement C01–C08. Operator decisions adopted as the plan's
recommended defaults: D1 close on this repo's evidence + green per-SHA
CI (N06 Q1 / `a80a9` Q7 precedent); D2 `f1185` After `dff49`
hard-for-closure adopted (evidence below); D3 edges only, no row moves,
live full IDs/labels/columns operator-confirmed; D4 overridden by this
round's instruction — do not push (deviation recorded below); D5 this
round's docs-non-regression rerun supersedes the two-findings prose via
dated addendum; D6 per-SHA CI accepted as evidence-not-gate, branch
protection owed to `05a9a`.

## S0 — Preflight and inventory (read-only; no stop-rule fired)

- Clean tree on `main`, one worktree (`git worktree list` = 1 entry),
  HEAD = pinned `c3d49482…`; remote `main` == local pinned SHA
  (`git ls-remote origin refs/heads/main` →
  `c3d49482bf0f19d0c3488d9f54119262e98aec40`, no fetch-pull).
- `src/surfaces/ucode/UCodeSurface.vue`: absent at this revision (path
  relocated in the `79cd1` round, which already recorded its
  "second look" for those edits); untouched here regardless.
- Every chain SHA confirmed present (`git cat-file -t` = commit):
  PR #43 `55e7da77` (2026-11-16), PR #46 `144e1fac` (2026-11-21),
  C03 `561e127d` (2026-12-02), C06 `110743fd` (2026-12-05),
  C07 `0ea555b0` (2026-12-05), N06 `acb9065d` (2026-12-04) +
  CI-stable `a15cab9609e0b07604bbb2fa47d43136ad5d053a` (2026-12-05),
  C08 `eda480e68f5163b06a7a902d69b38eb280cb3dbc` (2026-12-05), pinned
  HEAD `c3d49482…` (2026-12-14). `98110`/`7e8b4` are board IDs, not
  objects; their handover evidence is present:
  `docs/handovers/C01_UCOREPUB_TRACKING_2026-12-13.md`,
  `docs/handovers/C02_GLOBAL_KNOWLEDGE_TRACKING_2026-12-11.md`.
- Branch protection probed verbatim: `GET …/branches/main/protection`
  → 404 "Branch not protected"; `GET …/rules/branches/main` → `[]`
  (K07 gap stands; protection owed to `05a9a`).
- D2 evidence: N07 `dff49` CP2 `9c96ab71688bcd233e7f1a19a0325c996d369038`
  (2026-12-14) is an ancestor of pinned HEAD and therefore on remote
  `main`; its CI run `49173549293` is success (Planning Governance /
  Backend Tests / Frontend Build all success,
  https://github.com/fredporter/uCore/actions/runs/49173549293).
  The proposed hard-for-closure edge `f1185` After `dff49` is thus
  evidence-satisfied; operator confirmation of adoption still owed.

| ID | Card | Evidence on `main` |
|---|---|---|
| C01 | `98110` (uCorePub, cross-board) | PR #43 `55e7da7`; PR #46 `144e1fa`; sibling proof in `C01_UCOREPUB_TRACKING_2026-12-13.md` |
| C02 | `7e8b4` (global-knowledge, cross-board) | `C02_GLOBAL_KNOWLEDGE_TRACKING_2026-12-11.md`; proposal archived as tag, not merged to GK `main` |
| C03 | `2a4bc` | `561e127`; `CONSOLIDATION_C03_PUBLICATION_2026-12-02.md` |
| C04 | `a80a9` | `docs/EXTENSION_REGISTER.md` (sole disposition authority) + `scripts/check_extension_register.py` |
| C05 | `c68be` | PRs #43/#46; `backend/app/services/docs_mirror.py` roots = uCore/uCode/uCodePlus only |
| C06 | `1a80a` | `110743f` |
| C07 | `2ecec` | `0ea555b` |
| N06 | `6d43c` | `acb9065` + CI-stable `a15cab9` |
| C08 | `f1185` | `eda480e6` |


## S1 — Acceptance core (green, exit codes verbatim)

Run with the owned backend venv (Python 3.12):

- `python3 scripts/check_extension_register.py` — exit 0 ("Extension
  register matches the packages and the manifest contract").
- `python3 scripts/validate_extension_manifests.py` — exit 0
  (2 discovered, 2 parsed).
- `python3 scripts/check_documentation_guides.py` — exit 0.
- Mirror roots in `backend/app/services/docs_mirror.py` confirmed:
  `("uCore", "uCode", "uCodePlus")` only.
- `pytest -q backend/tests/test_docs_mirror.py
  backend/tests/test_extension_register.py` — **28 passed**, exit 0
  (split invocation; never combined with `ucode_plus/tests`).

## S2 — Changed-product gates (docs are the changed product)

- `python3 scripts/validate_docs_nonregression.py` — **exit 0**
  ("Documentation non-regression checks passed"), reproduced with
  both the owned venv and system python3. Both strings the sprint
  plan (ll.43/67) recorded as missing from `e8c1223` are present in
  `docs/specs/AUTONOMOUS_DEV_ROUNDS_RUNBOOK.md` at this revision
  (l.7 "Stop-the-line bundle is required…"; l.9
  "`validate_legacy_settings_cleanup.py`"). The dated addendum below
  supersedes that prose (D5); history lines stay untouched.
- `bash scripts/validate_all.sh` — exit 0 (capability requirements,
  docs non-regression, route contract 19/19, manifests, register,
  catalogue, corpus reconciliation, seed vault, guides, duplicate
  routes 0/486, legacy cleanup).
- `bash scripts/validate_planning_governance.sh` — passed, exit 0.
- `python3 scripts/check_home_path_policy.py` — "Home path policy:
  OK", exit 0. No path change is introduced by this round, so the
  full-tree run is the acceptance record ("path policy passes for
  path changes" — no path change to diff).
- `python3 scripts/check_backend_environment.py` — exit 0 ("owned,
  Python 3.12, core imports and AES-GCM OK").
- `git diff --check` — clean at the checkpoint commit (re-run after
  the S4 writes; see the commit).
- Frontend `vue-tsc`/Vitest and the full backend suite were **not**
  re-run locally: no such file is touched (N06/`a80a9` precedent). The
  pushed SHA's CI Backend/Frontend jobs are the evidence. Pinned
  `c3d49482…` already carries a green per-SHA receipt: run
  `49185443617`, success (all three jobs),
  https://github.com/fredporter/uCore/actions/runs/49185443617.

## S3 — Conditional gap closure

Not fired — no in-scope docs drift found (no stale SHA, no broken
link; S1/S2 all green at the pinned revision). No sibling-repo
fabrication/drift was found or edited; nothing was escalated.
"`qualified: False`" intact
(`backend/app/services/connections/capabilities.py` ll.267/279); this
closeout claims Round 1 only, no Final-Qualification Round 3/4 (live
Google/Apple/WordPress) claim.

## S4 — Closeout record (this pass's diff)

Exactly three docs: this handover (new), a dated addendum in
`docs/plans/CONSOLIDATION_SPRINT_2026-11-10.md`, and a dated amendment
in `docs/plans/UCORE_BACKLOG_DELIVERY_ORDER_2026-12-02.md`. No
`UI_ACTION_INVENTORY.tsv` regeneration appears in the diff (none was
produced; test artefacts none — tree verified clean before editing).
Self-hash/CI URL deliberately absent from the commit (a commit cannot
contain its own hash — sprint plan l.61); both belong in the round
handoff record.

## Placement and edges (recorded; board operator creates — no rows moved)

`f1185` stays at its physical Plan-1 row; semantic home **Wave 3 —
consolidation closeout**, terminal node of
`a80a9 C04 → c68be C05 → 1a80a C06 → 6d43c N06 → f1185 C08`
(+ `a80a9 → 2ecec C07 → 6d43c`). Predecessors hard-for-closure already
recorded: `6d43c` N06 and `2a4bc` C03 (direct); transitively `a80a9`,
`98110` C01, `7e8b4` C02 — all satisfied-by-evidence on `main`, board
flips owed. New hard-for-closure edge adopted here (D2, proposed
2026-12-14 in the N07 amendment): `f1185` **After `dff49` N07** —
evidence-satisfied per S0 (CP2 `9c96ab71` on remote `main`, CI run
`49173549293` green); operator confirms live full ID/label/column
before creating any edge. Followers: Plan-2 `55528` AV-03, Plan-3
`15a98` F07/C08 (a different card sharing the "C08" label — explicit
non-edge) and Plan-4 `05a9a` F08/C10 are non-edges for this closeout.
Downstream closures After `f1185` (operator flips; repo records only):
`38478`, `5bf4a`, `c843c` → Done/Reference after `f1185`. `f1185` is a
predecessor of nothing in the supplied Act/Review lists.

## S5 — Publication (as adapted, see deviation)

Parent-backlog links recorded verbatim for the operator: Curated
sprint K09/K14/K10/K12/K03; Workspace W01–W06; Final qualification
Rounds 3–4 (live Google/Apple/WordPress, Linux adapters, remote
Drone, profile auth); SnackMachine/uCode2 runtime qualification;
branch protection owed to `05a9a`.

## Deferred (parent backlog owns; none claimed here)

Live Google/Apple/WordPress rounds (`55528`/`a7e78`/`98110`); Linux
native adapters; remote Drone enrollment + independent profile auth
(K09/K14); GK content/edition approval + 518-path provenance (C02
remainder); SnackMachine/uCode2 install/removal qualification;
`main` branch protection/ruleset → `05a9a`; catalogue promotions.

## Deviation

This round forbids pushing: CP1 is committed locally on `main` only,
so no CP1 remote SHA or per-SHA CI run exists yet. The push + remote
SHA + three-job CI receipt (Planning Governance / Backend Tests /
Frontend Build, `.github/workflows/ci.yml`) are owed the moment the
operator lifts the hold; board flips/edges are operator-owned. The
pinned `c3d49482…` and N07 `9c96ab71…` CI receipts above are recorded
as the current-state evidence, not as this change's receipt.
