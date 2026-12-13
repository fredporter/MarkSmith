# K10 — Qualify the shared curation pipeline (card `8707b`)

Date: 2026-12-11 · Owner: uCore Engineering · Board: K10, physical Act-16
row kept as queue truth (edges only, no rows moved).

**K10 is not closed.** This pass ships the bounded dry-run fixture pass
only. Closure waits on `a46e5` K09 (hard-After for closure, currently
unsatisfied): no Wizard/canon permission qualification is claimed.
`1683f` A06 is satisfied-by-code (shipped 2026-12-10).

## Placement and edges

Edges recorded in
`docs/plans/UCORE_BACKLOG_DELIVERY_ORDER_2026-12-02.md` (K10 amendment):
hard After `1683f` A06 (satisfied); hard for closure After `a46e5` K09
(unsatisfied); soft/satisfied After `60784` A05, `a80a9`/`780ec`,
`ec4f6` K03. Explicitly no edge to `22c21` A02, `1d243` K06, `791b3`
for the manual pass. Followers: `fb070` K11 hard-After `8707b` (report
schema + classify labels are its content contract); `90aa6` K12
semantically after K10's contract; `2c647` K14 transitively; `3f392` K13
soft consumer. Operator decisions D1–D8 adopted as recommended:
edges-only; dry-run-only; five stage skills in one module; gate =
authenticated non-guest (today's predicates, nothing invented); AI seam
+ fake only; caps mirror roundtable (depth 20 / attempts 3); classify
vocabulary below; state at `$UDOS_HOME/runtime/curation/curation.db`.

## What shipped (bounded first pass, synthetic fixtures only)

- **S1 — Pure pipeline core** (`backend/app/services/curation_pipeline.py`,
  report schema `ucore.curation/1`): five pure stage functions over an
  explicitly selected batch of server-resolved refs
  (`{root: user|shared, path: <relative>}` under `settings.vault_paths()`).
  Absolute paths, traversal, symlinks at any component, directories, the
  `public` canon root and missing files are refused by name; caps: 50
  items, 5 MiB per file. Inventory records sha256/size, `web:` UID
  (declared `uid` frontmatter wins, else derived from the intake source
  URL), source revision (intake payload digest, else content hash) and an
  intake-frontmatter digest. Normalize renders through the shipped intake
  pipeline in memory (byte-stable re-render; deterministic epoch stamp
  where no capture time is recorded) and emits a unified diff per item.
  Classify is rules-only: licence-allowed -> `seed` (shared root) /
  `shared` (user root); other known licence -> layer label
  (`personal`/`shared`); unknown licence -> `needs-attention`, never
  guessed; `canon` is in the vocabulary but never assigned in pass 1.
  Reconcile dedupes by content hash (`content_duplicate_of`, first by
  sorted ref is canonical) and by UID; original IDs/hashes preserved.
  Validate layers intake check + overlay preflight (home-path/credential
  leaks and invalid frontmatter are errors) + licence check. The content
  digest covers schema + items only — no timestamps, no job envelope, no
  AI block — so the same batch twice yields identical digest and diff.
  Zero writes: source hashes asserted unchanged in tests.
- **S2 — Durable queue** (`CurationQueue`, same service file, modelled on
  `RoundtableQueue`): SQLite `$UDOS_HOME/runtime/curation/curation.db`
  (removal = delete that visible file), single-flight worker, per-stage
  incremental persistence, restart resumes at the first missing stage
  without redoing persisted stages, cooperative cancel between stages
  keeps partial stage results, attempts 3 / depth 20 / 120 s job deadline,
  explicit-UUID `mission_id` only, `dry_run:false` refused at enqueue.
  Lifecycle wired in `backend/app/core/snackbar.py` alongside the
  roundtable/app-run contexts (no second lifespan).
- **S3 — API + Unified Queue** (`backend/app/api/curation_api.py`,
  registered in `backend/app/api/routes.py`): `POST /api/curation`
  (202 + job_id), `GET /api/curation` (list, `active`/`mission_id`
  filters), `GET /api/curation/{job_id}`, `GET /api/curation/{job_id}/diff`,
  cancel/retry. Every handler requires an authenticated non-guest profile
  (D4 today-predicates); guests/unauthenticated get 403. Projection via
  `unified_queue.py` (`kind="curation"`, stage buckets,
  `retry_safe` = failed/cancelled below attempts cap, `auto_retry=false`)
  and `queue_api.py` pass-through guarded like roundtable/app-run.
- **S4 — Optional-AI seam**: adviser callable recorded in a non-mutating
  `ai` block (`enabled:false`, `status:not-run` by default; injected fake
  in tests). Suggestions are forced `applied:false` /
  `output_kind:draft` and excluded from the content digest — off vs
  fake-on yields an identical digest and items. No Ollama call or import.
- **S5 — Skills publication** (`backend/app/skills/builtin/curation.py`):
  five stage skills (`curate_inventory`, `curate_normalize`,
  `curate_classify`, `curate_reconcile`, `curate_validate`) delegating to
  the same pure core, published through A06's gates: v2 entry in
  `backend/app/skills/catalogue.json` plus `skill-curate_*` entries in
  `config/app-catalogue.json` (43 total). Skill output equals pipeline
  stage output on the fixture batch (pinned in tests); a disabled skill
  is refused by the registry before any run. No changes to
  `skills/base.py`/`registry.py`.

## Explicitly not claimed / deferred

Any apply/write leg (Vault/Shared/seed/canon writes — K03/K09 territory);
frontend panel (pass 1 has no UI; `UCodeSurface.vue` untouched);
scheduled/unattended runs (needs `791b3`); real model wiring for the AI
seam; Originals/`sources.json` convergence (pass 1 reads hashes and
frontmatter, migrates nothing); live-corpus runs (K12's job — pass 1 is
synthetic-fixture only); K11 seed packaging itself (the report schema +
classify labels are its content contract); Wizard/canon permission
qualification (K09). Untouched: `identity.py`, `intake_service.py`,
`markdown_import_pipeline.py`, `research_queue.py`,
`roundtable_jobs.py`, all frontend, `scripts/device_curate.py`.

## Verification (manual fixture demo shape)

Enqueue a batch -> poll status -> read report/diff -> cancel mid-run
(partial stage results kept) -> restart (resume at first missing stage)
-> guest profile 403. Automated equivalents: `test_curation_pipeline`
(12), `test_curation_jobs` (11), `test_curation_api` (6, incl. S4 seam),
`test_curation_skills` (4), extended `test_unified_queue` curation
projection + mission filter. Gates: `check_app_catalogue.py`,
home-path policy, duplicate-route audit, `validate_all.sh` (see round
record). Frontend untouched, so vue-tsc/vitest are not gating this pass.

## Qualification pass — 2026-12-13 (card `8707b`, this round)

The bounded pass above shipped before its hard-for-closure predecessor
`a46e5` K09. That gate is now satisfied-by-code (K09 shipped
2026-12-11: canonical Wizard/Sorcerer/Knight matrix in
`backend/app/services/human_roles.py`, alias-only `sorceror`, direct-API
enforcement with bypass tests). This qualification round re-proves the
K10 acceptance line — *same selected batch inventoried, normalized,
classified, reconciled and validated with deterministic output; AI
optional and traceable; dry-run diff/cancel/retry/recovery* — against
the K09 matrix and the A06 registry lifecycle, and repairs the defects
the proof exposed. No apply/write leg, no frontend, no new capability
was added; pass 1 stays dry-run only.

- **CP1 — K09 role-matrix gate** (`90e7e14d`): `curation_api` now crosses
  the raw stored role through `human_roles.canonical_role` instead of
  string-comparing `guest`. Human roles (wizard/sorcerer/knight, the
  `sorceror` alias and legacy WordPress strings) pass the dry-run legs;
  the guest residue, unknown strings and K14 device-profile strings
  (`crypt`/`drone`/`tomb`/`ghost`) resolve needs-attention and are
  refused 403, with no display-toggle or header route to elevation. A
  `_require_curate_canon` helper pins the Wizard-only `curate_canon`
  capability for a future apply leg (no route calls it in pass 1; the
  `public` root stays refused in the core). Tests:
  `test_curation_api_human_roles_pass`,
  `test_curation_api_unknown_and_device_roles_refused`,
  `test_curate_canon_gate_is_wizard_only`.
- **CP2 — JSON-safe determinism + adviser containment** (`2e18ff9b`):
  reproduced (a) YAML frontmatter loading `captured_at` as a date and a
  `.nan` float crashing the canonical digest with `TypeError`, and
  (b) a raising adviser crashing `run_pipeline`. `_json_safe` now
  coerces dates/non-finite floats/sets/keys to strict-JSON shapes before
  digesting or persisting, and adviser exceptions become
  `ai.status: "failed"` trace in the non-digest block with suggestions
  sanitized and capped at 50. Tests:
  `test_yaml_typed_frontmatter_is_json_safe_and_deterministic`,
  `test_ai_seam_adviser_failure_is_trace_only`,
  `test_ai_seam_suggestions_are_json_safe_and_capped`.
- **CP3 — Lifecycle + publication pins** (`89a961b0`): restart at the
  attempts cap fails honestly with partial stages kept and retry
  refused; a cancelled job is never resurrected by reopening; each
  `curate_*` skill is pinned as a reviewed `skill-curate_*` entry in
  `config/app-catalogue.json` (the row the A06/K13 consumers present).
  Tests: `test_interrupted_at_attempts_cap_fails_on_restart`,
  `test_cancelled_job_stays_cancelled_after_restart`,
  `test_curation_skills_published_in_app_catalogue`.

Still deferred (unchanged from pass 1): any apply/write leg
(Vault/Shared/seed/canon writes — K03 territory, Wizard-gated via CP1's
helper when it lands); frontend panel; scheduled/unattended runs
(`791b3`); real model wiring for the AI seam; Originals/`sources.json`
convergence; live-corpus runs (K12). K10 closure remains the board
operator's call now that the K09 hard-for-closure edge is
satisfied-by-code; this pass claims qualification of the shipped
contract, not closure.
