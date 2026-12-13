# Consolidation umbrella `38478` — re-verification pass (2026-12-14)

Card: `38478`, Consolidation sprint — 2026-11-10 (umbrella). Bounded
verification + board-disposition record only: no product code, no
extension packages, no GK/canon writes, no live accounts, no
sibling-repo edits. Pinned revision
`9c96ab71688bcd233e7f1a19a0325c996d369038` (clean `main`, one
worktree, HEAD verified in-session). This pass re-verifies the
2026-12-12 closeout (`docs/handovers/CONSOLIDATION_CLOSEOUT_2026-12-12.md`)
at the pinned revision; it does not re-implement C01–C08.

## S1 — C01–C08 evidence inventory (re-verified, no drift)

Every SHA below was confirmed present in this checkout
(`git cat-file -t` OK) at the pinned revision:

| ID | Card | Evidence on `main` |
|---|---|---|
| C01 | `98110` (uCorePub, cross-board) | PR #43 `55e7da7`; PR #46 `144e1fa` |
| C02 | `7e8b4` (global-knowledge, cross-board) | `docs/handovers/C02_GLOBAL_KNOWLEDGE_TRACKING_2026-12-11.md`; proposal archived as tag, not merged to GK `main`; no installed-canon writes |
| C03 | `2a4bc` | `561e127` |
| C04 | `a80a9` | `docs/EXTENSION_REGISTER.md` (sole disposition authority) + `scripts/check_extension_register.py` |
| C05 | `c68be` | PRs #43/#46; `backend/app/services/docs_mirror.py` roots = uCore/uCode/uCodePlus only, write-back retired (`repository_writeback_retired`) |
| C06 | `1a80a` | `110743f` |
| C07 | `2ecec` | `0ea555b` |
| N06 | `6d43c` | `acb9065` + CI-stable `a15cab9` |
| C08 | `f1185` | `eda480e6` |

No "awaiting publication" prose is left unreconciled in the sprint
plan: `docs/plans/CONSOLIDATION_SPRINT_2026-11-10.md` reads "closed;
C01–C08 delivered" and its 2026-12-12 addendum dispositions `38478`
as Done/Reference after `f1185`.

## S2 — Code-anchor verification (C04/C05)

- `python3 scripts/check_extension_register.py` — exit 0.
- `python3 scripts/validate_extension_manifests.py` — exit 0.
- `backend/tests/test_docs_mirror.py` + `backend/tests/test_extension_register.py`
  — 28 passed (12 mirror cases incl. parametrise; 16 register).
- Mirror roots confirmed in `backend/app/services/docs_mirror.py`:
  `("uCore", "uCode", "uCodePlus")` only; no sibling uFlow/uKnowledge.

## S3 — Docs gates (C06/C07)

- `python3 scripts/check_documentation_guides.py` — exit 0.
- `python3 scripts/check_home_path_policy.py` — OK.
- `bash scripts/validate_planning_governance.sh` — passed.
- `git diff --check` — clean at the checkpoint commit.

The 770-backend / 164-frontend qualification recorded in the sprint
plan stands and was not re-run; no code drift was found that would
justify expanding scope.

## S4 — Board record

Repo-side record already existed (`UCORE_BACKLOG_DELIVERY_ORDER_2026-12-02.md`
amendment 2026-12-12, lines 918–959; `38478` listed under "Sprint
narratives … are references, not work", line 360). This pass appends
a dated 2026-12-14 re-verification amendment to that file. The local
flow task store contains no `38478` card, so the live full IDs,
labels and columns for `98110`, `c68be`, `1a80a`, `2ecec`, `6d43c`,
`f1185` (and `dff49`, per the N07 amendment's proposed new hard edge
`f1185` After `dff49`) remain for the board operator to confirm
before creating any edge or flipping `38478`. No board rows were
moved and no edges were created by this pass (edges-only precedent).

Disposition unchanged: `38478` closes as **Done/Reference after
`f1185`** — After `98110` C01 (hard-evidence, cross-board), `7e8b4`
C02 (soft/satisfied-by-consumption), `2a4bc` C03 (hard-evidence via
`f1185`), `6d43c` N06 (hard, shipped), `f1185` C08 (hard, final
predecessor). No follower: `f1185` is the follower of `38478`'s
work, not the reverse. The evidence condition for closing now is
met; the board flip itself is operator-owned.

## Deferred (parent backlog owns; unchanged)

See `docs/handovers/CONSOLIDATION_CLOSEOUT_2026-12-12.md` §Deferred:
SnackMachine/uCode2 runtime install/removal qualification, GK
content/edition approval and 518-path provenance review, live
Google/Apple/WordPress rounds, Linux native adapters, remote Drone
enrollment, authenticated profile switching, and the absent `main`
branch protection/ruleset (K07 gap, owed to `05a9a`).

## Deviation

This round forbids pushing: CP1 is committed locally on `main`
only. The push and any board-edge creation/flip are owed outside
the round.
