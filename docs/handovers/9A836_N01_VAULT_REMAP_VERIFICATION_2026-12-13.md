# `9a836` N01 · Finish Vault remapping and legacy navigation — verification-and-residuals handover (2026-12-13)

Card: `9a836`, N01 · Finish Vault remapping and legacy navigation.
Acceptance evidence: Vault selects the shared shell browser; old
local/Snackbar links preserve collection/record context; route tests and
narrow keyboard checks; no connection database relabelled as filesystem
content. Pinned revision `03ccf85459db13d40e246ca9934ea4c7f80e9aa1`
(clean `main`, one worktree; `git pull --rebase --autostash` already up
to date). Board record:
`docs/plans/UCORE_BACKLOG_DELIVERY_ORDER_2026-12-02.md` (2026-12-13
amendment); sprint record: dated addendum in
`docs/plans/WORKSPACE_COMPLETION_SPRINT_2026-11-10.md`. Operator
decisions D1–D6 from the plan round were not separately answered in
this session; each is recorded below with the plan's recommendation
adopted, so dissent is easy. Final closure standard remains the board
operator's.

## Verdict

Satisfied-by-code verification + residuals closure (D1). The 11–12
December 2026 N01 closeout is present and correct in-tree and was
re-verified, not rebuilt: settings-derived roots (defaults
`~/Documents/Vault`, `~/Documents/Shared`, `~/Public`; Global =
`<public>/global-knowledge` read-only), the five named scripts resolving
via `scripts/vault_roots.py`, settings-derived backend discovery,
mode-only shell-browser selection on direct `/vault` entry, legacy
`workspace=local|vault` / Snackbar navigation preserving
collection/account/record context (provider never lands on `/vault`;
bare `tab=connections` stays put), and disposable-root qualification
all reproduced green.

## Subtask results (plan order)

- **S0–S2 re-verification:** clean tree at pinned revision; focused
  backend set (`test_script_vault_roots`, `test_configured_vault_roots`,
  `test_plate_destroy_guard`, `test_home_path_policy`,
  `test_canon_readonly`, `test_canon_publish`) 40 passed;
  `scripts/check_seed_vault.py` digests match the plate; home-path
  policy OK; frontend `workspaceRoutes` (19) + `workspaceRedirect` (9) +
  `vaultPaths` + `VaultRecordsSurface` (9) + knowledge suites green.
- **S3 / CP1 (`e016749b`):** display-literal residuals closed.
  `KnowledgeIndex.vue` lede and `LocalWikiReader.vue` diff-modal
  baseline now read `vaultPaths.effective.public` instead of the static
  `~/Public/global-knowledge`; `README.md` topology lines name the
  configured roots (defaults `~/Documents/Vault`, `~/Documents/Shared`,
  `~/Public`) instead of legacy `~/Vault`/`~/Shared`. New
  `KnowledgeIndex` test pins lede prose following a customised public
  root (wiki source keys `vault`/`shared`/`public` unchanged).
- **S4 / CP2 (`e5c75394`):** canon-guard decision (D3) — derive-only.
  `canon_roots()` now derives `<settings.public_vault_root>/global-knowledge`
  (env > `vault_paths.json` > `~/Public`) plus an explicit
  `UDOS_CANON_ROOT` override; the hard-coded `~/Public/global-knowledge`
  seed literal is gone. Pinned by
  `test_canon_roots_follow_configured_public_root`: a disposable custom
  public root's `global-knowledge` write is refused before disk touch,
  and the legacy default location is unprotected once customised away.
- **S5 / CP3 (this commit):** closeout docs — sprint addendum,
  delivery-order amendment (edges only, no rows moved), this handover.

## Evidence

- Backend focused set: 40 passed (incl. canon guard + publish).
- Frontend full suite: 112 files / 528 tests passed.
- `vue-tsc`: 6 pre-existing errors, all under `src/assistant-ui/`,
  identical before/after (stash-compared) — not N01 scope; no new
  errors introduced by CP1/CP2.
- `python3 scripts/check_home_path_policy.py`: OK.
  `python3 scripts/check_seed_vault.py`: digests match the plate.
  `git diff --check`: clean.
- Playwright `e2e/vault-n01.spec.ts`: **blocked locally, pre-existing.**
  The page fails to mount with `Could not resolve "react" imported by
  "@assistant-ui/tap"` (`frontend-vue/node_modules/react` absent).
  Reproduced identically at the pinned revision (CP1/CP2 stashed), so
  not an N01 regression. The dependency fix is in a concurrent
  session's uncommitted change (`frontend-vue/package.json`,
  `pnpm-lock.yaml`, plus backend test tweaks), preserved untouched as
  `stash@{0}` ("concurrent-session WIP restored after accidental pop
  during N01 e2e bisection") — its owner should land it, after which
  the 390px keyboard case (already CI-wired in `.github/workflows/ci.yml`)
  should be re-run. A stale third-party Vite dev server on
  `localhost:5175` also means the Playwright config's
  `reuseExistingServer: true` can silently reuse a foreign server in
  future local runs.

## Operator decisions recorded (D1–D6)

- **D1 disposition:** accept satisfied-by-code verification + residuals
  closure (adopted).
- **D2 board truth:** edges-only, no rows moved; `9a836` stays After
  `f919b`; `e3da7`/`d903f`/`13473`/`efaca` existence on the live board
  is for the board operator to confirm before edge creation.
- **D3 canon guard:** derive-only from settings + explicit override
  (adopted over keep-both; see CP2). Protecting a customised-away
  legacy location is intentionally dropped — single source of truth.
- **D4 prose sweep scope:** display surfaces + README only (adopted);
  service docstrings untouched (zero functional effect; N06 docs if
  ever wanted).
- **D5 Dec 11 dispositions:** Q1 mode-only sidebar, Q2 Wizard-clone
  dataset, Q3 no moves/copies, Q4 optional `--repo`, Q5 shared
  helper/no-mkdir-on-resolve, Q6 seed→`fb070` — all stand unchanged.
- **D6:** 548/1280px + light/dark stays with N02 (`e3da7`), not pulled
  into N01 acceptance.

## Deferred (unchanged owners)

548/1280px + light/dark Workflow matrix → N02; provider parity →
N03/N04; governed sync → N05 (`55528`/`a7e78`); seed distribution →
`fb070` K11; content migration → `90aa6` K12 (old roots stay read-only
until then — this round moved nothing); installed-canon update →
`7e8b4`/`ec4f6`; live Google/Apple/WordPress Rounds 3–4 →
`55528`/`a7e78`; the missing-`react` dependency fix and the
`src/assistant-ui` type errors belong to the concurrent session owning
`stash@{0}`.

No push, no PR (per round instruction). Commits on `main`: CP1
`e016749b`, CP2 `e5c75394`, CP3 this commit.
