# K11 — Distribution-ready seed user vault, closure pass (card `fb070`)

Date: 2026-12-13 · Owner: uCore Engineering · Board: K11, physical Act-17
row kept as queue truth (edges only, no rows moved). Pinned revision:
`3a5807383fa09ed3e9bcb7f6015361ca51b1d515`.

**K11 is not closed by this pass.** The bounded first pass shipped
2026-12-11 (`docs/handovers/K11_SEED_USER_VAULT_2026-12-11.md`); this
closure pass records that its hard/hard-for-closure gates are now
satisfied-by-code on `main` (`8707b` K10 — qualified 2026-12-13;
`a46e5` K09 — shipped 2026-12-11; soft `ec4f6` K03, `7e8b4` C02,
`9a836` N01 likewise satisfied-by-code). Flipping `fb070` to Done is the
board operator's call (D1); this repo records evidence and edges only.

## Placement and edges

Edges restated in `docs/plans/UCORE_BACKLOG_DELIVERY_ORDER_2026-12-02.md`
(K11 closure amendment, 2026-12-13), extending the 2026-12-11 amendment
at :712-745: `fb070` hard-After `8707b` (hard for closure,
satisfied-by-code); hard-for-closure After `a46e5` (satisfied-by-code
since 2026-12-11); soft After `ec4f6`/`7e8b4`/`9a836` (satisfied-by-code).
No edge to `40b08` (Act-18 adjacency); `90aa6` K12 is a content follower
(may run in parallel, supplies candidates *into* this package shape);
no new edge to `3f392` K13. Follower: `2c647` K14 hard-After `fb070` for
its own closure. Operator decisions D1–D7 adopted as recommended:
satisfied-by-code closure standard; seed gate mirrors `canonical_role`;
gate wired in both `validate_all.sh` (6d) and CI backend-tests; content
frozen at 2 files v3.1.0 `CC0-1.0` builtin; frontend untouched; stay
digest-only (no Ed25519 root); receipt stays `$UDOS_HOME/data/seed_install.json`.

## What shipped (closure pass)

- **S0 — Pre-flight on pinned `3a580738`** (clean `main`, one worktree):
  `check_seed_vault.py` exit 0; seed suites 24 passed. No competing
  session change in flight.
- **S1/CP1 (`601d9da3`) — Auth-drift fix** (`backend/app/api/user_workflow.py`,
  `backend/tests/test_seed_vault_api.py`): `_require_seed_authenticated()`
  now mirrors `curation_api._require_authenticated` on the K09 matrix —
  the raw stored string is crossed through `human_roles.canonical_role`;
  guest residue, unknown strings and device-profile strings
  (`crypt`/`drone`) resolve needs-attention → 403, same text. Any human
  role may seed their own vault (no Wizard requirement): legacy `user`
  passes via the legacy-knight crosswalk, `sorceror` via the K09 alias
  (both pinned). K10 CP1 (2026-12-13) had already crossed the curation
  gate; this closes the drift where a device string was refused by
  curation but accepted by the seed endpoint.
- **S2/CP2 (`f9bf28b8`) — Gate wired**: step 6d in
  `scripts/validate_all.sh` (`python3 scripts/check_seed_vault.py`, after
  K12's 6c) and a `Validate seed vault package (K11)` step in the CI
  `backend-tests` job (deps installed there; not planning-governance,
  which installs only `aiohttp`+`pyyaml`).
- **S3 — Qualification re-run** (evidence below; no code).

## Verification

Automated on this pass's HEAD (`f9bf28b8`): seed suites
`test_seed_vault_package` (9), `test_seed_vault_install` (9),
`test_seed_vault_api` (11 — 6 pre-existing + 3 new refusal identities +
5 parametrized human-role passes incl. `user`/`sorceror`; preview still
zero-write); legacy lane `test_user_workflow_seeding` (1),
`test_api_user_workflow` (7), `test_shared_markdown_intake` (7 passed,
1 skipped — plain-lane `created_count == 2`, `list_binders() == []`,
edited README preserved); K10 suites unchanged
`test_curation_pipeline` (13), `test_curation_jobs` (13),
`test_curation_api` (11), `test_curation_skills` (5). Combined run:
**86 passed, 1 skipped**. Gates: `check_seed_vault.py` (digest match;
`--json` `"ok": true`), `bash scripts/validate_all.sh` incl. step 6d,
`check_home_path_policy.py` OK. All qualification used disposable roots
(`tmp_path` vaults/data dirs); no live Vault/Shared/canon writes.
Frontend untouched, so `vue-tsc`/vitest are not gating this pass.

## Explicitly not claimed / deferred

K11 board closure (operator's call, D1); K12 content supply into the
package shape, optional example packs behind explicit import, and
pinning `plates/vault/shared_workspace_seed.yaml` (currently unpinned;
follower lane `90aa6`); first-run/setup UI, auto-seeding on activation
and opt-out toggle (nothing auto-triggers seeding today — opt-out by
construction; UI belongs to the setup lane, `a05d6` K08 owner);
signing (digest-only until an Ed25519 trust root is chosen — K14 D2,
inherited via `2c647`); per-file selective import UI, downgrade path,
multi-seed selection; legacy Sandbox-Binder migration; any
Layer-0/canon interplay (`ec4f6` owns editions). Untouched owners:
`human_roles.py` matrix itself, `curation_pipeline.py`, `editions.py`,
identity store, all frontend, `UCodeSurface.vue`.
