# N07 source review/publication closeout — `dff49` (2026-12-14)

Card: `dff49`, N07 · Source review/publication and closeout. Bounded
verification-and-closeout pass in the `5bf4a`/`9a836`/N06 pattern: no product
code, no new branch/worktree/service/store/root, no sibling-repo edits, no
live accounts, no canon writes, no archival/deletion moves. Pinned revision
`77a675ce2d798e5d92598a48375e47ab27a04139` (clean `main`, one worktree, remote
`main` == pinned at S0; `git pull --rebase --autostash` already up to date).
Source plan: `docs/plans/WORKSPACE_COMPLETION_SPRINT_2026-11-10.md` (N07 row
line 20; dated addendum of this date in that file). Board record:
`docs/plans/UCORE_BACKLOG_DELIVERY_ORDER_2026-12-02.md` (2026-12-14 amendment
below; edges only, no rows moved). Operator decisions D1–D7 from the plan
round were not answered in this session; each adopted below is the plan's
recommendation (bounded closure), recorded so dissent is easy. Final closure
standard remains the board operator's.

**Publication deviation (round instruction):** this round's instructions
forbid pushing. CP2 is therefore committed locally on `main` only and **not
pushed**; remote `main` remains at the pinned SHA above. The push, remote-SHA
verification for CP2, and its per-SHA CI run are owed outside this round —
this handover cannot contain its own commit SHA or CI run URL (C08/`5bf4a`
precedent); both belong in the round handoff. Closing `dff49` on the board
waits on that push receipt.

## S0–S1 — Preflight and worktree/branch/remote inventory (read-only)

`git worktree list` shows exactly one entry (primary checkout, `main`).
`stash@{0}` ("concurrent-session WIP restored after accidental pop during N01
e2e bisection (not N01 work)") preserved untouched. `UCodeSurface.vue`
last touched by `6e90fcc9` (not in flight); untouched by this pass.
Method: local read-only `git status`/`rev-parse`/`worktree` per checkout plus
GitHub API (`gh api` repo/branch reads); nothing fetched, pushed, merged, or
deleted outside this repository.

| Repo | Local `main` | Remote `main` (API) | Match | Dirty / worktrees | Note vs K07 (2026-12-11) |
|---|---|---|---|---|---|
| uCore | `77a675ce…` | `77a675ce…` | match | clean / 1 | advanced; pinned |
| uCode | `1cc4262f…` | `1cc4262f…` | match | clean / 1 | advanced past K07 `c572d83a…` (other session) |
| uCodePlus | `f4cc9648…` | `f4cc9648…` | match | clean / 1 | unchanged |
| SonicScrewdriver | `9a384505…` | `9a384505…` | match | clean / 1 | unchanged; same 5 remote dependabot branches (names re-verified) |
| global-knowledge | `1634c288…` | `1634c288…` | match | 2 tracked `.pyc` modifications / 1 | advanced past K07 `3c4e5462…`; see ancestry correction below |
| uCorePub | `c0defc89…` | `c0defc89…` | match | clean / 1 | advanced past K07 `d66ec6c4…` |
| uCoreGoo | `74564ce7…` | `74564ce7…` | match | clean / 1 | unchanged |
| SnackMachine | `91eb927d…` | `91eb927d…` | match | clean / 1 | unchanged |
| HomeNook | `61157d42…` | `aa786a03…` | **drift** | **dirty (3 files) / 1** | local and remote SHAs differ, local tree dirty; direction not determined without a fetch (none performed); owner session, classified only |
| Groovebox | `d8bc03d3…` | `d8bc03d3…` | match | clean primary / **2** | detached worktree at `03e0964` still present; known K07 exception, classify only |
| wpmudev-agent | _(no local checkout)_ | `adf9d728…` | remote-only | — | no `~/Code/wpmudev-agent` on this machine (K07 had one at `92f40777…`); remote pushed 2026-12-13 |
| fredporter (profile) | `c3192510…` | `c3192510…` | match | clean / 1 | unchanged |
| bangle-io | _(remote only)_ | `4e589f9f…` | remote-only | — | unchanged; fork, AGPL-3.0 |
| uCode2 | _(remote only)_ | `a175b74e…` | remote-only | — | unchanged |

All local checkouts are `main`-only. **Branch protection recorded verbatim,
not claimed:** `gh api repos/fredporter/uCore/branches/main/protection`
returns HTTP 404 "Branch not protected"; `repos/fredporter/uCore/rulesets`
returns `[]`. Per-SHA CI is therefore evidence, not a gate; the gap stays
owed to `05a9a` (D4, N06 Q5 precedent).

**global-knowledge recovery history — correction to K07:** all ten
preservation/archive tags are present locally, and `ls-remote` confirms the
same tags remotely, including
`archive/branches/2026-12-02/plan/selective-canon-reconciliation` at
`5ef7c6b09bae522000424a12457ae42ae50e1e7a`. Proposal `1b19557a…` is an ancestor
of that tag tip (verified, exit 0) and is **not merged to `main`** — selective
canon delivery remains `7e8b4` C02 work, reviewed separately (D6). K07
recorded "no common ancestor"; measured merge-base of `main` and `5ef7c6b` is
`c69c46c…` ("Add prerelease version 0.1.0-dev"), so the two lines share that
root and diverge after it. No pull/merge was performed; the correction is
recorded, not acted on. The 2 dirty `.pyc` files are generated artefacts in
the sibling checkout — classified, not touched.

## S2 — Changed-product gate re-run at pinned SHA (no edits before this point)

- Governance/path checks exit 0: `check_backend_environment.py` (owned
  venv, Python 3.12.12), `check_home_path_policy.py` OK,
  `check_connection_capability_matrix.py --check` OK,
  `check_extension_register.py` OK, `check_app_catalogue.py` OK,
  `check_documentation_guides.py` OK, `check_seed_vault.py` digests match,
  `bash scripts/validate_planning_governance.sh` passed. `bash
  scripts/validate_all.sh` exit 0 (capability coverage 7 discovered / 10
  declared; route contract 19/19; extension manifests 2; corpus
  reconciliation digests match; duplicate routes 0 of 474 unique; legacy
  cleanup passed). `check_all.sh` was not run whole: its sibling
  global-knowledge steps are maintainer-machine-only (K07 precedent) and any
  such step is recorded as not run, never counted as a pass.
- Per-SHA CI at the pinned revision is green: run `49123192526`
  (`77a675ce…`, success; Backend Tests / Frontend Build / Planning
  Governance all success,
  https://github.com/fredporter/uCore/actions/runs/49123192526). This is the
  publication receipt S4 relies on.
- Backend (CI-faithful split invocation, as in `ci.yml`): `backend/tests`
  **2491 passed, 5 failed, 2 skipped**; `ucode_plus/tests` **10 passed**. The
  5 failures are exactly N06's named pre-existing local set
  (`test_knowledge_lint`, `test_maintenance_shadow_api`,
  `test_snackbar_standalone_contract`, `test_software_library`,
  `test_ucode_runtime_adapter`): they fail identically at the pinned SHA
  (this pass made no code edits before S2, so pinned tree == working tree
  for code) and are host-sensitivity failures (live sibling checkouts,
  installed extensions, host corpus) that CI's isolated checkout does not
  reproduce — proved by the green run above at the same SHA. Publishing set
  green in the same invocation shape: `test_docs_publish`,
  `test_publish_binder`, `knowledge/test_editions_install` (30 passed with
  `test_publish_binder` in the focused run). `smoke_split_repo_imports.py`
  and `validate_split_repo_packaging.py` exit 0.
  **Invocation trap recorded:** combining both test directories in one
  pytest invocation (`pytest backend/tests ucode_plus/tests`) relocates
  rootdir to the repo root, whose `pyproject.toml` carries no pytest config,
  so `backend/pyproject.toml`'s `asyncio_mode = "auto"` is lost and ~97
  async tests collapse with plugin errors (39 failed / 60 errors observed).
  That is an invocation artifact, not a product defect; CI runs the two
  suites in separate steps. No config change was made in this bounded card.
- Frontend: `vue-tsc` **exit 0** — the known-red baseline of the plan
  snapshot (6 `src/assistant-ui` errors; `vault-n01` missing-`react` fault)
  is resolved at this pinned SHA by `74de0c3f`/`77a675ce` (assistant-ui deps
  declared, hooks mounted in provider scope); recorded as superseded, not
  rediscovered. Full Vitest **113 files / 532 passed**. Production build
  (`vue-tsc && vite build`) exit 0 (`✓ built in 26.47s`; `@assistant-ui`
  "use client" bundling warnings only). `audit:actions` exit 0:
  `{"controls":1339,"missing":0}` — count drifted from the old 1136 as the
  plan predicted; recorded, not chased. (The audit regenerated
  `docs/plans/UI_ACTION_INVENTORY.tsv`; the regenerated file was restored
  uncommitted to keep this pass docs-only — the checked-in inventory is
  stale by the assistant-ui rows and its refresh belongs to a product card.)
- Browser: Playwright `e2e/workflow-cleanup.spec.ts` +
  `e2e/vault-n01.spec.ts` **20 passed** (19 + 1) in 28.6s — Round 2 fixture
  matrix green locally, matching its CI wiring since `7229483b`.
- `qualified: False` unchanged (`capabilities.py:267,279`). Final
  Qualification Round 1 (source + integration) is thereby recorded at the
  pinned SHA; Round 2 satisfied-by-code as above.

## S3 — Conditional gap closure

Not fired. No failure at the pinned SHA is both in-scope and new: the 5
backend failures are the pinned-comparison pre-existing set (D5), the
combined-invocation async collapse is an invocation artifact, and the
frontend known-red baseline no longer exists. CP1 skipped by design; no
production, test, spec, or CI file was changed. Test-run artefacts
(`UI_ACTION_INVENTORY.tsv` regeneration) were restored, and unrelated
concurrent-session formatting edits that appeared in the working tree
mid-run were restored uncommitted and left out of this pass entirely
(verified: only the three S5 docs are in the CP2 diff).

## S4 — Diff review and publication (as adapted, see deviation above)

Diff since the last closeout baseline reviewed: CP2 touches exactly the
three S5 docs; `git diff --check` clean; `check_home_path_policy.py` OK over
the tree. Remote `main` verified equal to pinned `77a675ce…` via GitHub API
at S0/S1. CP2 is committed on local `main`; per this round's instruction it
is **not pushed**, so no CP2 remote SHA or CI run exists yet — push + remote
SHA + per-SHA CI receipt are owed the moment the operator lifts the hold,
and board closure of `dff49` waits on that receipt.

## Placement and edges (recorded; board operator creates — no rows moved)

Keep `dff49` at Act 17 physically; semantic class **Wave-2 tail /
convergence input to `f1185`**. Proposed edges (operator first confirms the
live full IDs/columns for `e3da7`/`d903f`/`13473`/`efaca`, `6d43c`, `dff49`,
`f1185` — D2; this repo cannot verify the live board):

- **Hard predecessor (closure):** `dff49` **After `efaca`** (N05),
  transitively After `9a836`/`e3da7`/`d903f`/`13473` — all satisfied-by-code.
- **Soft coordinate:** `6d43c` N06 (shipped 2026-12-13; board flip owed).
  N07 does not work-block on N06's flip; both converge at `f1185`. No direct
  `a80a9` C04 edge (recorded repeatedly).
- **Hard only for live claims (not claimed here):** `55528` AV-03 / `a7e78`
  AV-04; canon `7e8b4`/`ec4f6`; Publish transport `98110`.
- **Follower (one new hard edge proposed):** `f1185` **After `dff49`**,
  hard-for-closure, in addition to its existing After `6d43c` + `2a4bc`.
  `f1185` may start planning early but must not close until N07's
  remote-SHA/CI record exists. If its closure text claims Round 3/4, that
  additionally waits on `55528`/`a7e78`; recommended text claims Round 1
  (+ Round 4 recording) only, `qualified: False` intact.
- **Unchanged followers:** `38478`, `5bf4a`, `c843c` stay Done/Reference
  After `f1185`; no direct `dff49` edge needed.
- **Explicit non-edges:** `15a98` F07, `05a9a` F08 (owns branch
  protection/release certification; N07 only records its absence); Act 1–16
  physical adjacency is queue truth, not dependency.

## Deferred (explicitly not this card)

Live Round 3/4 claims (disposable Google/Apple fixtures unidentified;
`55528`/`a7e78`/`60bc8`/`98110`); Linux native adapters (truthful
unsupported state); remote Drone enrollment and independent profile auth
(K09/K14); Apple Mail Message-ID key migration; WordPress task
endpoint/Forminator/HubSpot mapping; branch protection + release
certification (`05a9a`); catalogue promotions (`ucore-publish`/
`ucore-google`/`snackmachine` stay `discovered-unqualified`); sibling-repo
dispositions (Sonic dependabot branches, Groovebox detached worktree,
HomeNook drift, global-knowledge `.pyc` dirt — owner cards); the CP2 push
and its CI receipt (owed per deviation above); `distribution_system`/
`vendor/sources.yaml` overhaul; installed-canon update and 518-path
provenance review.

## Touch list

- `docs/handovers/N07_SOURCE_PUBLICATION_CLOSEOUT_2026-12-14.md` — this file.
- `docs/plans/WORKSPACE_COMPLETION_SPRINT_2026-11-10.md` — dated addendum
  only (history untouched).
- `docs/plans/UCORE_BACKLOG_DELIVERY_ORDER_2026-12-02.md` — 2026-12-14
  amendment (edges above; no rows moved).

Untouched: `UCodeSurface.vue`, `capabilities.py`, `engine.py`,
`WorkspaceSurface.vue`, all sibling repositories, installed canon, all code.



