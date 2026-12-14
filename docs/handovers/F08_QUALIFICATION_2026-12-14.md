# F08 / C10 — Qualification and checkpoint release (05a9a), 2026-12-14

Card: `05a9a`, P0, F08 / C10 · Qualification and checkpoint release.
Pinned revision: `8e0a8216bb0db6348ff5eadbc3a942fda1adc4be` (clean `main`,
one worktree, `git pull --rebase --autostash` = already up to date).
This round was instructed: **do not push, do not open a PR, do not edit
anything outside this repository.** Every checkpoint below is therefore
committed locally on `main` only and **not pushed**; the push + remote
CI receipt is owed outside the round (79cd1 / N07 precedent).

Source plan: the F08/C10 plan turn in this session (subtasks 0–6,
checkpoints CP1–CP3, decisions D1–D7). Operator decisions D1–D7 were
not answered in this round; each adopted below is the plan's
recommendation, recorded so dissent is easy.

## 0 — Preflight (verified in this checkout)

- HEAD `8e0a8216`, tree clean, one worktree.
- Fix commit `557ee29` ("ci: fix red main — tasker NameError, vault-env
  leak, stale uCode pin", 2026-12-10) is an ancestor of HEAD.
- Both CI uCode checkouts pin `154a9c1…` (`.github/workflows/ci.yml:97,145`);
  uCodePlus pin `f4cc9648…` matches the local sibling HEAD exactly.
- `UCodeSurface.vue` (7,055 lines) last touched by `0bf8b8ab` (79cd1
  CP2–CP4) — not under active edit; the file was **not edited** here.
- Pinned `@udos/gridcore` verified read-only at the pin
  (`git show 154a9c1…:packages/gridcore/src/terminal/host-commands.ts`):
  `HostCommand` carries `library.list`, `library.run`, `teletext.open`,
  `sonic`, `help`. Local uCode HEAD (`9f90153`) is ahead of the pin, but
  `host-commands.ts` is unchanged pin→HEAD (diff = 0 lines), so local
  type-check/build evidence is pin-equivalent for the TS2339 surface.
- Remote CI at the pinned SHA is **green**: run `49204511029`
  (8e0a8216, success 2026-12-14T03:19Z), preceded by successes
  `49201296273`, `49190172306`, `49185443617`, `49184514560`.

## 1 — Verdict on the returned CI feedback (d48763f)

Commit `d48763f` (2026-12-08) did **not** break CI. It touched exactly
one file (`docs/plans/UI_ACTION_INVENTORY.tsv`); its parent `9eb6612`
carried the identical red signature (Governance ✅ / Frontend ❌ /
Backend ❌). Main was already red; F08 inherited the red tree. Root
causes, fixed by `557ee29` and verified operative here:

- **Frontend TS2339**: at old pin `5dbba73…`, `HostCommand` lacked
  `help`/`teletext.open`, so the guard remainder narrowed to `never`.
  Fix = pin bump to `154a9c1…`, not a surface edit.
- **Knowledge + settings failures**: job-wide `UDOS_VAULT_ROOT` etc.
  outranked fixture tmp roots. Fix = autouse `_isolate_vault_root_env`
  (`backend/tests/conftest.py:32-36`). Env > persisted precedence is
  the documented contract and was not changed.
- **Tasker NameError**: fixed in the same commit; tasker tests pass
  under leaked env (§2).

## 2 — Reproduction under leaked CI env (subtask 1)

With the full CI job env exported (`UDOS_HOME=$PWD/.ci-udos`, vault /
shared / public roots, `UFLOW_TASKS_DIR`), the three Dec-08 failing
tests plus `test_tasker_sync.py` → **6 passed**. The Dec-08 failures
pass under the exact conditions that broke them. **Subtask 1b does not
fire; CP1 is empty — zero production-code change** (decision D7).

## 3 — Full CI-equivalent gate run (subtasks 2–3)

| Job | Command | Result |
| --- | --- | --- |
| Governance | `validate_planning_governance.sh` | ✅ |
| | `validate_capability_requirements.py` | ✅ 7 keys / 10 declared |
| | `validate_docs_nonregression.py` | ✅ |
| | `check_documentation_guides.py` | ✅ |
| | `check_documentation_route_contract.py` | ✅ 19/19 |
| | `validate_extension_manifests.py` | ✅ 2/2 |
| | `audit_duplicate_routes.py` | ✅ 488 routes, 0 dup |
| | `validate_legacy_settings_cleanup.py` | ✅ |
| | `check_home_path_policy.py` | ✅ OK |
| Backend | `check_backend_environment.py` | ✅ Python 3.12 |
| | `smoke_split_repo_imports.py` | ✅ route_count=573 |
| | `check_seed_vault.py` | ✅ digests match |
| | `validate_split_repo_packaging.py` | ✅ |
| | `pytest -q backend/tests` (leaked env) | 2538 passed, **5 failed**, 3 skipped (§4) |
| | `pytest -q ucode_plus/tests` | ✅ 10 passed |
| Frontend | `pnpm install --frozen-lockfile` | ✅ |
| | `pnpm --dir frontend-vue run type-check` | ✅ exit 0 |
| | `pnpm --dir frontend-vue run build` | ✅ exit 0 |
| | `pnpm --dir frontend-vue run test -- --run` | ✅ 114 files / 551 tests |
| Card gate | `audit:actions` | ✅ 1332 controls, 0 missing (CP2) |
| | credential scan of diff | ✅ no hits |
| | `git diff --check` | ✅ clean |

Not run: Playwright e2e (`format-smith`, `workflow-cleanup`,
`vault-n01`) — no browser channel this round (79cd1 precedent). The
post-push CI receipt remains owed (§6).

## 4 — The 5 local backend failures (not CI failures)

Under leaked env the full suite reported 5 failures. Re-run **without**
the leaked env: 4 still fail, 1 passes (docker). Classification:

1. `test_ucode_runtime_adapter.py::test_terminal_websocket_protocol_contract`
   — **companion-version skew, local only.** Asserts
   `ready["runtime"] == "ucode-bbc-basic"`. The pinned uCode runtime
   (`154a9c1…:ucode_runtime/terminal_runtime.py:233`) sends exactly
   `ucode-bbc-basic`; local sibling HEAD (`9f90153`, sprint2-terminal
   successor contract `9816dbf`) renamed it to `ucode-terminal`.
   Passes at the CI pin (remote run 49204511029 green). Owed: the
   companion contract round retires/updates the assertion, or the CI
   pin bumps after companion-side verification (D4 — held at
   `154a9c1` this round).
2. `test_knowledge_lint.py::test_the_real_corpus_passes` —
   **out-of-repo corpus drift.** Lints `~/Code/global-knowledge`
   (edits forbidden outside this repo); `feed.md` is stale against its
   source. Skips in CI (corpus absent).
3. `test_software_library.py::test_the_checked_in_library_matches_its_sources`
   — **out-of-repo corpus drift.** Same root: `~/Public/global-knowledge`
   dataset vs builder output. Skips in CI.
4. `test_snackbar_standalone_contract.py::test_launcher_discovery_hides_absent`
   — **allowlist drift.** Discovery returns installed launcher
   `homenook` (`backend/app/snackbar/modules/launchers.py:91`),
   absent from the test's expected-id tuple. Owed to the snackbar
   owner; not edited here (outside F08's bounded scope).
5. `test_offline_reading_pack_docker.py::…preserves_output` —
   **local-runtime dependent.** Passes without leaked env; Docker
   dependent. Skipped/green remotely.

None of the five is the Dec-08 failure class, and none reproduces on
remote CI at this SHA. F08 certifies the foundation checkpoint scope
with named remainders, not a clean sweep it cannot evidence.

## 5 — Action inventory (CP2)

`pnpm --dir frontend-vue run audit:actions` exit 0 (1332 controls,
0 missing, no unresolved handlers). Regenerated
`docs/plans/UI_ACTION_INVENTORY.tsv` only (+127/−118): captures
Dec 08–14 surface churn (F07/C08 reader toggles in
`DocumentReaderDrawer.vue`, `assistant-ui` approval tools,
`ChatBubblePanel.vue` relocation). No hand edits. Committed alone as
`df325294` (CP2) — never bundled with a code fix, per the plan.

## 6 — What this round does NOT claim (deferred, with owners)

- **Live empty-Workflow proof and actual Terminal proof** on the
  operator machine with disposable fixtures (Slice-1 demonstration):
  owed to the operator's browser pass. Not run here.
- **Versioned artifact + clean-install / platform smoke** (`:324`):
  still open.
- **Linux qualification** (AV-04): independent of this macOS run.
- **Branch protection / protected-PR gate** (K07 gap): `main` has no
  branch protection; per-SHA green CI is the evidence (D2 adopted).
  Enabling protection is operator-owned.
- **Playwright e2e evidence** (format-smith / workflow-cleanup /
  vault-n01): owed to the operator's browser pass.
- **Push + remote receipt** for CP2/CP3: owed outside the round
  (round instruction forbids push).
- **Local backend remainders** (§4 items 1–5): companion contract
  round, global-knowledge corpus owner, snackbar owner.
- Cronova cutover `94e2c`, AV-03 live sync `55528`, adaptive
  routing/Hivemind, Kanban smoke: explicit no-edges (below).

## Board placement (recorded in the delivery-order amendment)

Keep `05a9a` physically in the Plan lane; **no rows moved**; edges
only (physical adjacency is queue truth, not dependency truth).
Hard-After for closure: `79cd1` (GridCore migration), `f1185` (C08
closeout), `15a98` (F07/C08 polish) — all shipped and read as evidence
inputs this round. Soft-After: `ae2f0` (K05/C09 reconciliation).
Explicit no-edge: `55528`, `94e2c`, `80696`, adaptive
routing/Hivemind, `b8c39`, Act 1–5 feature cards — F08 qualifies the
foundation checkpoint scope, not the whole board. `05a9a` precedes
any release claim and the versioned-artifact / clean-install
follow-ons. Live full IDs/labels/columns must be operator-confirmed
before any edge creation; the row remains open until the operator
flips it after push + remote receipt.

## Decisions adopted (plan recommendations; operator may dissent)

- **D1 (scope):** foundation-checkpoint qualification, not
  whole-board release — per roadmap `:112/:324`.
- **D2 (publication gate):** per-SHA green CI as evidence-not-gate
  (N06/K07 precedent); protection enablement is operator-owned. This
  round additionally forbids push, so the receipt is owed (§6).
- **D3 (live proofs):** deferred to a later operator-machine pass.
- **D4 (companion pin):** held at `154a9c1`; local-HEAD skew recorded
  (§4 item 1), not adopted.
- **D5 (board edges):** edges-only, no row move (above).
- **D6 (stale card):** `94e2c` confirmed no-edge to F08; re-dating is
  a separate operator act.
- **D7 (zero-code outcome):** accepted — reproduction passed, so the
  scoped correction is evidence-only (CP2/CP3 docs commits). CP1 is
  empty by design.
