# N06 consolidation closeout — C04/C06/C07 (2026-12-13)

Card: `6d43c`, N06 · Close consolidation C04/C06/C07. Bounded verification
+ one hermetic-pin repair + docs closeout only: no product code beyond the
checked-in test pin, no extension packages, no archival disposition, no
live accounts touched. Pinned start revision
`7cbed95fbe6b9edaa436f938d10fc4a9d552c73e` (clean `main`, one worktree).
Source plan: `docs/plans/CONSOLIDATION_SPRINT_2026-11-10.md`; board record:
`docs/plans/UCORE_BACKLOG_DELIVERY_ORDER_2026-12-02.md` (Wave 3 chain,
2026-12-13 amendment below). Operator decisions adopted as the plan's
recommended defaults: Q1 close on this repo's evidence + green CI rerun
(`a80a9` Q7 precedent); Q2 hermetic pin (S0 showed no register-data drift);
Q3 edges only, no row move; Q4 include the S3 garbled-sentence fix; Q5
per-SHA CI green accepted given no branch protection (K07 gap, recorded).

## S0 — CI run 47355761589 root cause

Run `47355761589` ("card 6d43c: N06 · Close consolidation C04/C06/C07",
2026-12-04) has `headSha=acb9065db5dbf17de58b8ad23ee9e3b643baa4ee`,
`conclusion=cancelled`, and no retained jobs (`gh run view --json jobs`
returns `[]`; `--log-failed` is empty). Its head predates the CI-stable
fix `a15cab9609e0b07604bbb2fa47d43136ad5d053a` ("Make the extension
register and cutover gate CI-stable", which allows an absent sibling repo
instead of failing as drift). `a15cab96` is an ancestor of pinned HEAD.
At pinned HEAD the same run shape is green: run `49090958368`
(`7cbed95f`, success; Backend Tests / Frontend Build / Planning
Governance all success,
https://github.com/fredporter/uCore/actions/runs/49090958368).
Root cause in one sentence: the named failure was the pre-`a15cab96`
partial-checkout drift on `acb9065d`, already repaired upstream; the
remaining exposure was that `test_checked_in_register_is_current` called
`check.check()` with live `settings.udos_root` / manifest discovery, so a
host with sibling checkouts or installed extensions could perturb it.

## S1a — Hermetic pin (CP1 `652ea23d`)

`backend/tests/test_extension_register.py::test_checked_in_register_is_current`
now pins `UDOS_ROOT`/`UDOS_HOME` to empty `tmp_path` roots, clears
`UCORE_EXTENSION_MANIFEST_PATHS`/`UDOS_CODE`/`ROOT`, and passes
`repo_root`, `discovered={}`, register/spec/requirements/catalogue paths
explicitly — mirroring the existing `findings_for(..., discovered={})`
fixture pattern. No checker or register-data change was needed; the CLI
entry point (`scripts/check_extension_register.py`, run by
`check_all.sh`/`validate_all.sh`) keeps full discovery strictness.

Verified (backend `.venv`, Python 3.12.12):

- isolated: `test_extension_register.py` 16 passed;
- CI-sim (`UDOS_ROOT`/`UDOS_HOME` empty roots): 16 passed;
- leak-sim (`UCORE_EXTENSION_MANIFEST_PATHS` set to live extensions): the
  checked-in test still passes;
- `python3 scripts/check_extension_register.py` exit 0;
  `validate_extension_manifests.py` exit 0 (2 discovered);
  `check_documentation_guides.py` exit 0;
- full `backend/tests`: 2414 passed, 1 skipped, 5 failed. The 5
  (`test_knowledge_lint`, `test_maintenance_shadow_api`,
  `test_snackbar_standalone_contract`, `test_software_library`,
  `test_ucode_runtime_adapter`) fail identically at pinned `7cbed95f`
  without this change (verified by stashing CP1) — pre-existing local
  failures, not introduced here; CI on `7cbed95f` is green (run
  49090958368). Per plan, closure waits on the CI rerun for this change,
  not on local green alone.

## S2 — C06/C07 verification (no re-work)

- `check_documentation_guides.py` exit 0. The 3 redirect rows in
  `docs/guides/README.md` match the `superseded-by` banners at line 1 of
  `docs/VAULT_BINDER_WORKFLOW_INTEGRATION.md`,
  `docs/UKNOWLEDGE_OFFLINE_LIBRARY_ARCHITECTURE.md`, and
  `docs/plans/KNOWLEDGE_READER_ALIGNMENT_2026-11-09.md` (all recorded
  2026-12-04).
- C07 claims: `0ea555b` corrected Sonic/HomeNest surfaces; the sprint
  plan (lines 57/65) records Sonic's scope as diagnostics, explicit
  intake and offline lookup, and HomeNest's first release as Linux
  Steam gaming/media — matching the register rows (`sonic`:
  diagnostics/explicit intake/offline library only, no disk-writing;
  `homenook`: standalone player/console surface). No registry rows were
  changed by C07 (`uCode2`/`homenook`/`sonic` alias chain stands).

## S3 — Prose micro-fix

Removed the garbled duplicated clause at `docs/EXTENSION_REGISTER.md:58-60`
("…A product name, an unpopulated directory product was renamed).").
Prose only, outside the register markers; checker still exits 0.

## S4 — Changed-product gates

- `check_backend_environment.py` exit 0 (owned Python 3.12).
- Planning-governance equivalents exit 0: `validate_capability_requirements.py`,
  `validate_docs_nonregression.py`, `check_documentation_route_contract.py`
  (19/19), `audit_duplicate_routes.py` (0 duplicates),
  `validate_legacy_settings_cleanup.py`, `validate_planning_governance.sh`,
  `check_home_path_policy.py` (OK), `git diff --check` clean.
- Frontend type-check/test: not run — no frontend file touched
  (`a80a9` precedent); CI frontend job is green on pinned HEAD.

## Placement and edges (reaffirmed, no rows moved)

Keep `6d43c` at its current Act-18 physical row — semantic home **Wave 3 —
consolidation closeout**, not sequential Act work. Edges (operator creates;
confirm `c68be`/`1a80a`/`2ecec` still name C05/C06/C07 on the live board
first): `6d43c` **After `a80a9`** (hard), **After `1a80a`** and **After
`2ecec`**; transitively After `98110`/`7e8b4`/`2a4bc`. Followers:
`f1185` **After `6d43c`** (hard, final predecessor); `38478` Done/Reference
After `f1185`, not a predecessor of anything; `dff49` N07 converges at
`f1185` with no direct C04 edge; `60bc8` consumes the C04/C06 register and
is not blocked by N06. This matches the records already in
`UCORE_BACKLOG_DELIVERY_ORDER_2026-12-02.md` (2026-12-11 C04 amendment,
2026-12-12 umbrella amendment) and `CONSOLIDATION_SPRINT_2026-11-10.md`
(lines 117/198-199); this pass reaffirms them and moves no rows.

## Deferred (explicitly not this card)

SnackMachine/uCode2 runtime install/removal qualification and owner-repo
manifests; `discovered-unqualified → reviewed` promotions; any archival
disposition (gate requirements stand); in-tree/vendor retirement; live
Google/Apple/WordPress rounds; `main` branch protection (pre-existing K07
gap — green CI is per-SHA evidence, not a gate).
