# K12 — Reconcile archive material by knowledge layer (card `90aa6`)

Date: 2026-12-13 · Owner: uCore Engineering · Import key:
`78fa85df67f235d6a390` · Pinned revision:
`7cddf68e58bbd6232306e5d931f9ff4a9f6468a9`

**K12 is not closed.** This pass ships the bounded inventory-and-crosswalk
pass only: deterministic, read-only, zero writes to plates, Vault, Shared,
seed or canon. Closure waits on the board operator's disposition of the
hard predecessors (`7e8b4` C02, `8707b` K10, `ec4f6` K03 — all
satisfied-by-code on `main`, none closed by this repo) and on a wizard-
approved canon release, which is explicitly **not** claimed here.

## Placement and edges

Recorded in `docs/plans/UCORE_BACKLOG_DELIVERY_ORDER_2026-12-02.md`
(K12 amendment, 2026-12-13): `90aa6` keeps its physical Act-12 row;
edges only, no rows moved. Predecessors: `8707b` K10 (hard — the
`ucore.curation/1` report schema + classify labels are this pass's
content contract; satisfied-by-code, K10 itself still unclosed pending
`a46e5` K09), `ec4f6` K03 (hard — edition/overlay contracts; canon
installation stays the separate approved release), `7e8b4` C02 (hard —
corpus cleanup is preceded by the GK tracking evidence; satisfied by
the 2026-12-11/12 tracking + re-verification passes). Soft/satisfied
After `a80a9` (disposition register) and `9a836` N01 (vault remapping;
old roots read-only, migration is K12's job — this pass moves nothing).
Followers: `fb070` K11 consumes K12 candidates *into* its package shape
(content follower, not a prerequisite); `c66c3` reads K12 evidence for
its P0/P9 truth. Operator decisions adopted as recommended defaults
(D1–D6): inventory-before-changes with zero writes; canon never assigned
here (`canon-candidate` only, `canon_approval.approved` stays `False`);
unknown licence never promoted; K13 rows retained verbatim as
`archived-reference`; live material only as an explicit K10 ref batch;
digest over `{schema, items}` mirroring K10.

## What shipped (bounded first pass)

- **S1 — Pure crosswalk core** (`backend/app/services/corpus_reconciliation.py`,
  schema `ucore.archive-reconciliation/1`): `build_crosswalk()` inventories
  committed plate seed files (`plates/vault`, `plates/surface`,
  `plates/destroy` — surface cookiecutter templates carry no knowledge
  seed files and stay in place uninventoried beyond their plate identity),
  K13 Advanced-tools recipe/engineering/Google rows, and optional live
  Vault/Shared refs through the shipped K10 pipeline. Each row records
  `id` (plate id / catalogue row id / `root:path` ref), original `sha256`
  + bytes, `web:` UID where the K10 lane derives one, link targets,
  `candidate_layer` (`personal|shared|seed|canon-candidate|
  needs-attention|archived-reference`), `retention`
  (`retained|explicitly-archived`), `promotion_ready`, blockers and
  `review_status: proposed`. Licence-unknown material keeps its home
  layer with `promotion_ready=False`; seed rows must digest-match the
  K11 manifest's installed bytes; duplicates flag against the first
  sorted occurrence (K10 reconcile semantics) and seed duplicates are
  demoted to `needs-attention`. Zero writes; source hashes asserted in
  tests. `validate_crosswalk()` refuses tampered digests, `canon`
  layers and any committed file that differs from a fresh rebuild.
- **S2 — Committed inventory + gate** (`config/corpus_reconciliation.json`,
  digest `f93cb9cc7a73…`): 26 items — 2 `seed` promotion-ready (the K11
  user-vault pair, CC0-1.0, manifest-matched), 1 `shared` template
  (`{workspace_name}/README.md`, licence blocker recorded), 3
  `needs-attention` (global-knowledge + transport plates, no licence
  declared), 20 `archived-reference` retained Advanced rows (10 recipes,
  10 engineering/Google workflows; both Google Studio rows stay
  `needs-attention`/`catalogue_unsupported` with their K13 detail
  verbatim). Gate: `scripts/check_corpus_reconciliation.py` (verify /
  `--write` / `--json`), wired into `scripts/validate_all.sh` as step 6c.
- **S3 — Docs**: this handover, the K12 Evidence line in
  `docs/plans/CURATED_APPLICATIONS_CLEANUP_SPRINT_2026-11-09.md`, and the
  K12 amendment in `docs/plans/UCORE_BACKLOG_DELIVERY_ORDER_2026-12-02.md`.

## Explicitly not claimed / deferred

Any apply/write leg (Vault/Shared/seed/canon moves, copies or installs —
K03/K09 territory); live-corpus walk of operator Vault/Shared state
(explicit K10 batches only, fixture-proven here); GK edits or selective
canon delivery (C02 `7e8b4` holds stand; the 518-path provenance review
and the three held specs stay open); `Code/ARCHIVED` scans (the
2026-11-10 read-only scan in the sprint doc remains the archive
evidence; nothing here restores or re-seeds it); surface cookiecutter
template migration; frontend panel (backend-only pass; `UCodeSurface.vue`
untouched); wizard/canon permission qualification (K09). Untouched:
`curation_pipeline.py`, `seed_vault.py`, `advanced_tools_catalogue.py`,
`knowledge/editions.py`, `markdown_import_pipeline.py`, all frontend.

## Verification

`test_corpus_reconciliation.py` (9): committed inventory rebuilds
identically with per-plate hash/bytes survival; seed rows match the K11
manifest; unknown licence never promoted and `canon` never assigned;
global/public plates are `needs-attention`; Advanced rows retained
verbatim incl. unsupported Google Studio; live refs keep UID/hash and
duplicate flags; canon-candidate requires review and stays unapproved;
zero writes to sources; tampered/`canon` crosswalks refused. Neighbours:
`test_curation_pipeline`, `test_seed_vault_package/install`,
`test_editions_manifest/install`, `test_advanced_tools_catalogue`.
Gates: `check_corpus_reconciliation.py`, `check_seed_vault.py`,
`check_app_catalogue.py`, home-path policy, `validate_all.sh`,
`git diff --check` (see round record). Frontend untouched, so
vue-tsc/vitest are not gating this pass.
