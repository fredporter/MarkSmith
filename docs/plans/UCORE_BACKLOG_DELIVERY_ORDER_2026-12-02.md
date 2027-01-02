# uCore backlog delivery order

Status: adopted · 2 December 2026 · owner uCore Engineering · evidence for card `531d8`.

> **Superseded tooling, 3 December 2026.** The Kanban supervisor, advance, round
> settings and CLI dispatch commands named below were removed from uCore when
> uEngineering took ownership of the board, approvals and rounds. Read the
> commands here as the historical record of that round; current entry points are
> in [ENGINEERING_TOOLCHAIN.md](../developer-notes/ENGINEERING_TOOLCHAIN.md#manual-rounds-and-cline)
> and the uEngineering README.

## Round result, 2 December 2026

| Card | Result | Evidence |
| --- | --- | --- |
| `531d8` | Done — this delivery order and the repair record | `232222b`, this document |
| `2a4bc` C03 | Done — published planning qualified against the remote head; the Mission-led branch half is obsolete under the one-branch rule | `561e127`, `docs/handovers/CONSOLIDATION_C03_PUBLICATION_2026-12-02.md` |
| `94e2c` | Parked back to backlog — the shadow window clears 2026-12-07 and the card is worked on 2026-12-08 | `$UDOS_HOME/runtime/approvals/94e2c/rounds/` |
| `b8c39` | Parked back to backlog — upstream capability follow-up; Kanban 0.1.70 ships no native `cline-pass` provider | `$UDOS_HOME/runtime/approvals/b8c39/rounds/` |

The board went from 75 backlog / 12 review / 15 done to 75 backlog / 10 review / 17 done,
with all four changes carrying a `ucore.round.receipt/1` receipt.

Two things about the automated Plan turns are worth recording. `531d8`'s Plan timed out at
the 180-second bound after 22 iterations — its prompt is a whole triage index, so the model
explored rather than planned. `2a4bc`'s Plan completed inside the bound but its final text
was a malformed tool call, not a plan. Both were reviewed and rejected, and the operator's
plan stands in each case; the logs and receipts are retained under
`$UDOS_HOME/runtime/rounds/cli/`. A large card should be planned in smaller prompts or
worked without the launcher.

This is the current delivery order for the uCore board. Card scopes stay on their own
cards; this document records the state the board was found in, the two faults that stopped
every card from running, and the order the remaining cards are taken in.

## What the board held

| Column | Cards |
| --- | --- |
| Backlog | 75 |
| In Progress | 5 |
| Review | 12 |
| Done | 15 |

Across the whole workspace the same day: 167 backlogged cards on twelve boards
(uCore 75, uCode 49, HomeNook 11, Groovebox 8, uCodePlus 8, SonicScrewdriver 5,
global-knowledge 3, uCoreMac 3, wpmudev-agent 3, uCoreGoo 1, uCorePub 1, SnackMachine 0).
uCore's own backlog is 75 again after the round: two cards were settled and two were parked
back to backlog with their reasons.

## Why nothing could run

Both faults were in card data, not in code, and both are mechanical:

1. **Dead base refs.** 69 cards named `sprint/ok-assistant-openrouter-integration` and
   `sprint/variables-and-recipe-surfaces`. The one-branch sweep archived and deleted both
   branches, so `git rev-parse <baseRef>` fails and a Plan round aborts before the agent
   starts.
2. **A refused provider.** 73 cards named provider `cline-pass`, which the pinned
   Kanban 0.1.70 runtime rejects, and the standalone launcher only dispatches cards whose
   provider is `cline`.

`scripts/kanban_round_settings.py --apply --repair` (`uCore b660d93`) fixed both: a dead
ref becomes `main`, a refused provider becomes `cline` with
`deepseek/deepseek-v4.1-flash-1017`, a ref git still resolves and a provider the operator
chose are left alone. The write was one `saveState` with `expectedRevision`; every one of
the 85 changed cards carries a `ucore.round.receipt/1` receipt with `intent: repair`
under `$UDOS_HOME/runtime/approvals/<card>/rounds/`. Board revision 301 → 302.

After the repair the launcher lists 40 dispatchable cards where it previously listed none.

## Delivery order

Cards run in this order. Each wave finishes before the next starts, because the board's
dependency edges run down the chain.

### Wave 1 — queue truth, no code

| Card | Work | Entry condition |
| --- | --- | --- |
| `531d8` | This delivery order; record the repair and the dispositions | done in this round |
| Review disposition | 10 review cards still hold no phase marker, so `kanban_advance.py --check` holds them with *no result recorded* (`b1ecd`, `f919b`, `ac963`, `cee97`, `d3379`, `01915`, `80696`, `a10c2`, `6d717`, `3deba`) | each needs either evidence or a park back to backlog with a reason; the board's own `round_accept` settle path does this with a receipt, as `94e2c` and `b8c39` now show |

In Progress: `f19c4`, `c91a5`, `b4e21`, `a7f3c` report a live session with no process
attached, and `ca976` has none. Kanban owns those rows; they are resumed or closed from
the board rather than from a round.

### Wave 2 — Vault and Workspace (N chain, then archive sync)

`9a836` N01 → `e3da7` N02 → `d903f` N03 → `13473` N04 → `efaca` N05 → `dff49` N07

`55528` AV-03 → `a7e78` AV-04 → feeds `efaca`.

`efaca` waits on both `13473` and `a7e78`, so AV-03/AV-04 run alongside N03/N04.

### Wave 3 — consolidation closeout (C chain)

`a80a9` C04 → `c68be` C05 → `1a80a` C06 → `6d43c` N06 → `f1185` C08, with
`a80a9` → `2ecec` C07 feeding `6d43c`.

Cross-board tracking cards close on the owning board's evidence, not on uCore work:
`98110` C01 (uCorePub), `7e8b4` C02 (global-knowledge), `2a4bc` C03 (this repository's
planning and remote head). `f1185` waits on `2a4bc`.

### Wave 4 — curated applications and extensions

`688d3` A01 → `22c21` A02 → `40b08` A03; `3290c` A04 → `60784` A05; `1683f` A06 before
`dc595` A07. `a80a9` C04 (the disposition register) is the entry condition for the A
series, which is why it sits in Wave 3 and not here.

### Wave 5 — knowledge, device and runtime reliability

`688d3` A01 → `a22c6` K02 → `ec4f6` K03 → `6efca` K04; `ae2f0` K05 and `1d243` K06 run
parallel-safe with K03; `6579c` K07 and `a05d6` K08 carry an explicit **After `ec4f6`** edge.
`fdf6b` K01 supplies the interest/profile selection K03 consumes. `791b3` Round 1 (durable
uFlow runs) before Round 4, per the runtime-reliability note on the triage card.

Amendment 2026-12-10 (K03 round): Wave 5 previously recorded `fdf6b` K01 → `a22c6` K02 →
`ec4f6` K03 and then grouped `6efca` K04, `ae2f0` K05, `1d243` K06, `6579c` K07 and `a05d6`
K08 as one block. Two edges are now explicit. K03 consumes the manifest and verification
contract from `688d3` A01, so it must not invent a second catalogue or installer, and it
precedes `6efca` K04 in the same lane. K05 (contacts/tasks/notes) and K06 (bookmarks exchange)
do not touch the installer and stay parallel-safe. K07 (publication alignment) and K08
(setup/recovery quickstarts) are **After `ec4f6`** because they must describe shipped
capability rather than a proposed one.

Amendment 2026-12-10 (K04 round): `6efca` K04 sits immediately after `ec4f6` K03 in
Wave 5, before `ae2f0` K05 (which consumes K04's stable-ID/conflict semantics);
`1d243` K06 stays parallel-safe. K04 shipped fixture-proof selected-scope sync (one
Reminders list `both`, one Contacts group pull-only) through the existing engine,
truthful SnackMachine status surfacing, and an import-only Linux `.vcf`/`.ics` handoff.
The live disposable-Mac pilot and any per-collection qualification text remain pending
operator evidence (coordinated with `55528` AV-03); the global `qualified` flag stays
`False`. New soft edge: `a05d6` K08 also **After `6efca`** (quickstarts must state
qualified vs unqualified scope truthfully). `6579c` K07 unchanged (After `ec4f6`,
parallel). `3f392` K13 consumes K04's Advanced labelling for direct-cloud Google;
`a46e5` K09 is hard-before any Google Advanced qualification claim, not before the
Apple-local pilot. `791b3` durable uFlow runs is hard-before any unattended scheduled
claim, not before manual fixture proof.

Amendment 2026-12-11 (`791b3` round): `791b3` Round 1 (durable uFlow runs)
shipped as verification-and-gap-closure over the shipped Gate A steps
(handover: `docs/handovers/791B3_DURABLE_UFLOW_RUNS_2026-12-11.md`):
durable admission with `(owner, workflow, idempotency_key)` uniqueness,
deterministic replay short-circuit, per-(owner, workflow) single-flight,
`202` + server-side background execution, the one audited manual recipe
(`ollama_health{deep:false,persist:false}`, others refused with a persisted
receipt), durable cancel, and per-step revocation recheck — the verified
submission contract Shortcuts/automation adapters reuse
(`OK_ASSISTANCE_AND_LOCAL_RUNS.md` § Gate A 791b3). Edges re-affirmed:
`791b3` is hard-before any unattended scheduled claim; `1506c7d`,
`a10c2` (scheduler leg) and transitively `f919b` wait on `791b3`
*disposition*, not re-implementation; `90aa6`/`ec4f6`/`2c647` (Wave-5
knowledge) are explicitly **not** predecessors — physical adjacency is
queue truth, not dependency. No board rows moved by this amendment.

Amendment 2026-12-10 (K05 round): `ae2f0` K05 shipped as verification-and-gap-closure
over the existing engine (no new store/scheduler/provider/schema): the four
execution-order prerequisites `d3379`/`01915`/`3deba`/`cee97` are dispositioned
evidenced-by-code+test on `main` in
`docs/handovers/K05_RECONCILIATION_2026-12-10.md`, with named gaps pinned by tests
(link/relink, vanished-remote per kind, unsupported-field retention, task/note
duplicate+merge follow-through, flag-routine opt-in scope, editor-during-sync task
conflict). `1d243` K06 stays parallel-safe; bulk delete remains outside K05
acceptance pending its own reviewed acceptance; the live pilot still pending means
the global `qualified` flag stays `False`.

Amendment 2026-12-11 (K05 re-verification round): `ae2f0` K05/C09 was re-verified
against pinned `032fc96b` (handover addendum in
`docs/handovers/K05_RECONCILIATION_2026-12-10.md`): backend acceptance set 67
passed, capability-matrix check exit 0, `vue-tsc` exit 0, frontend suite
103 files / 427 tests passed. No production or test change was required; every
named clause was already pinned. Edges unchanged: `ae2f0` keeps its physical
row after `6efca` K04 in Wave 5, `1d243` K06 remains parallel-safe, bulk delete
remains outside K05 acceptance, title-only divergence stays as shipped, and the
live pilot remains an operator-assisted follow-on with `55528` AV-03. No board
rows were moved by this amendment; the edges above are the record the board takes.

Amendment 2026-12-11 (K07 round): `6579c` K07 shipped as a bounded first pass —
live read-only inventory of the ten panel repos plus retained/remote-only
repos, remnant classification under the one-branch rule, source- and
knowledge-publication alignment tables, and removal of the dead
`backend/app/api/github_ci_trigger.py` helper (zero in-repo callers) in
`docs/handovers/K07_REPOSITORY_PUBLISHING_ALIGNMENT_2026-12-11.md`. No
catalogue entry was promoted; no archival move was made. Recorded honestly:
uCore `main` currently has **no branch protection and no ruleset** (GitHub API
404 / `[]` at inventory), so “protected release” remains an operator decision,
not a shipped gate. Board edges restated: `6579c` K07 is **After `ec4f6`**
(K03, parallel with `6efca` K04); `a05d6` K08 is **After `6579c` and `6efca`**
(quickstarts must state the aligned, shipped repo/publishing scope). Evidence
dependencies recorded on the K07 card: `7e8b4` C02 (global-knowledge) and
`98110` C01 (uCorePub) own canon/Publish remote truth; `f919b` consumes K07's
inventory and is not blocked by its read-only pass; `90aa6` K12 / `2c647` K14

Amendment 2026-12-11 (4a28b Global Knowledge and User Vault completion
sprint, bounded uCore pass): `4a28b` is the umbrella sprint narrative for
K1–K5 and stays a **reference**, not dispatchable work — it is already
listed under "Sprint narratives" below. The work it describes is carried by
its Wave 5 card `ec4f6` K03, preceded by `98110` C01 (uCorePub owns the K2
compiler and datasets manifest), `7e8b4` C02 (global-knowledge owns the K1
core-scope inventory disposition) and `fdf6b` K01 (interest selection K03
consumes). `a05d6` K08 demotes to **After `ec4f6`, `6579c` and `6efca`**;
`6579c` K07 stays After `ec4f6` (parallel with `6efca` K04) and is
dispositioned by its 2026-12-11 handover. Closeout rule: `4a28b` closes
only after `98110` + `7e8b4` + `ec4f6` carry their evidence; K1/K2 cannot
close from this repository. The bounded first pass in this repo is S1
migration-preview tests, S2 formatter byte-stability, S3 K5 staging
rehearsal and S4 release record — see
`docs/plans/KNOWLEDGE_K5_RELEASE_RECORD_2026-12-11.md`. No board rows were
moved by this amendment; the edges above are the record the board takes.

Amendment 2026-12-11 (K08 round): `a05d6` K08 shipped as a docs-only
consolidation — QUICKSTART hub + status legend, new `INSTALL_MACOS.md` /
`OFFLINE_MODELS_APPS_AND_SKILLS.md` / `RECOVERY.md` guides, neighbour
reconciliation, three-audience indexes, and a guard extension requiring the
environment guides in the canonical index (handover:
`docs/handovers/K08_SETUP_RECOVERY_QUICKSTARTS_2026-12-11.md`). Its
**After `ec4f6`, `6579c` and `6efca`** edges are satisfied by shipped code in
this snapshot: the K03 edition install contract plus the K5
disposable-Public rehearsal record (`613cac8`, bounded with named skips —
feed re-import owed by `98110`, K1–K5 gate still open), the K07 first-pass
handover, and the K04 fixture proof with global `qualified: False` unchanged.
`6579c` must leave Review when K08 closes; that disposition is a board action.
No live pilot or clean-machine evidence is claimed by K08; A02/A03 wording is
a second K08 pass after `22c21`/`40b08`. No board rows were moved by this
amendment; the edges above are the record the board takes.

Amendment 2026-12-11 (K08 re-verification, `a59cfaa`): at pinned revision
`9bf77907` the shipped guide set was re-verified against current code.
Catalogue counts corrected to 53 entries / 43 skills (K10 publications),
the Settings tab label corrected to Feeds with the real add-control names
(Connect / Add Workspace / Add Gmail), and `test_documentation_guides`
extended to derive counts, execution-block and model-pack presence from
`config/app-catalogue.json` so the offline guide cannot silently drift
again (15 passed; documentation-guides, app-catalogue, home-path and
capability-matrix gates exit 0). No live pilot, clean-machine smoke or
installer-script fix is claimed; A03 wording, Linux live adapter and
protection/signing policy stay deferred as recorded in the handover
addendum. No board rows were moved by this amendment.

are soft follow-ons consuming the disposition register.

Amendment 2026-12-11 (daily Engineering round recovery round):
`1506c7d69e5a48e9ab15f67f5e7c77c9` shipped as a bounded closeout/verification
pass over the already-wired daily job (no second path; handover:
`docs/handovers/DAILY_ENGINEERING_ROUND_RECOVERY_2026-12-11.md`). Edges
recorded: this card stays at Act position 4, **After `791b3` (disposition
only)** — Gate A/B + scheduler lost-day-key handling are evidenced-by-code+test
on `main`, so the workflow-contract claim waits on `791b3`'s disposition, not
on re-implementation; `f919b` (Act 5) stays **After** this card (consumes its
recovery/CI receipt evidence); `a10c2` (Act 11, Safari/Engineering preview) is
**After** this card for the visual-preview hand-checks. Manual fixture proof
proceeded in parallel. `6579c` K07 leaving Review when `a05d6` K08 closes, and
the absence of branch protection/ruleset on `main` (commit-bound CI is per-SHA
evidence, not a gate, until the operator enables it), stand as recorded above.
No board rows were moved by this amendment; the edges above are the record
the board takes.

Amendment 2026-12-11 (7e8b4 C02 tracking round): `7e8b4` shipped as a
bounded first pass — live read-only GK verification (2026-12-11T06:15Z:
GK `main` clean at `3c4e54622fd050246b23f850271dfe2010cabcb4`, local =
remote, sole remote branch; proposal `1b19557` is an ancestor of the
archived-tag tip `5ef7c6b09bae522000424a12457ae42ae50e1e7a` and was
**not merged to `main`** — merge base `c69c46c…`; still no common
ancestor with the local line) plus the tracking handover
(`docs/handovers/C02_GLOBAL_KNOWLEDGE_TRACKING_2026-12-11.md`) and dated
addenda correcting the stale "remain local / review open" lines in
`GLOBAL_KNOWLEDGE_RECONCILIATION_2026-11-10.md` and
`CONSOLIDATION_SPRINT_2026-11-10.md`. Placement: `7e8b4` keeps its
physical Act-7 slot as a parallel-safe Wave 3 cross-board evidence gate
(it is the evidence predecessor of Wave 5's knowledge chain, **not**
sequential Act work after `9a836` N01); no Act 1–6 card depends on it.
`98110` C01 is parallel cross-board (consolidation table order C01→C02
is sequence, not a stated dependency — **confirm**). Edges recorded:
`ec4f6` K03 (Act 11) already recorded **After `98110` + `7e8b4` +
`fdf6b`**; `4a28b` closes only after `98110` + `7e8b4` + `ec4f6` carry
evidence (unchanged); **`90aa6` K12 gains an explicit After `7e8b4`**
(C02 precedes corpus cleanup); **`fb070` K11 gains a soft After
`7e8b4`** alongside its hard `8707b` edge (seed content needs the K1
disposition — K1 core-scope selection, GK-owned, is linked to C02, not
identical to it); `6579c` K07 **consumed** C02's inventory —
satisfied-by-consumption, not re-blocked; downstream closeout
`6d43c` N06 → `f1185` C08 remains After C02 evidence + `2a4bc` C03.
Operator decisions still required (not taken here): closure standard
for `7e8b4` (close now on GK-board evidence vs stay open pending Wizard
content/edition approval and 518-file provenance review — determines
Done vs Review), `98110` parallelism and the new `90aa6`/`fb070`
edges, record-edges-only vs physically moving the Act-7 row (recorded
here per precedent), and who owns revising the three held specs
(Tomb/Crypt, layering, host reference) in GK. No board rows were moved
by this amendment; the edges above are the record the board takes.
No GK edit, installed-canon write, or K1–K5 gate closure is claimed.

Amendment 2026-12-11 (N01 round): `9a836` N01 shipped as the vault-remapping
closeout — settings-compatible script resolver (`scripts/vault_roots.py`),
settings-derived backend discovery/Doc Library defaults, skill/catalogue
text, mode-only shell-browser selection on direct `/vault` entry, disposable
disposable-root qualification and a 390px keyboard case. Operator dispositions adopted
from the plan: Q1 mode-only selection on mount (sidebar stays closed until
Browse Vault/toggle); Q2 `device_observe` keeps its source-repo canon dataset
default (Wizard writer, not read-only installed canon); Q3 no moves/copies —
old roots read-only, migration stays with K12; Q4 `vault_sync --repo` optional
with resolved default; Q5 shared helper (both import styles test green,
no mkdir on resolution); Q6 seed plates deferred to `fb070` K11, and
`publish_service` was already settings-derived (docstrings only). Edges
recorded: `9a836` stays at Act 6 **After `f919b`**; `15754` verification is
soft-After `9a836`; `fb070` K11 gains soft-After `9a836` alongside its hard
`8707b` dependency; `90aa6` K12 and `a7e78` AV-04 are candidate soft-After
`9a836` pending card-text confirmation; the N02→N03→N04→N05→N07 chain
(`e3da7`→`d903f`→`13473`→`efaca`→`dff49`) is the recorded Wave 2 successor
chain — the board operator should confirm those IDs still name the cards
before creating edges. No board rows were moved by this amendment; the
edges above are the record the board takes.

Amendment 2026-12-10 (A05 round): `60784` A05 shipped as one bounded durable
job (Research → Create → Review, single-flight `RoundtableQueue`, 202 job API,
Unified Queue `kind="roundtable"`, panel create→poll→Stop/resume). `1683f` A06
is explicitly **After `60784`** (skill packaging/versioning wraps the shipped
job, not a parallel design); `3290c`/`a80a9` entry conditions recorded
satisfied-by-code on `main`; `780ec`/`876f2` dispositions stand as recorded
above (no re-implementation). `202a4` F10 remains a later audit, not a blocker:
the explicit-`mission_id` pattern it generalises already covers the new kind.

`f4b65` and `780ec` are reviewed for historical disposition before either is dispatched.

Amendment 2026-12-10 (780ec verification round): `780ec` UI simplification and background
reliability was re-verified on `main` (`e8fc677`) and is dispositioned as historical,
delivered 2026-11-09 — not re-implemented. Evidence: `npm run audit:actions` exits 0
with 1,191 controls, `missing: 0`, `unresolvedHandlers: []` (810 at delivery; delta is
frontend growth, see `UI_SIMPLIFICATION_IMPLEMENTATION.md` amendment); `vue-tsc` exits 0;
`workflow.test.ts` + `snackbarOps.test.ts` 23 passed; backend
`test_background_recovery.py` + `test_maintenance_scheduler.py` +
`test_research_binder.py` + `test_workflow_persistence.py` 51 passed; ruff clean on
`research_queue.py`, `maintenance_scheduler.py`, `research_api.py`. Limits confirmed in
code: attempts cap 3, 30/60 s backoff + jitter, queue bound 100, timeouts 15 s/120 s/180 s,
maintenance `_run_lock`/`retry_safe`/`needs_approval`. No live restart was performed in
this round (isolated-test evidence only, per the card's verification limits). Board edges
recorded: `60784` A05 and `1683f` A06 are **After `780ec`** (satisfied by code on `main`,
alongside existing `3290c`/`a80a9` entry conditions); `791b3` Round 1 is
**After `780ec` + `09aea`**. `780ec` moves to Review→Done as historical disposition;
the §6 surface state/caching rollout in `UI_SIMPLIFICATION_AND_AUTONOMY.md` post-dates
delivery and needs its own card(s). `f4b65` remains pending historical review.

## References, not work

These stay in backlog as evidence and must not be dispatched until a current source gap is
confirmed. They are exactly the cards that report `autoReviewEnabled: false` — 23 at the
time of the repair, plus `94e2c` and `b8c39` parked back with that flag in this round — which
is why the launcher skips them and why `kanban_round_settings.py --apply` (without
`--repair`) must not be run on this board: it would re-arm all 25.

- Workspace completion foundations `b4489`, `13b88`, `4844d`, `4f226`, `876f2`, `4f52c`,
  `15a98`, `05a9a`, `06d2d`, `202a4`.
- Identity, curation and distribution `a46e5` K09, `8707b` K10, `fb070` K11, `90aa6` K12,
  `3f392` K13, `2c647` K14, `2bff7` K15.
- Broad umbrella plans `79cd1`, `5bf4a`, `119a9`, `c843c`, `233d0`, `9d9fe`.
- The Bangle editor phases `15754`, `6d418`, `3bb0c`, `1c160`, `9a806`, `b4a80` and their
  umbrella `67f9a` were references for the same reason: no current source gap named them.
  Amendment 2026-12-11 (Bangle round) below dispositions them with named evidence.
- Sprint narratives `09aea`, `4a28b`, `60bc8`, `38478`, `c66c3`, `01a69`, `d37f8`,
  `e62b9` describe programmes; the cards that carry their work are the ones above.

Amendment 2026-12-11 (Bangle round): `67f9a` Bangle Editor Upgrade Sprint shipped
as a bounded verification/gap-closure pass over code already on `main`
(handover: `docs/handovers/BANGLE_DISPOSITION_2026-12-11.md`). The umbrella sat
ahead of its own phase cards in exact reverse sprint order, contradicting both
the sprint's dependencies and the "references, not work" classification above.
Edges recorded: `6d418` **After `15754`**; `3bb0c` **After `15754`** (serialized
in-lane: every phase touches `EditorPanel.vue`); `1c160` **After `15754` +
`6d418`**; `9a806` **After `1c160`**; `b4a80` **After `15754` + `6d418` +
`1c160`** (soft After `9a806`); **`67f9a` After all six**. Most edges are
satisfied-by-code on `main` (as with `780ec`/`a05d6`); the remaining named gaps
are BrowserUI "open in Bangle" (`1c160`) and `WorkspaceTree` mounting vs the
global `FilepickerSidebar` (`15754`, Q3). `b4a80` is recorded as the Phase 6
card per this document's own list above; the Backlog list supplied with the
plan round showed only P5–P1 at #5–9, so the board operator should confirm
before creating its After edge. `15754` verification is soft-After `9a836` N01
(Vault remapping may change workspace paths); `f919b` should land first to keep
one mainline truth; `a10c2` Safari review is After this work for visual
hand-checks only. Gaps closed in this round: editable `FrontmatterPills`
wired (P2), toolbar Copy-to-Binder + Archive (P3), formatted web import via
`htmlToMarkdown` (P5), recursive research flatten + single synthesis
destination (P6), dead `saveContent` TODO removed (Q2). Workflow-store/
`EditorPanel`-props is the canonical open/save path. No board rows were moved
by this amendment; the edges above are the record the board takes.

## Blocked, with the blocking card named

`63899` b229c Phase 5 waits on `b1ecd` and `f919b`, both in review without evidence; the
whole b229c chain therefore stops at Wave 1's review disposition.

## The other boards

The same two card-data faults are not present elsewhere: no other board names a dead base
ref. Their cards carry no Cline provider, which is correct for board sessions and is only a
problem for the standalone launcher, so they are worked from their own boards. Four boards
carry their own delivery-order card and that card is the entry point when each is taken up:
uCore `531d8` (this document), uCode `9d4db`, uCodePlus `36b67`, HomeNook `60218`.

## Verification

- `uCore/.venv/bin/python uCore/scripts/kanban_cli_round.py --next` listed no card before
  the repair and 40 after it.
- `uCore/.venv/bin/python uCore/scripts/kanban_supervisor.py --readiness` reported
  40 ready, 12 blocked, 23 parked at board revision 302; after this round it reports
  38 ready, 12 blocked, 25 parked, with `94e2c` and `b8c39` parked back deliberately.
- `uCore/.venv/bin/python uCore/scripts/kanban_advance.py --check` holds all twelve review
  cards with `no result recorded`.
- `uCore/.venv/bin/python uCore/scripts/dev_kanban.py --verify` is in sync.

Amendment 2026-12-11 (C04 round): `a80a9` C04 shipped as a verification and
gap-closure pass (Q1=a) over the extension disposition register already on
`main` (2026-12-10) — register corrections, the `ucode2` catalogue entry
(47→48), overlap notes for Publish/Vector/SnackMachine, and a
register↔catalogue cross-check in `scripts/check_extension_register.py`
(handover: `docs/handovers/C04_EXTENSION_DISPOSITION_2026-12-11.md`).
Placement: `a80a9` keeps its physical Act-8 slot with lane label **Wave 3 —
consolidation closeout** (`a80a9` C04 → `c68be` C05 → `1a80a` C06 → `6d43c`
N06 → `f1185` C08, `a80a9` → `2ecec` C07 → `6d43c`); it is not sequential Act
work after `7e8b4`. Edges recorded (board operator creates; confirm
`c68be`/`1a80a`/`2ecec` still name C05/C06/C07 first): `a80a9` **After
`98110` C01** (hard-evidence: uCorePub remote truth the Publish row cites);
`a80a9` **After `7e8b4` C02** (disposition-only, already physically
satisfied); `688d3` A01 / `22c21` A02 / `40b08` A03 / `1683f` A06 entry
conditions **already satisfied-by-code** (Wave 4: "`a80a9` C04 is the entry
condition for the A series" — not re-blocked by this docs-only pass); `6d43c`
N06 **After `a80a9`** (+ C06/C07); `f1185` C08 **After `6d43c`** (+ `2a4bc`
C03); `90aa6` K12 / `2c647` K14 soft **After `a80a9`**; `6579c` K07
satisfied-by-consumption. Operator decisions recorded as recommendations
(Q1 verification-over-existing-register; Q2 add uCode2 entry; Q3 alias map;
Q4 SnackMachine record-only; Q5 capability proxy; Q6 dated addendum;
Q7 close on this repo's evidence with `98110` sibling reads recorded in
S0) — final closure standard remains the board operator's. No board rows
were moved by this amendment; the edges above are the record the board takes.

Amendment 2026-12-11 (F10 round): `202a4` F10/A07 shipped as a bounded
verification-and-gap-closure audit over the `dc595` unified Queue already on
`main` (handover:
`docs/handovers/F10_MISSION_ID_QUEUE_AUDIT_2026-12-11.md`). Placement:
`202a4` is treated as a **later audit, not a blocker** — it is already listed
in "References, not work" above and remains there as source evidence; this
round does not dispatch it as fresh Act-9 implementation between `a80a9` C04
and `a10c2`. Edges recorded: `202a4` **After `dc595`** (A07 owns Queue
delivery and these Mission ID acceptance checks; satisfied-by-code on `main`
— the board operator should confirm `dc595`'s current column) and **After
`1683f`** (A06, recorded "before `dc595` A07" in Wave 4). `a80a9` C04 stays
ahead of the A series as its entry condition, unchanged. Nothing in Act
10–13 depends on F10 (`a10c2`, `ec4f6`, `2c647`, `90aa6` are independent);
`791b3` (durable uFlow runs) is soft-After this audit's findings only if it
changes run persistence. Operator decisions adopted from the plan:
Q1 later-audit placement; Q2 UUID-format-only mission validation (current
everywhere); Q3 explicit route `?mission=` prop with no guessed/active
default; Q4 failed-attempt-only app Queue receipts (`active.json` stays
mission-free; successful-install linkage belongs to `22c21` A02 / `40b08`
A03); Q5 mission-free sync receipts close the sync part (no per-run sync
job exists). Gaps closed in this round: research exact-duplicate results
carry the job's `mission_id`; roundtable research sources snapshot
`research_job_id`; the three frontend producers (model pull, Roundtable,
catalogue install) send `mission_id` only when the route names one;
`QueueReceipt.kind` gains `"roundtable"`; BrowserUI research no longer
forces the literal `"research"` Binder past mission-based resolution.
Preflight dispositioned CI run `48321201945` (head `9a0d6cf9`, ancestor of
current `main`): its four failures (UCodeSurface `TS2339`, knowledge
routes, settings vault roots, tasker metadata) are outside this card's
files and the backend trio passes locally on `main`; `vue-tsc` exits 0.
No board rows were moved by this amendment; the edges above are the record
the board takes.

Amendment 2026-12-11 (a10c2 round): `a10c2` Safari review shipped as a
verification-and-closeout pass over the tab-strip, scheduler-admin and
PWA/HTTPS work already landed on `main` (PR #75 + successors; handover:
`docs/handovers/A10C2_SAFARI_GATE_C_CLOSEOUT_2026-12-11.md`). Placement:
`a10c2` keeps its physical Act-10 slot but is reclassified semantically
as a **Wave-5 verification lane** card, parallel-safe with `ec4f6` K03
(Act 11), `2c647` and `90aa6`; it settles via the Wave-1
review-disposition path (line 82 above). Edges recorded (board operator
creates; confirm `1506c7d`/`f919b`/`791b3`/`7029f` current columns):
`a10c2` **After `1506c7d`** (Act 4, hard-disposition — already recorded
at lines 210–211 above; satisfied-by-code per its handover);
`a10c2` **After `f919b`** (Act 5, disposition-only — "one mainline truth
before float evidence", line 338–340 above);
`a10c2` **After `791b3`** (Act 14, disposition-only, scheduler leg only —
hard-before any unattended scheduled claim; the tab-strip/PWA legs do
not depend on it); `a10c2` soft **After the Bangle set** (`15754` →
`6d418`/`3bb0c` → `1c160` → `9a806`, umbrella `67f9a`) for visual
hand-checks only — its two named gaps (BrowserUI "open in Bangle",
`WorkspaceTree` mounting) are excluded from this card's capture claims;
`a10c2` is explicitly **not After `202a4`** (F10, Act 9) — per the F10
amendment above, "Nothing in Act 10–13 depends on F10 (`a10c2`, `ec4f6`,
`2c647`, `90aa6` are independent)"; physical order is queue truth, not a
dependency. Conversely **`7029f` (Gate C) After `a10c2`** for its
evidence record only, plus its external prerequisites — closing `a10c2`
must not be read as unblocking Gate C. Operator decisions adopted
from the plan: D1 verification-over-landed-code closure (precedent
`780ec`/`a05d6`/K05); D2 edges as above; D3 placeholder icons kept
pending design sign-off (owner + deferral in the handover); D4 keep the
env-gated `devOptions` (`UCORE_PWA_DEV=1`) rather than the Stage-3e
unconditional form; D5 Gate C stays queued under `7029f` (S5 probes:
no HA instance advertised or reachable, HomeNook :7890 down,
`HOMENOOK_ENABLE_HA` unset — no mock substituted); D6 permanent
mkcert/:5176 HTTPS tooling + local CA trust stays, superseding Stage
3e's temporary cleanup. Gap closed in this round: the claimed
`e2e/sprint-verification.spec.ts` narrow tab-strip case never landed in
this repo — restored as `frontend-vue/e2e/surface-tab-strip.spec.ts`
(390px reveal on `/ucode`, `/system`, `/workflow`, dashboard; 1280px
no-fade check), pinned against the live routes because the original
`/engineering?section=grid-recipes` deep link no longer resolves to a
tab surface (`/developer` → `/`, `/engineering` → not-found).
No board rows were moved by this amendment; the edges above are the
record the board takes.

Amendment 2026-12-11 (K14 round, plan): `2c647` K14 keeps its physical
Act-12 row as queue truth, but is reclassified semantically into the
Wave-5 K09 → K10 → K11 → K14 cluster and treated as gated until the
edges below are satisfied (precedent: every 2026-12-11 amendment
above — record edges only; no board rows were moved). Edges recorded:
`2c647` **After `ec4f6` K03** (hard — the selected-package/edition
contract K14 distributes; closure must cite K03 evidence, not
re-implement editions); `2c647` **After `fb070` K11** (hard — the
distribution-ready seed-vault package; K11 itself is hard-After
`8707b` K10, so a fixture pass may precede K11 but closure may not);
`2c647` **After `a46e5` K09** (hard for closure — human/device grant
separation is untestable until K09 lands the Wizard/Sorcerer/Knight
authority and migration; transitive via K11 but recorded explicitly);
`2c647` soft **After `a80a9`** (already recorded above, satisfied by
the disposition register on `main`). Sonic evidence is a hard
external predecessor for the hardware leg only: no Sonic card ID
exists on this board, so none is invented — the leg closes only on
named Sonic repo/board evidence (`b1ecd` may supply it; operator to
confirm). Followers: `90aa6` K12 is not blocked by K14 (K12 = K10 +
K03) and may run parallel after the contract subtask; `3f392` K13 is
a soft consumer of profile labelling; `2bff7` K15 is a soft consumer
of the Beacon/Drone contract. Operator decisions adopted from the
plan's recommendations for this bounded pass (final closure standard
remains the board operator's): D2 signing downgraded to **digest-only**
for this pass — declared signatures are refused until an operator
chooses the Ed25519 trust root; D3 Crypt uses a per-package AES-256-GCM
data key wrapped by an owner recovery key (secret-store pattern,
single-owner, lost recovery = unrecoverable, stated plainly);
D4 Drone stays local Google-Tasks-only (remote enrollment and device
principals deferred to K09/K15); D6 Beacon resource advertisement is
opt-in per profile, default **off**, public fields only. D5 (named
Sonic evidence) and D7 (K09 handling of stored `crypt`/`drone`/`tomb`
profile roles and the `Sorceror` spelling) remain operator decisions;
K14 must not silently rewrite identities. Bounded first pass:
S1 profile-descriptor contract, S2 Tomb adapter onto the shipped
edition installer, S3 Crypt envelope, S4 Drone descriptor projection,
S5 Beacon resource refs, S6 Sonic settings-resolved consumption,
S7 docs + handover — fixture/local proof only, no live writes.
No board rows were moved by this amendment; the edges above are the
record the board takes.

Amendment 2026-12-11 (1506c7d rework pass): human review re-opened the two
residual faults (tick/approve surface; preview Social card absent). Live S0
(backend `:8484` + Vite `:5175` up): `/api/ui-hub/cards` already returns the
valid installed Social card and `engineering_reconcile` is `completed`
04:50; the faults were the surviving `window.confirm` run-gates in
Skills/Snacks, the silent empty UI-hub report on fetch failure, and the
dead `/engineering` preview capture — fixed in `4afcfc9` (S2) and
`e24294c` (S3), verified live in S4 (handover addendum:
`docs/handovers/DAILY_ENGINEERING_ROUND_RECOVERY_2026-12-11.md`, "Rework
addendum"). Edges unchanged and re-affirmed: `1506c7d` keeps its Act-4
physical slot, **After `791b3` disposition-only**; `f919b` (Act 5) **After
`1506c7d`** (hard); `a10c2` **After `1506c7d`** (hard-disposition) and
**After `f919b`** (disposition) and **After `791b3`** (scheduler leg only),
explicitly **not After `202a4`**; no edge either way to `202a4` (Act 9),
`9a836` (Act 6, After `f919b` transitively), or Backlog
`98110`/`7e8b4`/`94e2c`/`b8c39`. Act-number drift flagged for the operator:
the 1506c7d amendment above calls `a10c2` Act 11; the a10c2 round's own
amendment places it at Act-10/Wave-5 — confirm before creating board edges
(no rows moved by this amendment). `SnackbarSkillsPanel` is currently
mounted only by its tests (`/snackbar?tab=skills` → Workflow read-only
skills viewer); re-mounting it as a routed surface is a separate board
decision. No `ci.yml` change; per-SHA CI remains evidence, not a gate (D6).

Amendment 2026-12-11 (K15 round): `2bff7` K15 keeps its physical Act-21 row
as queue truth but is reclassified semantically into the Wave-5 K-cluster
(`a46e5` K09 → `8707b` K10 / `fb070` K11 / `2c647` K14 → `2bff7` K15) and
moves from the "References, not work" list below to a dispatchable bounded
pass — the local leg only (handover:
`docs/handovers/K15_BITCHAT_NORMAL_MESSAGING_2026-12-11.md`). Edges recorded
(board operator creates; no rows moved): `2bff7` **After `a46e5` K09**
(hard for closure, satisfied-by-code — send/read/WS/save/convert gate on the
authenticated profile + `bitchat_local`, server-derived sender; K09 shipped
2026-12-11, `a46e5` stays in Review until its own disposition); **After
`202a4` F10/A07** (hard for the mission-intake subtask, satisfied-by-code —
explicit `mission_id` validated with the feed_api binder-match rule);
soft **After `2c647` K14** (satisfied — opt-in bounded Beacon `resources[]`,
default off, discovery grants nothing) and soft **After `a80a9` C04**
(satisfied — disposition register records local BitChat ≠ upstream app as
two rows). Upstream leg **After `6d717` Depot + `b1ecd` Phase 4** (hard,
deferred leg only — provenance under Depot before any launch/interop claim;
blocks nothing in the local pass). Explicitly **no edge** to `791b3`,
`22c21`/`40b08`, `1d243`, `ec4f6`, `90aa6`, `fb070`, `fdf6b` or Act 22+;
`3f392` K13 (physically before) is a soft consumer of BitChat labelling —
no move, no hard edge. Operator decisions adopted as recommended defaults
(Q1–Q7): close the local leg with the upstream leg deferred; mirror the
feed_api mission↔binder rule; profile name authoritative; additive
`profile_id` column; honest "Connected (this server)" copy; `6d717`/`b1ecd`
own the upstream record; reuse `profile()` semantics for WS auth. No board
rows were moved by this amendment; the edges above are the record the
board takes.

Amendment 2026-12-13 (K15 Act-6 pass): the local leg is verified and its one
residual boundary hardened — WS fan-out is now profile-scoped (matching the
profile-scoped store/history), the feed-copy boundary is pinned as scoped
by per-profile pod file, display-mode toggling is pinned as
transmission-free, and the peer panel names this server's registry only
(handover addendum in
`docs/handovers/K15_BITCHAT_NORMAL_MESSAGING_2026-12-11.md`). Edges
unchanged: After `a46e5` K09 and After `202a4` F10/A07 (hard,
satisfied-by-code); soft After `2c647` K14 and `a80a9` C04 (satisfied);
upstream leg After `6d717` Depot + `b1ecd` Phase 4 still open. **No board
rows were moved by this amendment**; `2bff7` keeps its Act-6 position and
final closure remains the board operator's call.


## ac963 amendment (2026-12-11) — uFlow Inbox & recipe authoring edges

- **Hard predecessor** `791b3` (Act 13, Gate A) — satisfied-by-code (admission,
  checkpoints, cancel/resume, revocation); disposition-only, no re-implementation.
- **Manual dispatch hold (cross-board)** `5dd99` (uCode board, Library
  closeout): operator confirms Done on the uCode board before closing `ac963`;
  this repo cannot verify it (see handover AC963_UFLOW_INBOX_RECIPES_2026-12-11.md).
- **Consults (soft)** `69a7d` AV-02 (pins/provenance; Binder intake attach path,
  shipped 29 Nov). **Coordinates (parallel)** `a7e78` AV-04: soft-After `ac963`
  for governed-scheduled-sync reuse; recurring Inbox sweeps deferred there.
- **No edge:** `ec4f6` K03, `2c647` K14, `90aa6` K12, `202a4` F10, `22c21` A02.
- **Consumers (soft After `ac963`):** `3f392` K13 (recipe catalogue consumes the
  first editable example), `4f52c` F06 (recipe layouts into working features).
- **Physical order unchanged:** `ac963` stays Act 14 (after hard predecessor
  791b3 at 13); serialising behind `a7e78`/`55528` rejected as unnecessary.

Amendment 2026-12-11 (A02 round): `22c21` A02/C05 shipped as a bounded first
pass — a server-owned isolated container executor under a new reviewed
`execution` block (digest-pinned image, never pulled; staged hashed inputs;
`none`/`loopback` network; env-file credentials scrubbed from logs/DB/receipt;
CPU/memory/time/output/log caps; durable single-flight runs with restart
reaping; Unified Queue `kind="app-run"`; SnackMachine Run client), with a live
Docker fixture proof on the operator machine (handover:
`docs/handovers/APPS_A02_APP_EXECUTOR_2026-12-11.md`). Placement: `22c21`
keeps its Wave-4 slot (`688d3` A01 → `22c21` A02 → `40b08` A03); no board rows
were moved. Edges recorded: `22c21` **After `688d3` A01** (satisfied-by-code —
the executor consumes installed payloads, no second installer) and **After
`202a4` F10/A07 pattern** (satisfied-by-code — explicit-UUID `mission_id`;
A02 run receipts are the first place app *runs*, not just failed installs,
carry a Mission link); `22c21` **After `791b3` disposition only** —
hard-before any *unattended scheduled* run claim, not before manual runs (this
pass is manual-only). Followers: `40b08` A03/C06 stays hard **After `688d3`,
`22c21`** (it consumes this executor and adds the reading-pack payload,
Binder adoption of outputs, and data-preserving uninstall; `DELETE` stays
501); `a05d6` K08 gets a soft **After `22c21`** for a second-pass wording flip
(its handover defers A02/A03 wording); `3f392` K13 is a soft consumer only if
packaged-skill execution later lands — no edge needed for this pass. Operator
decisions adopted as recommended defaults (Q1–Q8): digest-pinned Docker image
(never pulled), daemon-absent ⇒ 409 with core reading/uCode unaffected,
staged-copy inputs, global single-flight (depth 20), interrupted `running` ⇒
`failed` never auto-resumed, `none`+`loopback` only, `0600` env-file deleted
after create, live-Docker closure standard met. The legacy fake
`ContainerManager`/`/api/containers` remain unreformed (separate retirement
card). No board rows were moved by this amendment; the edges above are the

Amendment 2026-12-11 (K06 round): `1d243` K06 shipped as verification-and-gap-closure
over the shipped manual HTML bookmark/favourites/reading-list exchange (handover:
`docs/handovers/K06_BOOKMARK_READING_LIST_EXCHANGE_2026-12-11.md`). Placement:
`1d243` keeps its physical Act-15 row but is reclassified semantically as Wave-5,
C09 lane, parallel-safe — physical adjacency after `22c21` A02 (Act 14) must not be
read as "After A02". Edges recorded (board operator creates; no rows moved):
`1d243` **After `6efca` K04** (soft, disposition-only, satisfied-by-code — K06
consumes the shipped `CollectionStore`/`SyncEngine.project_feed` contracts K04
qualified); `1d243` **After `ae2f0` K05** (soft, satisfied — same
verification-over-existing-engine pattern; no code dependency either way); **no
edge** to `791b3` (Act 13), `22c21` (Act 14), `ec4f6` K03, `a46e5` K09, `55528`
AV-03 or `a7e78` AV-04 (K06 touches no installer, executor, scheduler or role
system; a live Linux/browser adapter would be a separately qualified card).
Followers: none hard — no Act 16–28 card consumes K06 (`8707b` K10, `fb070` K11,
`3f392` K13 hang off K09/K10/A06). Operator decisions adopted as recommended
defaults (Q1–Q8): fixture-only closure (live disposable-profile pilot deferred,
S7 checklist in the handover); `merged_into` export guard adopted; skipped-links
count backend-only; empty-file silent-0 kept and pinned; selection deferred in
the UI; favourite-monotonicity/folder-flattening/`ADD_DATE` dropping recorded as
limitations; reading_list staying out of the activity feed pinned; edges recorded
only. `capabilities.py` untouched; global `qualified` stays `False`. No board rows
were moved by this amendment; the edges above are the record the board takes.

record the board takes.

Amendment 2026-12-11 (K10 round): `8707b` K10 keeps its physical Act-16
row but ships a bounded dry-run fixture pass now (the K14 precedent — a
fixture pass may precede its gate, closure may not). Edges recorded
(board operator creates; no rows moved): `8707b` **After `1683f` A06**
(hard, satisfied-by-code — the registry lifecycle shipped 2026-12-10;
`SkillMeta` version/provenance/requires/optional/uninstall_effects plus
the v2 catalogue roll-up; do not re-implement); `8707b` **After `a46e5`
K09** (hard for closure only, currently unsatisfied — K09 sits at Act 20
and must land its direct API matrix, no display-toggle/WordPress
escalation, owner recovery, grant/revoke and migration rollback before
any Wizard/canon permission qualification is claimed for K10; pass 1
reuses only today's predicates: authenticated non-guest, no new
capability invented); soft/satisfied **After `60784` A05** (job pattern),
**After `a80a9` C04 / `780ec`** (register + UI reliability, on `main`),
**After `ec4f6` K03** (Act 10, satisfied — overlay/editions contracts
exist; soft because pass 1 writes no canon). Explicitly no edge:
`22c21` A02 (Act 14), `1d243` K06 (Act 15), `791b3` (Act 13) for the
manual pass (`791b3` becomes hard-before only if unattended scheduled
curation is ever claimed). Followers (unchanged): `fb070` K11 (Act 17)
hard-After `8707b` — the report schema + classify labels are its content
contract; `90aa6` K12 (physical Act 12) hard-After `8707b` + `ec4f6`
per its card text, semantically after K10's contract subtask;
`2c647` K14 hard-After `fb070`/`ec4f6`/`a46e5` (transitively K10, no new
direct edge); `3f392` K13 (Act 21) soft consumer After `8707b` (the
Wizard catalogue publishes the curation skills) alongside its existing
hard K09+A06 text. Operator decisions adopted as recommended defaults
(D1–D8): edges-only at Act 16, no rows moved; dry-run-only pass 1
(writes deferred to K03/K09); five stage skills in one module; gate =
authenticated non-guest reusing today's predicates; AI = seam + fake in
tests only; caps mirror roundtable (depth 20 / attempts 3, batch cap 50,
5 MiB per file); classify vocabulary `personal|shared|seed|canon|
needs-attention` with unknown licence -> `needs-attention` (canon never
assigned in pass 1); state at `$UDOS_HOME/runtime/curation/curation.db`
(remove = delete that visible file). **K10 is not closed** pending K09.
No board rows were moved by this amendment; the edges above are the
record the board takes.

Amendment 2026-12-11 (K11 round): `fb070` K11 keeps its physical Act-17
row but ships a bounded first pass now (the K10/K14 precedent — a bounded
pass may precede its gate, closure may not; Wave-5 cluster
`K09 → K10 → K11 → K14`). Edges recorded (board operator creates; no rows
moved): `fb070` **After `8707b` K10** (hard, already recorded above —
satisfied-by-code for this pass: the `ucore.curation/1` report schema +
classify labels are on `main` and are the package builder's content
contract; hard for closure — `8707b` itself is unclosed pending K09);
soft/satisfied **After `7e8b4` C02** (already recorded — seed content
needs the K1 disposition) and **After `9a836` N01** (already recorded,
satisfied-by-code); **new: soft After `ec4f6` K03** (satisfied-by-code —
the editions/overlay contracts shipped; mirrors K10's recorded edge; the
seed installs into the user vault only, never canon; K03/`ec4f6` stays a
separate owner); **new: hard-for-closure After `a46e5` K09**, recorded
explicitly though transitive via K10 — exactly the treatment K14 got
("transitive via K11 but recorded explicitly"). Explicitly no edge:
`40b08` A03 (Act-18, physically next — adjacency must not be read as
"After", the K06/F10 amendment precedent); `90aa6` K12 is after
K10+K03 only (may run parallel; it later supplies corpus candidates *into*
K11's package shape — a content follower, not a prerequisite). Followers:
`2c647` K14 (Act-12) hard-After `fb070` (already recorded) — K14 closure
still waits on K11 closure + `ec4f6` + `a46e5`; `3f392` K13: no new edge.
Operator decisions adopted as recommended defaults (D1–D6): edges-only
at Act-17, no rows moved; seed endpoint vault-only, reset tasks behind
explicit `seed_tasks: true`, `_seed_user_tasks` retained
demo/maintainer-only and existence-guarded; receipt at
`$UDOS_HOME/data/seed_install.json` keyed by resolved vault path;
content scope stays 2 files (enriched entry page only); backend-only
pass 1 (no setup UI, nothing auto-triggers seeding); bounded pass ≠
closure. **K11 is not closed** pending `8707b` closure ⇔ `a46e5` K09.
Note: the delivery-order "References, not work" list still names `fb070`
(dispatching this card is the board operator's call, recorded here as
the bounded-pass precedent). No board rows were moved by this amendment;
the edges above are the record the board takes.

Amendment 2026-12-13 (K11 closure round): `fb070` K11 closure pass
shipped on top of pinned `3a580738` — CP1 (`601d9da3`) crosses the seed
endpoint gate onto the K09 `canonical_role` matrix (unknown/device
strings 403, legacy `user`/`sorceror` pinned passing), CP2 (`f9bf28b8`)
wires `check_seed_vault.py` as `validate_all.sh` step 6d and a CI
backend-tests step, S3 re-run 86 passed / 1 skipped in disposable roots
(seed 9+9+11, legacy lane, K10 13+13+11+5). No rows moved — edges only,
extending the 2026-12-11 K11 amendment above: `fb070` hard-After `8707b`
K10 (**hard for closure; satisfied-by-code** and qualified 2026-12-13);
hard-for-closure After `a46e5` K09 (**satisfied-by-code** since
2026-12-11 — the 2026-12-11 amendment's "pending `8707b` ⇔ `a46e5`"
tail is superseded); soft After `ec4f6` K03, `7e8b4` C02, `9a836` N01
(all satisfied-by-code; seed installs into the user vault only, never
canon). Explicitly no edge to `40b08` A03 (Act-18 adjacency); `90aa6`
K12 is a content follower (may run parallel; later supplies corpus
candidates *into* K11's package shape); no new edge to `3f392` K13.
Follower: `2c647` K14 hard-After `fb070` for its own closure. Operator
decisions D1–D7 adopted as recommended: satisfied-by-code closure
standard (board operator flips `fb070` Done — this pass records
evidence and does not self-close); seed gate mirrors `canonical_role`;
both validation wirings (6d + CI backend-tests); content frozen at
2 files v3.1.0 `CC0-1.0` builtin; frontend untouched; stay digest-only
(no Ed25519 trust root — K14 D2 inherited); receipt stays at
`$UDOS_HOME/data/seed_install.json`. Handover:
`docs/handovers/K11_SEED_USER_VAULT_CLOSURE_2026-12-13.md`. No board
rows were moved by this amendment; the edges above are the record the
board takes.

Amendment 2026-12-11 (4a28b S5 verification closure): the bounded
uCore pass above (S1–S4) was re-verified on the pinned revision
`cc5e9d42` (backend suites 124 passed / 2 skipped at base; home-path
policy OK) and the two remaining uCore-owned verification lanes were
closed against disposable roots only — S5.1 pins three-layer overlay
precedence (Vault > Shared > activated canon) against the activated
root in the K5 rehearsal harness (`8f2cfd7`), superseding the release
record's "partially evidenced" overlay caveat for the backend lane;
S5.2 exercises Binder Markdown intake in the disposable browser
walkthrough (`bfd8424`, Literature offline read + Workflow queue +
Binder intake, no page errors; feed re-import explicitly left open).
Edges unchanged: `4a28b` stays a reference umbrella at its Act-1 slot,
**After `98110` C01, `7e8b4` C02, `ec4f6` K03, `fdf6b` K01**, closing
only after `98110` + `7e8b4` + `ec4f6` carry evidence; `ec4f6` K03
unchanged; followers (`90aa6` K12, `fb070` K11, `2c647` K14, `a05d6`
K08, `6579c` K07) key off `ec4f6`/`7e8b4`/`98110`, not `4a28b`. The
`active.json` reader (S5) stays gated on operator decision D3;
`global_knowledge_root()` still resolves `UKNOWLEDGE_GLOBAL_ROOT` or
`<public>/global-knowledge`. **The K1–K5 production gate remains open**
— see the dated S5 addendum in
`docs/plans/KNOWLEDGE_K5_RELEASE_RECORD_2026-12-11.md`. No board rows
were moved by this amendment; the edges above are the record the board
takes.

Amendment 2026-12-11 (K09 round): `a46e5` K09 ships the bounded first
pass at its physical Act-20 row (edges only, no rows moved — D7).
Edges recorded (board operator creates): **After `a05d6` K08**
(satisfied-by-code — K09 flips the target-matrix warning to enforced);
**After `f919b`** (disposition only); **After `1683f` A06**
(satisfied-by-code); soft **After `ec4f6` K03** (satisfied-by-code).
Explicitly no edge to `791b3`, `22c21`, `1d243`, `9a836`, `ae2f0`,
`f10`. Followers hard-for-closure After `a46e5`: `8707b` K10, `fb070`
K11, `2c647` K14, `3f392` K13 — their recorded "pending K09" gates are
now satisfied-by-code by this pass (closure of those cards remains
their own operators' calls); `90aa6` K12 indirect via K10, `2bff7` K15
soft consumer, no direct edges. Operator decisions adopted as
recommended defaults (D1–D7): crosswalk editor→sorcerer,
author/contributor→knight, owner→wizard bootstrap alias; first-boot
seeds wizard only, later profiles default knight; owner recovery by
`install_id` match; WordPress inbound stays mapping-only; stored
device-profile strings preview to knight + needs-attention; edges-only
at Act-20. Handover:
`docs/handovers/K09_ENFORCE_ROLES_IDENTITY_2026-12-11.md`. No board
rows were moved by this amendment; the edges above are the record the
board takes.

Amendment 2026-12-11 (K13 round): `3f392` K13 ships the bounded first
pass at its physical Act-21 row (edges only, no rows moved — the
precedent of every 2026-12-11 amendment). Edges recorded (board
operator creates; confirm current columns first): `3f392` **After
`a46e5` K09** (hard, satisfied-by-code — the catalogue's capability
labels and availability flags are projections of the shipped
`human_roles` matrix; `advancedView` stays display-only);
**After `1683f` A06** (satisfied-by-code — skill rows are the
registry's own manifest projection, developer-lane excluded, no
second registry); soft/satisfied **After `ac963`** (the first
editable recipe example the catalogue links to),
**After `8707b` K10** (curation stage skills published in the
catalogue), **After `6efca` K04** (direct-cloud Google labelling
consumed by the Google rows) and **After `2c647`/`2bff7`** (profile
labelling; BitChat normal-visibility pin). Explicitly no new edge
to `22c21`/`40b08` (catalogue entries for unqualified apps stay
unqualified; execution qualification is theirs) or to `791b3`
(manual labelled catalogue only). Operator decisions adopted as
recommended defaults (D1–D5): projection-not-registry (no new
store/scheduler/executor); authenticated-non-guest read gate with
per-row K09 availability (not a wizard-only tab — labels are
information, owning surfaces keep their gates); Google Studio
rows `unsupported` until a backend route exists (no invented
simulation); retired execution listed as `retired`, never
re-offered; Sonic/BitChat pinned visible in normal mode.
Handover: `docs/handovers/K13_ADVANCED_TOOLS_CATALOGUE_2026-12-11.md`.
**K13 is not closed** by this pass (closure standard remains the
board operator's: Google Studio backend, catalogue promotions and
live-account qualification are deferred). No board rows were moved
by this amendment; the edges above are the record the board takes.

Amendment 2026-12-13 (K13 qualification round): CP1 (`d8953711`)
crosses the `GET /api/advanced-tools` gate onto the K09
`canonical_role` matrix (K10 CP1 / K11 CP1 precedent) — human roles
incl. the `sorceror` alias pass; guest residue, unknown strings and
K14 device-profile strings are refused with the same 403. Semantic
placement (no physical row move): Wave-5 K-cluster `a46e5` K09 →
`8707b` K10 / `fb070` K11 → `3f392` K13 → `2c647` K14, `2bff7` K15 a
soft follower. Edges restated (board operator creates; confirm
current columns first): `3f392` **After `1683f` A06** (hard,
satisfied-by-code since 2026-12-10); **After `a46e5` K09**
(hard-for-closure, satisfied-by-code since 2026-12-11 — CP1 re-proves
the gate; the Done-flip stays the operator's call); soft/satisfied
**After `6efca` K04**, **`ac963`**, **`8707b` K10**. Followers (no
hard edge either way): `2bff7` K15, `90aa6` K12 (already shipped
consuming the frozen rows), `2c647` K14. Explicitly no edge to
`40b08` A03 / `22c21` A02 (shipped without the executor; A02 records
K13 as soft consumer only), `791b3` (no scheduled/unattended claim),
`202a4`, `1d243`, `ec4f6`. Row text/status/destinations unchanged, so
the K12 inventory/digest is untouched (`check_corpus_reconciliation.py`
exit 0). Operator decisions adopted as recommended (D1–D5):
qualify-by-code with the Done-flip reserved; mirror the K10/K11
`canonical_role` refusal; Google Studio rows stay `unsupported`
this pass; zero row/catalogue changes; edges only. Handover addendum
in `docs/handovers/K13_ADVANCED_TOOLS_CATALOGUE_2026-12-11.md`.
**K13 is not closed** by this pass. No board rows were moved by this
amendment; the edges above are the record the board takes.

Amendment 2026-12-11 (f919b re-verification): `f919b` (b229c terminal
consolidation card) keeps its physical slot (Act 4 in the dispatch
prompt, Act 5 per the amendments above — operator to confirm the live
board position, D5) and is re-run as a disposition closeout, not a
merge execution: at rollback `c59487f` the 11 archived branches are
re-inventoried (handover addendum in
`docs/handovers/B229C_MERGE_11_BRANCHES_2026-12-11.md`) and again
classify 0 MERGE / 5 SKIP / 6 INVESTIGATE — train0's tip tree remains
byte-identical to squash `e1811ed`, the five non-train0 INVESTIGATE
branches hold 0 changed blobs outside main history, and the remaining
ancestor blobs equal the train0/`e1811ed` blobs. Edges recorded
(board operator creates; no rows moved): `f919b` **After `1506c7d`**
(hard, satisfied-by-evidence); **After `791b3`** (disposition-only);
**After `63899`** (substantive Phase 5 closeout only — `b7a3f51` on
`main`, but no `63899.json` marker exists and the `63899 ↔ f919b`
cycle at line 389 must be broken by the board operator, not by this
repo). Followers After `f919b` (disposition-only, unchanged):
`9a836`, `a10c2`, `15754` (soft, via `9a836`), `a46e5` K09. Explicitly
no edge to `b1ecd` Phase 4 / Mint hardware (hardware-session-gated,
not a predecessor of the disposition), `202a4` F10, or Backlog
`98110`/`7e8b4`/`94e2c`/`b8c39`. **f919b is not closed** by this pass:
the marker stays `blocked` pending the operator decision (accept the
squash history as delivered, or name specific newer hunks to
cherry-pick). No board rows were moved by this amendment; the edges
above are the record the board takes.

Amendment 2026-12-12 (`38478` consolidation umbrella disposition):
`38478` Consolidation sprint — 2026-11-10 is the umbrella narrative for
C01–C08 and stays a **reference**, not dispatchable work — it is already
listed under "Sprint narratives … are references, not work" (line 360),
alongside `4a28b` and `60bc8`. Its work is carried by the Wave 3 C chain
above (`a80a9` C04 → `c68be` C05 → `1a80a` C06 → `6d43c` N06 → `f1185`
C08, `a80a9` → `2ecec` C07 → `6d43c`) and the cross-board tracking cards
(`98110` C01, `7e8b4` C02, `2a4bc` C03). Verified in this snapshot at
pinned `16b6980e`: C01/C05 in PRs #43 `55e7da7` / #46 `144e1fa`; C06
`110743f`; C07 `0ea555b`; N06 `6d43c` at `acb9065d` + CI-stable `a15cab96`;
C08 `f1185` at `eda480e6`; C02 first-pass evidence in
`docs/handovers/C02_GLOBAL_KNOWLEDGE_TRACKING_2026-12-11.md` (GK `main`
`3c4e546…`, archive tags); C03 done (`561e127`). Handover:
`docs/handovers/CONSOLIDATION_CLOSEOUT_2026-12-12.md`, with a dated
addendum in `docs/plans/CONSOLIDATION_SPRINT_2026-11-10.md` reconciling
line 41 vs lines 43/64 and line 62 "remain local" (the register is the
sole C04 disposition authority; the open remainder is SnackMachine/uCode2
runtime qualification only). Edges recorded (board operator creates;
confirm `c68be`/`1a80a`/`2ecec` still name C05/C06/C07 first): `38478`
**After `98110` C01** (hard-evidence, cross-board), **After `7e8b4` C02**
(soft/satisfied-by-consumption — `90aa6` K12 carries the hard
C02→corpus edge), **After `2a4bc` C03** (hard-evidence via `f1185`),
**After `6d43c` N06** (hard, shipped), **After `f1185` C08** (hard, final
predecessor) — i.e. disposition **Done/Reference after `f1185`**,
mirroring `4a28b` (closes only after its predecessors carry evidence)
and `67f9a` (umbrella After all six). No follower within the sprint:
`f1185` is the follower of `38478`'s *work*; `38478` closes after `f1185`.
Explicit non-edges: `38478` is **not** a predecessor of `ec4f6` K03 /
`90aa6` K12 / `2c647` K14 / `fb070` K11 / `22c21` A02 / `40b08` A03 /
`791b3` Round 1 (those key off `7e8b4`/`98110`/`a80a9` directly); parallel
to parent narrative `5bf4a`, not After it; `60bc8` Edition publishing is a
consumer of the C04/C06 register, not blocked by `38478`. Operator
decisions remaining (recorded as recommendations, none taken here):
closure standard (close `38478` now as reference vs stay open pending
`6d43c`/`f1185` board disposition — both shipped on `main`, so the
evidence condition is met); move Act 22 → Done/Reference vs edges-only
(precedent: edges-only, no rows moved); confirm `c68be`/`1a80a`/`2ecec`
labels before creating any edge; `main` branch protection remains a
pre-existing K07 gap, not a new gate. Rhythm evidence at this pass:
extension-register and documentation-guides checkers exit 0, mirror roots
uCore/uCode/uCodePlus only, home-path policy OK. No board rows were moved
by this amendment; the edges above are the record the board takes.

Amendment 2026-12-12 (7e8b4 C02 re-verification round): re-verification
only — the bounded first pass above stands; no re-implementation. Live
read-only GK verification at 2026-12-12T02:00:22Z (resumed at pinned
`cb5f6491f8827b1a8b54e0972cd4a97f79afae8a`, clean `main`, one worktree):
GK `main` is `f93e696384cdb27500dc85a3ace715532390cd5c` (local =
remote, `pushedAt 2026-12-11T12:06:20Z`, sole remote branch), advanced
after the 11 Dec pass from `3c4e546…` by three revival commits touching
only `_index.json` and `learn/revival/*` — no tracked C02 file and no
held spec changed. All ten preserve/archive tags unchanged locally and
remotely; proposal `1b19557` → `5ef7c6b…` still not merged to `main`
(merge base `c69c46c…`); still no common ancestor with the local line;
the three Markdown hashes and GIF absence re-confirmed unchanged.
Evidence: 12 December addendum in
`docs/handovers/C02_GLOBAL_KNOWLEDGE_TRACKING_2026-12-11.md`, plus
dated addenda in `GLOBAL_KNOWLEDGE_RECONCILIATION_2026-11-10.md` and
`CONSOLIDATION_SPRINT_2026-11-10.md` asserting no blind reset/pull and
no installed-canon writes (installed baseline stat-checked only). No GK
edit, fetch/push/pull/merge, or K1–K5 gate closure is claimed.
Placement (unchanged, recorded here per precedent): `7e8b4` keeps its
physical Act slot between `f919b` and `a80a9`; semantically it is a
Wave-3 cross-board evidence gate, parallel-safe — **no physical move,
record edges only**. Act-number drift stands (dispatch Act 5 vs the
11 Dec amendment's Act-7): the board operator must confirm the live
position; do not move rows on either number alone. Edges into `7e8b4`:
**none** — it has no hard predecessor; `98110` C01 is parallel evidence
(consolidation table order C01→C02 is sequence, not dependency;
confirm). Explicit non-edges into `7e8b4`: not After `4a28b`, `f919b`,
`a80a9`, or any Act 1–4 card; physical adjacency is queue truth, not
dependency. Edges out of `7e8b4` (board operator creates; confirm
`c68be`/`1a80a`/`2ecec` still name C05/C06/C07 first): `ec4f6` K03
**After `98110` + `7e8b4` + `fdf6b`** (hard-evidence, already recorded);
`90aa6` K12 **After `7e8b4`** (hard) + After `8707b` K10 + `ec4f6`;
`fb070` K11 **soft After `7e8b4`** (K1 disposition) alongside hard
After `8707b`, also soft After `ec4f6`; `4a28b` closes only after
`98110` + `7e8b4` + `ec4f6` (reference, not dispatchable); `a80a9` C04
**After `7e8b4`** disposition-only, satisfied-by-physical-order;
`6d43c` N06 → `f1185` C08 After C02 evidence + `2a4bc` C03 (`f1185`
directly on `2a4bc`, transitively C02); `38478` **soft/satisfied After
`7e8b4`**, Done/Reference after `f1185`; `6579c` K07 **consumed** C02's
inventory — satisfied-by-consumption, not re-blocked. Explicit
non-edges: no edge to/from `791b3`, `22c21`, `40b08`, `1d243`, `f919b`,
`9a836`, `2c647` (K14 keys off `ec4f6`/`fb070`/`a46e5` directly).
Disambiguation: consolidation C02 `7e8b4` only — not `[4f52c]` F06/C02
(curated-programme numbering), not `fdf6b` K01 (K1 is linked to C02,
not identical). Operator decisions still with the board (defaults
recommended, none taken here): D1 close on tracking evidence vs Wizard
approval + 518-path provenance; D2 `98110` parallel, not predecessor;
D3 adopt `90aa6` hard / `fb070` soft After `7e8b4`; D4 record-edges-only
vs physical move (precedent: edges-only); D5 owner for revising the
three held specs in GK; D6 confirm live Act position and that GK
`main` has not advanced past `f93e696…` since this verification;
D7 confirm dependent IDs before creating closeout edges. No board rows
were moved by this amendment; the edges above are the record the board
takes.

Amendment 2026-12-16 (7e8b4 C02 re-verification round): re-verification
only — the bounded first pass and the 12 December re-verification
above stand; no re-implementation and no closure claim taken from
uCore docs. Live read-only GK verification at 2026-12-16T03:26:46Z
(resumed at pinned `77abbb6a4ca50c8ccd2944c1edff8c610413f6b7`, clean
`main`, one worktree, `origin/main` = pinned SHA): GK `main` is
`7296d7ea4efab8647274ff6f42ae55738e52a757` (local = remote,
`pushedAt 2026-12-15T07:40:51Z`, sole remote branch), advanced
after the 12 Dec pass from `f93e696…` by 15 commits (291 files).
Unlike the 12 Dec drift, the range touches tracked C02 files and
the three held specs narrowly — `personal: false` frontmatter plus
the privacy/feed-gate section (`81040e9`, `61face1`; 7 files, 17
insertions, 2 deletions); the held prose is unchanged on
current-tree evidence (Tomb/Crypt definitions, no fixed model
recommendations / no developer-review-panel promise, no automatic
location inheritance / no complete-offline-mapping claim). All ten
preserve/archive tags unchanged locally (spot-checked remotely);
proposal `1b19557` → `5ef7c6b…` still not merged to `main` (merge
base `c69c46c…`); still no common ancestor with the local line
(`merge-base main preserve/canon-local-main-2026-11-24` exits 1).
The three Markdown hashes drifted again (frontmatter, recorded in
the handover); the GIF remains absent from tree/HEAD and preserved
in recovery `f45573c…`. Evidence: 16 December addendum in
`docs/handovers/C02_GLOBAL_KNOWLEDGE_TRACKING_2026-12-11.md`, plus
dated addenda in `GLOBAL_KNOWLEDGE_RECONCILIATION_2026-11-10.md`
and `CONSOLIDATION_SPRINT_2026-11-10.md` asserting no blind
reset/pull and no installed-canon writes (installed baseline
stat-checked only). No GK edit, fetch/push/pull/merge, or K1–K5
gate closure is claimed. Placement (unchanged, recorded here per
precedent): `7e8b4` keeps its physical Act slot between `f919b`
and `a80a9`; semantically it is a Wave-3 cross-board evidence
gate, parallel-safe — **no physical move, record edges only**;
Act-number drift stands (dispatch Act 5 vs the 11 Dec amendment's
Act-7) and the operator confirms the live position — do not move
rows on either number alone. Edges into `7e8b4`: **none** — no
hard predecessor; `98110` C01 is parallel evidence (consolidation
table order C01→C02 is sequence, not dependency). Explicit
non-edges into `7e8b4`: not After `4a28b`, `f919b`, `a80a9`, or any
Act 1–4 card. Edges out of `7e8b4` (board operator creates; confirm
downstream IDs first): `ec4f6` K03 **After `98110` + `7e8b4` +
`fdf6b`** (hard-evidence); `90aa6` K12 **After `7e8b4`** (hard);
`fb070` K11 **soft After `7e8b4`**; `4a28b` closes only after
`98110` + `7e8b4` + `ec4f6` (reference, not dispatchable); `a80a9`
C04 **After `7e8b4`** disposition-only, satisfied-by-physical-
order; `38478` Done/Reference After `f1185` (soft/satisfied After
`7e8b4`); `6579c` K07 consumed C02's inventory —
satisfied-by-consumption. Explicit non-edges: no edge to/from
`791b3`, `22c21`, `40b08`, `1d243`, `f919b`, `9a836`, `2c647`.
Disambiguation: consolidation C02 `7e8b4` only — not `[4f52c]`
F06/C02, not `fdf6b` K01 (linked to C02, not identical). Operator
decisions still with the board (none taken here): D1 close on
tracking evidence vs Wizard approval + 518-path provenance; D2
`98110` parallel, not predecessor; D3 live IDs/columns/Act
position and the `90aa6`/`fb070` edge shapes; D4 record-edges-only
vs physical move (precedent: edges-only); D5 owner for revising the
three held specs in GK; D6 confirm GK `main` has not advanced past
`7296d7e…` since this verification; D7 confirm dependent IDs
before creating closeout edges. No board rows were moved by this
amendment; the edges above are the record the board takes.

Amendment 2026-12-12 (C04 re-verification round, resumed): re-verification
only — the bounded first pass above (11 December C04 round) stands; no
re-implementation and no S1–S3 drift found. Resumed at pinned
`fd3e2aaa25a64244d835036c6a7889130619f651`, clean `main`, one worktree;
read-only verification at 2026-12-12T02:03:37Z. S0/S1: Google unchanged
`74564ce72afd…`; Publish advanced `d66ec6c48d0a…` → `392e7a6befc1…` with
manifest unchanged (plugin, `/api/publishing`, v0.1.0); Vector unchanged
`f4cc9648e85f…`; SnackMachine unchanged `91eb927d171e…`, no manifest
(three presences re-confirmed); uCode2 still remote-only, no manifest;
uCoreMac advanced to `7ff944c29844…` with manifest unchanged; HomeNook,
SonicScrewdriver, uCoreLinux unchanged; uCode/Groovebox manifest-less;
no sibling checkout modified. S2: catalogue 53 entries (10 applications
+ 43 skills; 9 `discovered-unqualified` incl. `ucode2`, 44 `reviewed`) —
growth since the 11 December 48 is skill entries only; register↔catalogue
ids agree under the alias/explained sets. S3: `check_extension_register.py`
and `validate_extension_manifests.py` exit 0; `test_extension_register.py`
16 passed; `manifest.py`/`registry.py`/`capability_requirements.json`
untouched. Placement (unchanged, recorded here per precedent): `a80a9`
keeps its physical **Act 6** slot between `7e8b4` (Act 5) and `202a4`
(Act 7) with lane **Wave 3 — consolidation closeout**; it is not
sequential Act work and is **not moved into Wave 4** despite being the
A-series entry condition (“`a80a9` C04 is the entry condition for the A
series, which is why it sits in Wave 3 and not here”, Wave 4 above).
Act-number drift stands (the 11 December amendment says Act-8 slot; the
live board says Act 6): the board operator confirms the live position —
precedent is record edges only, move no rows. Edges into `a80a9` (board
operator creates): **After `98110` C01** (hard-evidence — the Publish row
cites uCorePub remote truth, PRs #43 `55e7da7` / #46 `144e1fa`; closure of
`a80a9` waits on `98110` board disposition or its recorded PR evidence,
not on new code); **After `7e8b4` C02** (disposition-only,
satisfied-by-physical-order — Act 6 already sits after Act 5).
Explicit non-edges into `a80a9`: no edge to `2a4bc` C03 (parallel; only
`f1185` waits on it directly), `4a28b`, `ae2f0`, `a05d6`, `a10c2`,
`ec4f6`, `791b3` or `202a4` — all parallel. `f919b` (Act 4, b229c merge)
has no recorded edge into C04: soft sequencing note only (the register
reads `main`, so if the `f919b` disposition changes `main` after this
pass, re-run the S3 checks — do not hard-block on it). Edges out of
`a80a9` (board operator creates; confirm `c68be`/`1a80a`/`2ecec` still
name C05/C06/C07 first): Wave 3 chain `a80a9` → `c68be` C05 → `1a80a`
C06 → `6d43c` N06 → `f1185` C08, plus `a80a9` → `2ecec` C07 → `6d43c`
(`f1185` transitively After `a80a9` via `6d43c`); `688d3` A01, `22c21`
A02, `40b08` A03, `1683f` A06 entry conditions **already
satisfied-by-code** — not re-blocked by this docs-only pass; `90aa6` K12
/ `2c647` K14 **soft After `a80a9`** (their hard edges stay elsewhere:
K12 on `7e8b4`+`8707b`+`ec4f6`, K14 on `ec4f6`+`fb070`+`a46e5`); `6579c`
K07 **satisfied-by-consumption** (already consumed C02/C04 inventory) —
not re-blocked; `38478` Done/Reference **After `f1185`**, not directly
After `a80a9`, and not a predecessor of `22c21`/`40b08`/`791b3`/`ec4f6`/
`90aa6`/`2c647`/`fb070`; `dff49` N07 has no direct C04 edge (Wave 2
N-chain, converges only at `f1185` via N06). Disambiguation:
consolidation C04 `a80a9` only — not the curated-programme
`A01/C04`/`A06/C04` label reuse. Operator decisions still with the board
(defaults recommended, none taken here): D1 closure standard — close
`a80a9` on this repo’s register+checker evidence with `98110` sibling
reads (Q7, recommended) vs require `98110` board closure first (blocks
closure, not the start); D2 confirm live Act position (Act 6 live vs
Act-8 drift) and that `c68be`/`1a80a`/`2ecec` still name C05/C06/C07
before creating follower edges; D3 adopted Q1–Q6 (verification-over-
register; add `ucode2` entry — done 11 Dec; Sonic alias map; SnackMachine
record-only; Kind+API+requirements capability proxy; dated addendum) —
confirm no objection, none taken here; D4 edges-only vs physical move
(precedent: edges-only, recommended). Evidence: dated addendum in
`CONSOLIDATION_SPRINT_2026-11-10.md` (12 December C04 re-verification).
No board rows were moved by this amendment; the edges above are the
record the board takes.

Amendment 2026-12-12 (01a69 spool compact round): `01a69` Spool
compact/detangle/archive maintenance ships as a bounded
verification/gap-closure pass over the already-shipped `spool_compact`
capability (handover:
`docs/handovers/SPOOL_COMPACT_01A69_2026-12-12.md`). Placement: `01a69`
keeps its physical Act-25 row, reclassified semantically as a
Waves-maintenance/archive verification pass, parallel-safe with Act 24
and Act 26 — physical adjacency is queue truth, not dependency. The
sprint-narrative line above listing `01a69` among "references, not work"
is flipped by this amendment to point at the dispatchable card.
Edges recorded (board operator creates; no rows moved): `01a69` **After
`791b3`** Act 13 durable uFlow runs (hard-before any *unattended
scheduled* claim; disposition-only, satisfied-by-code); `01a69` soft
**After `94e2c`** Plan 1 Cronova cutover (the daily-schedule semantics
this job lives under; window cleared 2026-12-07, act 2026-12-08 —
sequence, not a re-implementation blocker); **`a7e78` AV-04 After
`01a69`** (soft — governed recurring archive sync consumes the Gate A/B
schedules and the receipt/index evidence hardened here; operator to
confirm). Explicitly no edge either way to `55528` AV-03, `4f52c` F06
(Act 26), `c66c3`, Bangle phases, or E1/E2 — none touches spool archives,
the scheduler, or the skill registry. Gaps closed in this round:
deterministic `(timestamp, filename)` keeper tie-break; index
`superseded` union across runs (no overwrite-orphaning); `archive_path`
+ `sha256` on every manifest/receipt/index removal record (hash before
move, verified after; corrupt index refused before moving); `detangle()`
reports missing superseded archives + corrupt index; new
`scripts/spool_compact.py` (`--check` writes nothing, `--apply` archives
with manifest/receipt/index); `Removal:` + retention (never auto-delete
`spool-compact-*`) recorded in the service docstring. Registration and
the 04:45 `DEFAULT_JOBS` slot beside `flow_dedupe` 04:40 were already on
`main` and are verified read-only (`check_app_catalogue.py` exit 0;
legacy snackmachine 6-job scheduler untouched, D5). Operator decisions
adopted as recommended defaults (D1–D6): record-only index (no
`spool_list`/`spool_unfurl` resolver); hash+archive-path records; never
auto-delete compact archives in this pass; new CLI beside
`flow_prune.py`; legacy scheduler untouched; AV-04 edge recorded for the
board operator to create. Deferred: live run against the real
`$UDOS_HOME/logs`, archive expiry, resolver migration, AV-04 itself.
No board rows were moved by this amendment; the edges above are the
record the board takes.

Amendment 2026-12-12 (4a28b re-verification round): the bounded uCore
pass above (S0–S5) was re-verified at pinned revision `ed21c60a`
(clean `main`, one worktree): focused backend suites reproduce the S5
baseline exactly (125 passed, 2 skipped — both feed-codec skips owed
by `98110` C01, verbatim in the release record); seed lanes pass
run-only (`test_seed_vault_*` / `test_user_workflow_seeding` 25
passed; `scripts/check_seed_vault.py` manifest digests match; the
migration preview remains read-only). No regression, no code change,
no board rows moved. Placement unchanged: `4a28b` stays a reference
umbrella at its Act-1 slot, **After `98110` C01, `7e8b4` C02,
`ec4f6` K03, `fdf6b` K01**, closing only after `98110` + `7e8b4` +
`ec4f6` carry evidence; followers (`90aa6` K12, `fb070` K11,
`2c647` K14, `a05d6` K08, `6579c` K07) key off those predecessors,
not `4a28b`. The recorded physical-order anomalies (`fdf6b` at
Act-19 yet recorded before `ec4f6`; `2c647` K14 at Act-11 hard-After
`fb070` K11 at Act-17) are noted for the board operator to confirm
against the live board (D4) — edges-over-physical-order doctrine
stands, nothing moved here. The `active.json` reader stays gated on
operator decision D3 (not implemented; env-only resolution); the
feed re-import lane stays blocked on `98110` with no dependency
invented in this repository. **The K1–K5 production gate remains
open** — see the S6 addendum in
`docs/plans/KNOWLEDGE_K5_RELEASE_RECORD_2026-12-11.md`. No board
rows were moved by this amendment; the edges above are the record
the board takes.

Amendment 2026-12-12 (c66c3 round): `c66c3` uDos product refactor plan shipped
as a bounded P0 delta-assessment + negative-test audit over the September plan
already largely executed on `main` (assessment:
`docs/plans/PRODUCT_REFACTOR_P0_DELTA_2026-12-12.md` at pinned revision
`1ee8e946`). Placement: `c66c3` is reclassified from its physical Act-25 slot to
**Backlog/Reference** (`autoReviewEnabled: false`) — it is already listed in
"References, not work" above (line 360) and remains there as source evidence;
this round does not dispatch it as fresh Act-25 implementation between `4f52c`
and `09aea`. Why Act 25 is wrong: physical adjacency is queue truth, not
dependency truth (a10c2 amendment above); its evidence cards lie both before
it (`791b3` Act 13, `22c21`, `90aa6`) and after it (`60bc8` Act 32); as an Act
gate it would violate plan §15 (independent products must not wait for the
notebook programme) and repeat the 2026-12-02 whole-programme timeout
(recorded at lines 29-35 above). Fallback if an Act umbrella must be retained:
after `60bc8`, as a closeout audit only. Edges recorded (board operator
creates; no rows moved): `c66c3` **After `791b3`** (Round 1 durable uFlow runs
— hard evidence for the P4 disposition: `binder_engine.assemble_draft` is
template boilerplate pending the durable run), **After `22c21`** (A02 isolated
executor — P2/P6 negative tests), **After `79cd1`** (GridCore canonical
migration — P1 contracts), **After `90aa6`** K12 + **`8707b`** K10
(layer/archive reconciliation — P0/P9 truth); soft/evidence **After `60bc8`**
(P5) and **`67f9a`** (Bangle disposition, satisfied-by-code per the 2026-12-11
amendment above — do not re-run phases). Explicitly no edge either way to
`94e2c`, `a7e78`, `55528`, `1d243`, `40b08` (downstream of `22c21`), `38478`,
`80696`, `09aea` (narrative; carried by `791b3`/`780ec`), `9d9fe`, or `4f52c`
(soft coordinate only). Followers **After `c66c3`**: `98110` C01 uCorePub,
`233d0` Connections/User Setup, `c843c` workspace cleanup, `5bf4a` completion.
Operator decisions recorded in the assessment (§8 of the P0 delta): D1 scope
(assessment + S3 tests done this round); D2 live GET `/api/developer/repos/*`
reads + cancel POSTs + NanoCoder kept or removed (gates S4 dead-surface
removal — not executed this round); D3 board reclassification vs Act umbrella
after `60bc8` and who moves the row; D4 `README.md` vault-path shorthand
(`~/Vault` vs settings/plan `~/Documents/Vault` — code already agrees with the
plan, doc fix only); D5 Antigravity vs VS Code Copilot/Cline naming; D6 label
`assemble_draft` output as stub pending `791b3`; D7 HomeNook naming adopted.
Verification: `check_home_path_policy.py` OK; focused backend set (retirement,
readiness gate, binder engine, intake, knowledge) 83 passed / 1 skipped at
baseline; S3 negatives green on current code with no xfail (see assessment §9).
No board rows were moved by this amendment; the edges above are the record the
board takes.

Amendment 2026-12-13 (F10/A07 continuation at `868dfbcf`): the sync leg
deferred by the 2026-12-11 F10 amendment (Q5 "mission-free sync receipts")
is closed — per-run `sync_runs` identity in the existing connections store
carries an explicit UUID-validated `mission_id` per manual run; the unified
Queue projects run receipts and suppresses the covered health snapshot;
scheduled intake stays mission-free (handover addendum:
`docs/handovers/F10_MISSION_ID_QUEUE_AUDIT_2026-12-11.md`). Edges unchanged:
`202a4` stays After `dc595` + `1683f`, in "References, not work" as source
evidence; nothing in Act 10-13 depends on it. No board rows were moved by
this amendment; the edges above are the record the board takes.

Amendment 2026-12-13 (K14 re-verification at `22a65c42`): the bounded
first pass above (S1–S6, 2026-12-11) stands; no re-implementation. Edges
unchanged and re-confirmed on record: `2c647` hard-After `ec4f6` K03,
`fb070` K11 and (for closure) `a46e5` K09; soft-After `a80a9` satisfied;
followers unchanged (`90aa6` K12 not blocked; `3f392` K13 / `2bff7` K15
soft consumers). K09's bounded pass shipped the separation this card
handed over: `ROLE_OPTIONS` is now `{Wizard, Sorcerer, Knight}` only
(`frontend-vue/src/stores/identity.ts` — the comment names Crypt/Drone/
Tomb as K14 device profiles), pinned by `identity.test.ts`; the K14
handover's "still lists profile names" line is superseded by addendum.
Sonic evidence now named: SonicScrewdriver `main` at
`9a3845058fdcbf5c636d0fd355572be5a87284da` (2026-12-09), whose recorded
target matrix (`docs/REVIVAL-PLAN-2026-09.md`: first target one minimal
Linux base + x86_64 UEFI; BIOS/ARM/Secure Boot/Apple Silicon each need
independent validation lanes) maps onto `profiles.py` `HARDWARE_TIERS`:
`pc-x86_64` = Sonic's first lane (interactive menu still gated on x86_64
hardware/KVM); `apple-silicon-macos` = native uCore host, never a Sonic
boot claim; `intel-mac`/`arm-sbc` = descriptor-legal, no Sonic boot
evidence yet. No Sonic card ID is invented — `b1ecd` Phase 4 remains the
candidate carrier, operator to confirm. Re-run at this pin: distribution/
drone/mesh/device suites 36 passed; editions manifest/install/K5 +
publish-binder + identity/K09 suites 99 passed, 1 skipped; ruff clean;
home-path policy OK; vue-tsc exit 0; frontend tests 472 passed. Signing
stays digest-only (no Ed25519 trust root chosen; D2 stands). **K14 is
not closed** by this pass: closure waits on the board operator's
disposition of `ec4f6`/`fb070`/`a46e5` (bounded passes only) and on named
Sonic hardware evidence for the hardware leg. Handover addendum:
`docs/handovers/K14_DISTRIBUTION_PROFILES_2026-12-11.md`. No board rows
were moved; the edges above are the record the board takes.


Amendment 2026-12-13 (K12 round): `90aa6` K12 ships the bounded first pass
at its physical Act-12 row (edges only, no rows moved — the precedent of
every 2026-12-11/12 amendment): deterministic read-only crosswalk
`ucore.archive-reconciliation/1` (`backend/app/services/corpus_reconciliation.py`)
over committed plates, K13 Advanced-tools rows and optional explicit K10
live-ref batches; committed inventory `config/corpus_reconciliation.json`
(digest `f93cb9cc7a73…`, 26 items, gated by
`scripts/check_corpus_reconciliation.py`, step 6c in `validate_all.sh`).
Edges recorded (board operator creates; confirm current columns first):
`90aa6` **After `8707b` K10** (hard — the `ucore.curation/1` schema +
classify labels are the content contract; satisfied-by-code, K10 itself
unclosed pending `a46e5`); **After `ec4f6` K03** (hard — edition/overlay
contracts; canon installation stays the separate approved release,
`canon_approval.approved` stays `False`, `canon` never assigned here);
**After `7e8b4` C02** (hard — corpus cleanup preceded by GK tracking
evidence; satisfied by the 2026-12-11/12 tracking + re-verification
passes); soft/satisfied **After `a80a9`** (disposition register) and
**After `9a836` N01** (vault remapping, old roots read-only — migration
is K12's job and this pass moves nothing). Followers: `fb070` K11 is a
content follower (supplies candidates into its package shape, not a
prerequisite); `c66c3` reads K12 evidence (already recorded After
`90aa6`); `2c647` K14 unchanged (not blocked by K12). Operator decisions
adopted as recommended defaults (D1–D6): inventory-before-changes with
zero writes; canon never assigned here; unknown licence never promoted;
K13 rows retained verbatim as `archived-reference` (unsupported Google
Studio rows stay unsupported); live material only as explicit K10
batches; digest over `{schema, items}` mirroring K10. Handover:
`docs/handovers/K12_ARCHIVE_RECONCILIATION_2026-12-13.md`. **K12 is not
closed** by this pass: closure waits on the board operator's disposition
of `8707b`/`ec4f6`/`7e8b4` and on a wizard-approved canon release. No
board rows were moved by this amendment; the edges above are the record
the board takes.


Amendment 2026-12-13 (N06 `6d43c` closeout re-verification round):
`6d43c` N06 closes consolidation C04/C06/C07 as a bounded verification
pass at its current Act-18 physical row (edges only, no rows moved —
the precedent of every 2026-12-11/12 amendment): semantic home remains
**Wave 3 — consolidation closeout** (`a80a9` C04 → `c68be` C05 →
`1a80a` C06 → `6d43c` N06 → `f1185` C08, `a80a9` → `2ecec` C07 →
`6d43c`), not sequential Act work after Act 17 or before Act 19.
Evidence at pinned `7cbed95f`: C04 register + checker (re-verified
`a80a9`), C06 guides/redirects (`110743f`), C07 `0ea555b`, N06 shipped
at `acb9065d` + CI-stable `a15cab96`. S0 root cause for CI run
`47355761589`: pre-`a15cab96` head `acb9065d` (cancelled, no retained
jobs); pinned `7cbed95f` CI run `49090958368` is green (all three
jobs). CP1 `652ea23d` pins `test_checked_in_register_is_current`
hermetically (empty `UDOS_ROOT`/`UDOS_HOME`, explicit
`repo_root`/`discovered={}`); S3 removes the garbled clause at
`docs/EXTENSION_REGISTER.md:58-60`. Full local `backend/tests` shows 5
pre-existing failures reproducing identically without CP1. Handover:
`docs/handovers/N06_CONSOLIDATION_CLOSEOUT_2026-12-13.md`, with a dated
addendum in `docs/plans/CONSOLIDATION_SPRINT_2026-11-10.md`. Edges
recorded (board operator creates; confirm `c68be`/`1a80a`/`2ecec` still
name C05/C06/C07 on the live board first): `6d43c` **After `a80a9`**
(hard), **After `1a80a`**, **After `2ecec`**; transitively After
`98110`/`7e8b4`/`2a4bc`; `f1185` **After `6d43c`** (hard, final
predecessor); `38478` Done/Reference After `f1185`, not a predecessor
of anything; `dff49` N07 converges at `f1185` with no direct C04 edge;
`60bc8` consumes the C04/C06 register, not blocked by N06. Operator
decisions adopted as recommended defaults (Q1-Q5): close on this
repo's evidence + green CI rerun; hermetic pin over data correction
(S0 showed no drift); edges only, no Act-18 move; S3 fix included;
per-SHA CI green accepted given no branch protection (K07 gap). No
board rows were moved by this amendment; the edges above are the
record the board takes.

Amendment 2026-12-13 (`60bc8` Edition publishing bounded pass): `60bc8`
keeps its physical Act-18 row between `4f52c` and `3bb0c`; no rows moved
(edges-only precedent). Semantics: bounded verification/closeout pass over
code already on `main` (the `01a69`/Bangle disposition pattern), not fresh
Act implementation. Evidence at pinned
`e22c905715aed12a5c69ba8a4f34b5c87c169486`: `preview_edition_links` is
single-file heading-only (no manifest URLs, no `restricted` status);
`publish_edition` now renders label-less/unresolved links, embeds and
non-anchor Markdown hrefs as safe text (no raw private paths); backend
binder tests pin the four-status preview matrix, no-write preview,
privacy-safe publish output and a local `local_static` witness with receipt
fields and earlier-edition preservation; `NotebookBinderPanel.test.ts`
covers Review links (four status labels), the error path and Export receipt
rendering. Dated addendum in
`docs/plans/EDITION_PUBLISHING_SPRINT_2026-11-11.md` reconciles the sprint
prose to the `EDITIONS_AND_PUBLISHING.md` ceiling (historical 770/15/164
counts and live-host 200s are not re-asserted). Edges recorded (board
operator creates; confirm `a80a9`/`1a80a`/`98110`/`ec4f6` still name
C04/C06/C01/K03 on the live board first): `60bc8` **After `a80a9`** C04
(hard-evidence, satisfied-by-code), **After `1a80a`** C06 (hard-evidence,
satisfied); `60bc8` **closure** **After `98110`** C01 Track uCorePub delivery
(hard for the manifest/compiler and Row-4 transport/canonical/withdrawal
rows, not a start-blocker for the local pass — `98110` sits at Act 24,
physically after Act 18; record the edge, do not move rows) and **After
`ec4f6`** K03/C13 (hard for Row 4, K5 disposable-Public record owed there);
soft/satisfied: After `8707b` K10, After `79cd1` GridCore migration (Row 5
only). Explicit non-edges: `60bc8` is **not** After `38478`/`6d43c`/`f1185`/
`dff49` (recorded above), nor After `791b3`/`22c21`/`40b08` for the local
pass (only queued-cloud Row 3 would need durable uFlow); no follower gains
a hard After — `3bb0c`, `c843c`, `233d0`, `d37f8`/`e62b9` are disjoint-file
parallel work; `c66c3` soft-evidence After `60bc8` retained as-is; `05a9a`
(Plan) is at most a soft evidence consumer. Operator decisions remaining
(recommended defaults, none taken on the board here): adopt edges-only /
no-move; close `60bc8` as narrative after this bounded pass with cloud rows
handed to `98110`/`ec4f6`; keep the `publish_local` gate on preview; record
the `98110` closure edge despite physical order. Deferred to owners: Row 2
manifest + `rewrite_wiki_links` and Row 4 transport/canonical/withdrawal →
uCorePub via `98110`; Row 3 cloud half (origin registry, Sorcerer transport,
uFlow queue) needs an approved-origin owner/store decision; Row 5 spatial →
after `79cd1` + approved-fields decision (`doclang_bridge._document_location`
extracts `place_ref`/`lat`/`lon` for export, publish path ignores it); Row 6
→ WordPress owner (confirm task-API origin + HubSpot mapping first); live
cross-layer Vault inventory → operator-run aggregate follow-up. No board
rows were moved by this amendment; the edges above are the record the board
takes.

Amendment 2026-12-13 (`c843c` workspace cleanup disposition): `c843c` does
not belong at Act 16 as dispatchable work. It is reclassified to
**Backlog/Reference** (`autoReviewEnabled: false`; board operator creates
that state — this repo records the edges only and moves no rows, the
`c66c3` precedent). It is already listed under "References, not work"
above (line 356, broad umbrella plans) and remains there as source
evidence; this round does not dispatch it as fresh Act-16 implementation.
Why Act 16 is wrong: its constituents already occupy Acts/Waves before and
after it (`ae2f0` K05, `a05d6` K08, `ec4f6` K03, `40b08` A03, `fdf6b` K01,
`3f392` K13, `2bff7` K15, `38478`, `4f52c` F06, `9a836` N01 — the
reverse-order defect the Bangle amendment corrected for `67f9a`); its
evidence sits in Review, physically after it (`202a4`, `2c647`, `90aa6`,
`791b3`, `22c21`, `1d243`, `6d43c`, `8707b`, `fb070`); its closeout sits in
Plan, physically before it (`dff49` N07, `f1185` C08, `15a98` F07,
`05a9a` F08). Semantically the programme spans Waves 2–5 (N chain → C
chain as the A-series entry condition → A series → K series); no single
Act slot can represent that. Fallback if an Act umbrella must be retained:
after `60bc8`, as a closeout audit only — not recommended. S1 mapped every
F/A/K/W ticket in `CURATED_APPLICATIONS_CLEANUP_SPRINT_2026-11-09.md` at
pinned `e7fa831…` to shipped-bounded / satisfied-by-code / open /
superseded-prose (handover evidence table); no current source gap names
`c843c` as dispatchable work, so it remains Reference (lines 346–350).
S2 re-ran the Slice-1 demonstration suites on disposable fixtures only
(`MissionControlPanel`/`NotebookBinderPanel`/`WorkflowQueuePanel` 13
passed; `test_unified_queue.py` 61 passed) — no defect, so S4 (gap pinning)
did not fire. Dated addendum in
`CURATED_APPLICATIONS_CLEANUP_SPRINT_2026-11-09.md` reconciles the stale
prose ("Slice 1 in progress" / roles-curation "remain open" / "container
execution unqualified" / consolidation "uncommitted");
`EXTENSION_REGISTER.md` untouched as sole C04 authority. Edges recorded
(board operator creates; confirm `688d3`/`1683f`/`dc595`/`60784`/`3290c`/
`c68be`/`1a80a`/`2ecec`/`2a4bc`/`6579c`/`6efca` still name their tickets on
the live board first): `c843c` **After `791b3`** Round 1 durable uFlow runs
(hard — hard-before any unattended/scheduled claim across the
programme, `c66c3` precedent); **After `688d3` A01 → `22c21` A02** (hard,
transitive — A02 shipped bounded/manual-only 2026-12-11; A03 `40b08` is
hard After both); **After `8707b` K10 + `90aa6` K12** (hard —
layer/archive reconciliation truth; `90aa6` hard-After
`8707b`+`ec4f6`+`7e8b4`, all satisfied-by-code, board flip owed);
**After `ec4f6` K03** (hard for canon closure — the edition contract
K12/K14/`60bc8` Row 4 key off; approval still open, blocks *canon
closure*, not this disposition pass); **After `f1185` C08** (hard, final —
consolidation convergence point `a80a9→c68be→1a80a→6d43c→f1185`; `38478`
precedent is Done/Reference after `f1185`); **After `98110` C01 Track
uCorePub** (hard for closure — publish/canon transport rows, `60bc8`
closure precedent; physically after Act 16, record the edge, do not move
rows); soft/evidence **After `c66c3`** (its amendment names `c843c` a
follower; `c66c3` itself is Reference, fallback "after `60bc8`, closeout
audit only"), **After `79cd1`** GridCore migration, **`60bc8`** (Review —
edition evidence), and **`202a4`** F10 (stays Reference, After
`dc595`+`1683f`). Followers: **none** — no supplied card gains a hard
After on `c843c` (line 1288: disjoint-file parallel work); `233d0` (Act 17)
and `5bf4a` (Act 21) are parallel umbrellas listed at line 356, not
downstream. Explicit non-edges: not After `38478` (parallel narrative,
Done/Reference after `f1185`); not After `55528` AV-03 / `a7e78` AV-04
(live-pilot evidence owed to K04/K05, not to this pass); not After `4f52c`
F06 (soft coordinate only); not hard-After `9a836` N01 / `1d243` K06 /
`2bff7` K15-upstream (soft or deferred legs); `c843c` is **not** a
predecessor of `ec4f6` / `90aa6` / `2c647` / `fb070` / `22c21` / `40b08` /
`791b3` (the `38478` non-edge list applied by analogy). Operator decisions
recorded as recommendations (D1–D8, none taken on the board here): D1 keep
Backlog/Reference pending constituent board flips (`f1185`/`fb070`/`90aa6`
satisfied-by-code, not board-closed) vs Done/Reference now on the same
evidence; D2 confirm live labels/columns/flags for the IDs above before
creating any edge; D3 edges-only reclassification (adopted); D4 `f919b`
disposition (`blocked` marker) still owed; D5 satisfied-by-code governs
closure evidence for `a46e5` K09 (board flip owed); D6 digest-only stands
for K14 until an Ed25519 trust root is chosen; D7 `main` branch protection
still owed to `05a9a` (F08 gate); D8 docs disposition + S2 fixture re-run
(scope done this round). Deferred to owners: A03 reading-pack payload +
uninstall (`40b08`); A04 packs/hardware (`3290c`); F07 reader parity
(`15a98`); F08 certification/clean-install/protection (`05a9a`); K03 canon
approval + K5 record (`ec4f6`/`98110`); K13 promotions/Google Studio
backend; K14 signing + Sonic hardware leg; K01 unattended cadence;
legacy list/board + historical-document migration; Vault/workflow bridges
(`registered_bridges=[]`); W03–W06 live round-trips (`55528`/`a7e78`);
Linux adapters. Handover:
`docs/handovers/C843C_WORKSPACE_CLEANUP_DISPOSITION_2026-12-13.md`. No
board rows were moved by this amendment; the edges above are the record
the board takes.

Amendment 2026-12-13 (233d0 Connections/User Setup audit): `233d0` shipped
as a bounded verification-and-gap-closure audit over the Nov-09 plan
already largely executed on `main` (handover:
`docs/handovers/233D0_CONNECTIONS_SETUP_AUDIT_2026-12-13.md` at pinned
`7a0042c`; dated truth addendum in
`docs/plans/CONNECTIONS_AND_USER_SETUP_2026-11-09.md`). Placement: `233d0`
is reclassified from its physical Act-16 slot to
**Backlog/Reference** (`autoReviewEnabled: false`; board operator creates
that state — this repo records the edges only and moves no rows, the
`c66c3`/`c843c` precedent). It is already listed under "References, not
work" above (line 356, broad umbrella plans) and remains there as source
evidence; this round does not dispatch it as fresh Act-16 implementation.
Why Act 16 is wrong: its constituent cards already implemented and
re-verified its contents before it (`ae2f0` K05 Act 1, `a05d6` K08 Act 2,
`6efca` K04, `202a4` F10) — the same reverse-order defect corrected for
`c843c`; its closeout cards sit in Plan after it (`dff49`, `f1185`, `15a98`,
`05a9a`). Physical adjacency is queue truth, not dependency truth.
Fallback if an Act umbrella must be retained: after `60bc8`, as a closeout
audit only — not recommended. Edges recorded (board operator creates;
confirm live labels first; no rows moved): `233d0` **After `ae2f0` K05**
(hard-evidence, satisfied-by-code — K05 consumed this engine's stable-ID/
conflict semantics), **After `a05d6` K08** (hard-evidence,
satisfied-by-code — quickstarts already describe `/setup` and Google
credential setup), **After `6efca` K04** (hard-evidence; confirm its live
board state, absent from the supplied lanes, i.e. presumably closed);
soft/evidence **After `c66c3`** (per the existing follower record above; must
not be hard — `c66c3` is itself Reference), **After `791b3`** (only for any
scheduled/unattended claim), **After `202a4` F10** (`sync_runs` mission
identity already in `store.py`), **After `79cd1`** (only because
`UserSetupSurface.vue` imports `@udos/gridcore/seeds/layer-map`).
`f919b` disposition: its merge evidence (`16b6980e`) is an ancestor of
`main` — satisfied-by-code, no action. Followers — soft/evidence only; no
card gains a hard After on `233d0` (line 1288: `233d0`, `d37f8`/`e62b9` are
disjoint-file parallel work): `d37f8` E1 and `e62b9` E2 **consume** the
collection/contacts this card defines (current Act 17→18 adjacency is
correct as consumer order; keep it, record soft edges only); Plan-lane
`15a98`/`05a9a` are soft evidence consumers of this audit's outcome;
`dff49`/`f1185` read its closeout handover (soft). Explicit non-edges: not
hard-After `55528` AV-03 (soft coordinate for live-pilot evidence), `a7e78`
AV-04, `98110`, `38478`, `80696`, `5bf4a`, `9d9fe`, `94e2c`; not a
predecessor of `ec4f6`/`90aa6`/`2c647`/`fb070`/`22c21`/`40b08`/`791b3`.
Operator decisions recorded as recommendations (D1–D8, none taken on the
board here): D1 Reference/closeout-audit vs retain Act-16 dispatch; D2
fixture-only, `qualified: False` unchanged, no live pilot this round; D3
Google Notes unsupported + SnackMachine handoff accepted; D4 Gmail
metadata+snippet/200-cap accepted; D5 Ollama step 5 + required seeded
location accepted; D6 Apple-only scheduled / Google manual accepted; D7
"Settings → Feeds" string fixes taken in S5 (bounded); D8 live-pilot inputs
follow-on only under AV-03. Gaps closed this round: `google_auth.client()`
env secret now tries the primary `GOOGLE_OAUTH_CLIENT_SECRET` before the
alias (failing-test-first); six destination strings name the rendered
Feeds tab. Verification: focused backend set 133 passed;
capability-matrix/home-path/documentation-guides/backend-environment
checks exit 0; frontend `vue-tsc` exit 0, full suite 524 passed; no live
authorization, Apple permissions or remote writes. Deferred to owners:
live pilot + `qualified` flip (`55528` AV-03); Drive Notes adapter; Gmail
full-body import; incremental cursors; Google scheduled polling (`791b3` +
K09); E1/E2 on real data; K05 follow-ons. No board rows were moved by this
amendment; the edges above are the record the board takes.

Amendment 2026-12-13 (`98110` C01 Track uCorePub delivery, bounded first
pass S0–S4): `98110` keeps its physical Act row and Act lane; **no rows
moved** (edges-only precedent, incl. the identical `60bc8` inversion).
Semantic class unchanged: Wave-3 cross-board evidence gate — cross-board
tracking cards close on the owning board's evidence, not on uCore work.
Evidence at pinned `cc50b28c111bec0a96933184d0113163dcd59a84` (CP1
`c6216836`; handover `docs/handovers/C01_UCOREPUB_TRACKING_2026-12-13.md`):
sibling uCorePub `main` `890fa15deb8e856afdd4bac6250e1382c877512c`,
clean, local = remote parity (read-only `ls-remote`, no fetch/edit);
manifest unchanged (plugin, `/api/publishing`, v0.1.0) at the C01
pinning commits `d66ec6c… → 3a887ba → 392e7a6befc17b41ecc601691c856093362e1469`
and at HEAD, matching the `ucore-publish` register row — no register
drift (sibling package `0.2.0` vs manifest `0.1.0` recorded for the
Publish owner, compared by no checker). S1 green in both modes, mocked
transport, no live provider call: sibling full suite 41 passed (59
subtests; adapter 25 passed, configured/unconfigured core incl.
configured-but-not-enabled → unavailable with no `remote_id`);
`grep 1001` on `cloud_adapter.py` = 0 hits, sole `success: True`
requires HTTP 201 + valid `int` id + matching status. uCore pins 41
passed (publish binder 5, binder API 4 incl. non-`local_static` → 400,
binder engine 11, extension register 16); feed lanes **skip** owed by
`98110` (K5 rehearsal 4 passed/1 skipped; shared-markdown feed lane
skipped) — codec present in sibling source since `455e696` but not
installed into this checkout's import path, so the "codec absent" guide
phrase is corrected (S3, `EDITIONS_AND_PUBLISHING.md` only; K1–K5 gate
stays open). Dated addendum in
`docs/plans/CONSOLIDATION_SPRINT_2026-11-10.md` supersedes the
"awaiting publication" vs "delivered in PRs #43/#46" ambiguity with this
evidence (history untouched). Edges recorded (board operator creates;
confirm live labels/columns/full IDs for `98110`/`a80a9`/`ec4f6`/`fdf6b`/
`38478`/`60bc8`/`c843c`/`f1185` first — short-ID collisions exist, and
Act-number drift stands: Act 16 live-supplied vs "Act 24" cited in the
13 Dec `60bc8` amendment; do not move rows on either number alone):
into `98110` — **none hard** (not After `7e8b4`/`a80a9`/`ec4f6`/`f919b`/
`9a836`/`38478`/`4f52c`; C01→C02 table order is sequence, not dependency;
at most soft coordinate After `c66c3`); out of `98110` — `a80a9` Act 6
**After `98110`** (hard-evidence; closure waits on `98110` board
disposition or its recorded PR evidence); `ec4f6` Act 7 **After
`98110` + `7e8b4` + `fdf6b`** (hard-evidence; uCorePub owns the K2
compiler/datasets manifest, feed re-import lane stays blocked on
`98110`); `38478` Act 12 **After `98110`** (+ `7e8b4`/`2a4bc`/`6d43c`/
`f1185` final; Done/Reference, predecessor of nothing); `60bc8` Review
12 **closure After `98110`** (hard for manifest/compiler + Row-4
transport/canonical/withdrawal; not a start-blocker for its local pass);
`c843c` Review 16 **After `98110`** hard-for-closure (publish/canon
transport rows). Transitive only, no direct edge: `f1185` Plan 2 via
`a80a9→c68be→1a80a→6d43c→f1185`; `dff49` Plan 1 converges only at
`f1185`. Soft/satisfied-by-consumption, no new hard edge: `6579c` K07;
`90aa6` K12 / `2c647` K14 (hard edges stay on `7e8b4`/`8707b`/`ec4f6`/
`fb070`/`a46e5`). Explicit non-edges out: `22c21`, `40b08`, `791b3`,
`55528`, `a7e78`, `15a98`/`05a9a`, `9a836`, `f919b`, and physically-next
`5bf4a` Act 17 (parallel umbrella) key off `a80a9`/`7e8b4`/`ec4f6`
directly. Operator decisions adopted as recommended defaults (D1–D5):
closure standard = sibling SHA + S1 tests + remote parity, not uCore
PRs alone; read-only sibling inspection/test run authorised and used
(no fetch/push/edit); live labels/columns/full IDs confirmed by the
operator before any edge is created, edges-only/no-move; fabrication
still present would stop-and-escalate to the uCorePub owner (S1 found
it removed, so no escalation); `98110` closure scope = cloud-success
removal, with K2 compiler/feed completeness staying with
`ec4f6`/`60bc8` closure edges. Deferred to owners: live WordPress
qualification + live-host 200s/canonical/withdrawal/cache (Row 4);
feed-codec install + K5 re-import execution (`ec4f6`); manifest-driven
`rewrite_wiki_links` qualification beyond sibling presence; GridCore
Row 5; in-tree fixture retirement; sibling package-version alignment;
branch protection (`05a9a`). No board rows were moved by this
amendment; the edges above are the record the board takes, and the
handover edge list is ≡ this amendment.

Amendment 2026-12-13 (`5bf4a` workspace completion disposition, bounded
verification-and-gap-closure pass S0–S4): `5bf4a` keeps its physical Act
row; **no rows moved** (edges-only precedent, incl. `38478`/`c843c`/`233d0`).
Semantic class: **Done/Reference after `f1185`** (board operator creates
that state; `38478` precedent verbatim — "`f1185` is the follower of
`38478`'s work; `38478` closes after `f1185`"). It is already listed under
"References, not work" (line 356, broad umbrella plans) and remains there
as source evidence; this round does not dispatch it as fresh Act-16 work.
Why Act 16 is wrong: constituents shipped before it (`9a836` N01,
`a80a9` C04 via N06, `7e8b4` C02 disposition-only, `ec4f6` K03); closing
evidence sits after it (`6d43c` N06 Review → `dff49` N07 Plan → `f1185`
C08 Plan; `dff49` converges only at `f1185`, no direct C04 edge). Evidence
at pinned `f22c275…` (handover
`docs/handovers/5BF4A_WORKSPACE_COMPLETION_DISPOSITION_2026-12-13.md`;
CP1 `606832cb` spec repair, CP2 `7229483b` CI wiring): S1 map classifies
N01–N06 shipped, N07 open-owned, Rounds 1–2 satisfied-by-code, Rounds 3–4
open-owned; S2 counts — capability-matrix/home-path/documentation-guides/
backend-environment exit 0, focused backend set 125 passed, `vue-tsc`
exit 0, full frontend suite 524 passed, `qualified: False` unchanged;
the 19-case matrix failed pre-repair on locator drift from the
2026-12-09 rework (never in CI), re-pointed fixture-only and passing
20/20 with `vault-n01`, now wired into `ci.yml` mirroring Format Smith
(supersedes the sprint doc's "still not wired into CI" / "Twelve
Chromium cases" prose via dated addendum; history untouched). Edges
recorded (board operator creates; confirm live position/full IDs first —
Act 16 supplied vs Act 17/21 drift stands, and confirm whether
`e3da7`/`d903f`/`13473`/`efaca` still name cards before any edge to them;
no rows moved): `5bf4a` **After `f1185`** (hard, final, closure only);
evidence predecessors satisfied-by-code `9a836` N01, `a80a9` C04 (via
N06), `7e8b4` C02, `ec4f6` K03; soft coordinates only `55528` AV-03 /
`a7e78` AV-04 (live-pilot evidence owed to K04/K05/AV-03) and `a46e5` K09
/ `2c647` K14 (hard only for live/Drone claims). Followers: none — no card
gains a hard After on `5bf4a`. Explicit non-edges: not After `38478`
(parallel narrative); not hard-After `55528`/`a7e78`/`98110`; not a
predecessor of `ec4f6`/`90aa6`/`2c647`/`fb070`/`22c21`/`40b08`/`791b3`
(the `38478` non-edge list). Operator decisions recorded as
recommendations (D1–D6, none taken on the board here): D1 Done/Reference
after `dff49`+`f1185`; D2 live-board verification before any edge;
D3 CI wiring taken this round; D4 Rounds 3–4 deferred (fixtures
unidentified, no live calls); D5 WordPress section deferred to
`60bc8`/`98110`/`ec4f6`; D6 Apple Mail key migration deferred to
recovery qualification. Deferred to owners: live Rounds 3–4 (`55528`/
`a7e78`); remote Drone enrollment / independent profile auth (K09/K14);
Linux adapters (truthful unsupported); Apple Mail Message-ID key
migration; per-field round-trip fixtures; WordPress task endpoint/
Forminator/HubSpot (`60bc8`/`98110`/`ec4f6`); Contacts/VIP/Binder-link
panel (verify-by-K05 `ae2f0`); seed plates (`fb070`), content migration
(`90aa6`), installed canon (`7e8b4`), branch protection (`05a9a`).
Fallback if an Act umbrella row must be retained: after `60bc8`, closeout
audit only — not recommended. No board rows were moved by this amendment;
the edges above are the record the board takes, and the handover edge
list is ≡ this amendment.
Amendment 2026-12-13 (`9d9fe` Sprint 3A disposition, bounded verification pass
S0–S4): `9d9fe` keeps its physical Act row as queue truth; **no rows moved**
(edges-only precedent, incl. `c66c3`/`c843c`/`5bf4a`). Semantic class:
**Backlog/Reference** (`autoReviewEnabled: false`; board operator creates that
state — `c66c3` precedent). It is already listed under "References, not work"
(line 356, broad umbrella plans) and remains there as source evidence; this
round does not dispatch it as fresh Act-16 work. Why Act 16 is wrong: the
governing 2026-09-12 refactor (`UDOS_PRODUCT_REFACTOR_PLAN_2026-09-12.md:12,16`)
retires the internal IDE/Dev Mode — preserved evidence "must not be used to
resume internal IDE expansion" — repeated at `TODO.md:13`; at pinned
`0d9d2e34` `POST /api/developer/chat` is deleted, developer executor scope
refuses before provider contact (`executor_selector.py:102-104`), `/developer/*`
redirects (`router/index.ts:68-70`), and `c66c3`'s amendment above already
records an explicit no-edge to `9d9fe` (P0 delta §4). Evidence (handover
`docs/handovers/9D9FE_SPRINT3A_DISPOSITION_2026-12-13.md`; dated addendum in
`docs/DEV_CHAT_SPRINT3A_VERIFICATION_2026-09-06.md`): S0/S1 inventory every
surviving remnant (GET reads + 2 cancels `routes.py:215-245`, dead
`frontend-vue/src/surfaces/developer/*` ×9, shell/seeds state, NanoCoder wiring
+ `vendor/sources.yaml:5-14` pin) and map every Sprint 3A claim to retired /
preserved-elsewhere (Binder `binder_engine.py:585-599,743,951`; user-scope
Ollama `executor_selector.py:92-100`; diagnostics → external CLI/MCP) /
residual (D2); S2 re-run at pinned rev — home-path OK, retirement 9 +
readiness 10 + chat-contract 2 + chat-intents 1 = **22 passed**, no xfail,
extension register exit 0, `/api/developer/chat` 404/405 on the wire; S3 did
not fire (no defect, no test fix, no CP2). Edges recorded (board operator
creates; confirm live columns/full IDs for `c66c3`, `80696`, `9d9fe` first —
Act numbering has drifted, `5bf4a` D2; `9f8c5b7…` is absent from this snapshot;
no rows moved): `9d9fe` **After `c66c3`** (hard, disposition-only;
satisfied-by-code — P0 delta §2 P2 row + §9; evidence-ordering, not a dispatch
gate, `c66c3` itself Reference); soft **After `80696` 1G** (surviving OK
Assistant/model-routing lane; no `80696` handover exists in this snapshot — no
edge created until the operator confirms its live column). Explicit no-edge to
`79cd1`, `4f52c`, `119a9`, `94e2c`, `b8c39`, `38478`, `22c21`, `791b3` (the
`c66c3` no-edge list by analogy; physical adjacency ≠ dependency). Followers:
none — no card gains a hard After on `9d9fe`; explicitly not a predecessor of
`80696`, `119a9`, `94e2c`, `b8c39`, `9f8c5b7…`, `9a806` (its
Hivemind/Roundtable/Budget/agents/skills audit legs belong to `9f8c5b7…` +
`a80a9` C04 register). Operator decisions recorded as recommendations (D1–D4,
none taken on the board here): D1 accept Reference reclassification; D2
inherited residual-surface keep-vs-remove (gates dead-surface removal, not
executed); D3 confirm live columns/full IDs before creating the two After
edges; D4 close Reference on `c66c3` board disposition alone (`80696` handover
gates only the soft edge). Deferred: D2-gated removal (GET reads, cancels,
`developer_operations.py`/`nanocoder_acp.py`, vendor pin, dead developer
frontend ×9, shell/seeds state); Sprint 4 Zen/native scope (superseded, do not
resume); backend-audit legs → `9f8c5b7…`/`a80a9`; paid budget enforcement +
clean-install certification → `05a9a` F08. Fallback if an Act row must be
retained: after `60bc8`, closeout-audit only — not recommended. No board rows
were moved by this amendment; the edges above are the record the board takes,
and the handover edge list is ≡ this amendment.
Amendment 2026-12-13 (`fdf6b` K01/C13 gap-closure pass CP1–CP4): **no rows
moved** (edges-only precedent). `fdf6b` keeps its physical Act-9 row; the
recorded anomaly (`ec4f6` K03 physically before `fdf6b`, while line 115
records "`fdf6b` K01 supplies the interest/profile selection K03 consumes")
blocked nothing — both bounded passes shipped — so no renumbering is
proposed; the operator confirms live columns before creating edges (D7).
Edges (board operator creates; `a22c6` K02 → `fdf6b` hard for the run path,
satisfied-by-code — digest runs enqueue into `ResearchQueue`, K02 owns
dedupe/citations/layers, no new intake lane; `791b3` → `fdf6b` hard-before
any unattended-cadence claim, satisfied-by-code via the shipped maintenance
tick pass below — board flip owed; `202a4` F10/A07 → `fdf6b` hard only if a
mission field is added, deferred D3, no edge now; `a46e5` K09 → `fdf6b` soft,
only if unattended fetch later takes a role/Drone policy; `fdf6b` → `ec4f6`
K03 hard-evidence (recorded, line 115); `fdf6b` → `fb070` K11 and `90aa6` K12
soft consumers; `fdf6b` → `4a28b` umbrella hard-evidence for closure (per
`KNOWLEDGE_COMPLETION_SPRINT.md`: closes only after `98110` + `7e8b4` +
`ec4f6` + `fdf6b` carry evidence; `fdf6b` evidence now carried by the
2026-12-11 handover + this closing pass). Explicit non-edges: not After
`40b08` A03 / `22c21` A02, not After `55528`/`a7e78`, not a predecessor of
`791b3` or `a22c6`, no edge to `3f392` K13 (adjacent row only). Evidence
(handover `docs/handovers/K01_INTEREST_DIGEST_CLOSING_2026-12-13.md`):
CP1 budget honesty (plans/limits label network/storage estimates at
64 KiB/item; `research_fetch_cap_bytes` pinned by test to
`ResearchQueue.MAX_FETCH_BYTES` 2,000,000); CP2 `max_time_seconds_per_run`
enforced as enqueue deadline with named skips; CP3 unattended cadence via
the maintenance minute tick (`run_due_interest_digests`, pure rolling
`digest_due` daily/weekly from `last_run_at`, manual never unattended,
per-profile isolation, catch-up once on wake). Operator decisions D1–D7
recorded as recommendations taken in-round (D1 execute via tick, D2 rolling
period, D3 mission defer, D4 estimate standard, D5 Binder UI defer, D6 close
on evidence subject to operator board flip, D7 live-board confirmation
before edge creation). Deferred remains: hard per-byte enforcement
(K02-owned), conditional fetching/feeds (K02), mission field (D3),
Binder-projection UI (D5). No board rows were moved by this amendment; the
edges above are the record the board takes, and the handover edge list is
≡ this amendment.
Amendment 2026-12-13 (`119a9` local-first library bounded Gate 0/1 slice):
**no rows moved** (record-edges-only precedent). `119a9` keeps its physical
Act-15 row but is reclassified from "Broad umbrella plans … References, not
work" (line 356) to a bounded verification-and-gap-closure pass over Gates
0–2 slice already shipped on `main` @ `7414cf1` (feed→uFlow promotion with
Spool receipts, spatial tap + handshake fixture, Binder/Tomb pilot), with
Gates 3–4 deferred behind their owners. Edges (operator creates; confirm
live columns first — Act numbers have drifted before): hard-disposition
satisfied-by-code `f919b` (Act 3) + `9a836` N01 (Act 4); hard-for-Gates-3–4
`ec4f6` K03 (Act 7), `2c647` K14 (Review 3), `a46e5` K09, `791b3` (Review 7,
hard-before any *unattended scheduled* Hex claim; manual fixture proof
exempt); soft `a80a9` C04 / `79cd1` (Act 12, GridCore waypoints only) /
`40b08` A03 (packaged reader only) / `60bc8` Review 12. Successors: `15a98`
F07/C08 (Plan 4, soft), `05a9a` F08/C10 (Plan 5, hard only if the operator
includes this slice in the checkpoint release), `a7e78` AV-04 (Act 20, soft).
Explicit no-edge: `94e2c` (Act 16 adjacency), `dff49`/`f1185` (independent
closeout chains), `55528` AV-03 (real NFC transport; this slice waits on
it, not vice versa). Cross-board evidence-only: `98110` C01 + `7e8b4` C02 via
`ec4f6` — `119a9` must not invent a second catalogue/installer. Shipped in
this round (handover `docs/handovers/119A9_LOCAL_FIRST_LIBRARY_2026-12-13.md`;
commits `3c87b519` S1, `d3eb020e` S2, `918dbac6` S3, `f377a089` S4, S5+S6):
one shared fixture + settings-resolved watcher path; profile-scoped
reference catalogue with feed/waypoint projections and two-profile
isolation test; tap→catalogue join with one Spool receipt per
first-accepted tap and durable handshake revocations/consumed nonces;
strip-private-front-matter-before-compile plus the offline slice proof
`backend/tests/test_local_first_slice.py`; intercepted-fixture Playwright
spec for the four plan routes. Gates 3–4 plainly not qualified (global
`qualified: False` unchanged); deferred: live qualification, Hex enrolment,
real NFC hardware, GridCore waypoints/nearby search, durable waypoint
store, packaged offline reader. Operator decisions recorded: Q1 min. —
record-edges-only + semantic reclassification taken (physical move to
Review after `2c647` remains the rejected option B); Q2 reference_catalogue
is projection owner; Q3 references routes only (file-FTS
`/api/library/search` left unscoped); Q4 repo-canonical fixture, operator
installs the live Shared copy; Q5 Wizard fixture pilot kept, fixed to
strip-before-compile; Q6 accepted-only Spool taps; Q7 intercepted Playwright
sufficient, live desktop pass still owed; Q8 broken root
`tests/test_library_index.py` converted to skip-with-rationale. No board
rows were moved by this amendment; the edges above are the record the board
takes, and the handover edge list is \u2261 this amendment.
Amendment 2026-12-13 (`a05d6` K08/C10 second pass, docs-only): **no rows
moved** (edges-only precedent). `a05d6` keeps its physical Act-2 slot.
Edges (operator creates; confirm live columns first): hard-for-wording
`40b08` A03 (Review) → `a05d6` and soft→hard `22c21` A02 → `a05d6`, both
satisfied-by-code on `main` at `314e1dfe` (A02 execution contract + A03
reading-pack/data-preserving removal shipped 2026-12-13; offline guide
already updated) — `40b08` live column to be confirmed by the operator
before the edge is created. Original hard predecessors `ec4f6` K03,
`6579c` K07, `6efca` K04 and physical predecessor `ae2f0` K05 remain
satisfied-by-code; board disposition owed: `6579c` K07 leaving Review when
K08 closes. Followers: `a46e5` K09 After `a05d6` (recorded, satisfied);
`233d0` reference audit After `a05d6` (recorded, satisfied); soft consumers
`15a98` F07 and `05a9a` F08; `f1185` C08 reads the handover. Explicit
non-edges: `55528` AV-03 / `a7e78` AV-04 (live pilot / Linux adapter stay
deferred — K08 never claims qualified live sync), `791b3` (binds only
unattended-scheduling claims; none made), `9a836` N01 and the Act 3+ queue
(physical adjacency is queue truth, not dependency). Evidence (handover
`docs/handovers/K08_SETUP_RECOVERY_QUICKSTARTS_2026-12-11.md` second-pass
addendum, commit `75b8d1f8`): removal split depot-supported / host-provided
501 in `RECOVERY.md` + canonical index, Feeds-label fixes, drift test
extended (16 passed). Operator decisions D1–D6 recorded as
recommendations taken in-round (docs-only closure on this evidence;
claim ceiling as shipped truth; `UserSetupSurface.vue:13` string left to
F07 `15a98`; edges-only board placement; clone + `scripts/setup.sh`
reaffirmed; no catalogue promotion/A04 seeding landed before act — S0
re-derived counts from the JSON). No board rows were moved by this
amendment; the edges above are the record the board takes, and the handover
edge list is ≡ this amendment.

Amendment 2026-12-13 (`f919b` b229c third re-verification at `1508c8a`):
**no rows moved** (edges-only precedent). At rollback
`1508c8a647dad5b7cace280f72d61d1c7dd8c54f` (pinned revision, clean tree,
one worktree, pull up to date) the 11 archived branches are again
re-inventoried (handover addendum 2026-12-13 in
`docs/handovers/B229C_MERGE_11_BRANCHES_2026-12-11.md`) and again
classify **0 MERGE / 5 SKIP / 6 INVESTIGATE** — train0 tip tree remains
byte-identical to squash `e1811ed`; the five non-train0 INVESTIGATE
branches hold 0 changed blobs outside main history and merge-tree vs
HEAD is conflicts-only; `reading`'s 5 out-of-index blobs are the
pre-train0 versions superseded inside the train0 tip. Edges unchanged
from the 2026-12-11 amendment: `f919b` **After `1506c7d`** (hard,
satisfied-by-evidence), **After `791b3`** (disposition-only),
**After `63899`** (substantive Phase 5 closeout only — `b7a3f51` on
`main`, but still no `63899.json` marker and the `63899 ↔ f919b`
cycle at line 389 must be broken by the board operator, not by this
repo). Followers After `f919b` (disposition-only, unchanged): `9a836`,
`a10c2`, `15754` (soft, via `9a836`), `a46e5` K09. Explicit no-edge
unchanged: `b1ecd` Phase 4 / Mint hardware, `202a4`, `98110`/`7e8b4`/
`94e2c`/`b8c39`. **f919b is not closed** by this pass: the marker stays
`blocked` pending operator decision D1 (accept the squash history as
delivered, or name specific newer hunks to cherry-pick) and D2 (break
the `63899 ↔ f919b` cycle / create `63899.json`). Suites at `1508c8a`:
pytest 5 failed/2485 passed (4 named pre-existing + host-corpus
`test_knowledge_lint`), ruff 80, vitest 112 files/526 passed, build
exit 0, home-path OK. No merges executed, nothing pushed, no
branches/tags deleted, no board rows moved; this amendment and the
handover addendum are the record the board takes.

Amendment 2026-12-13 (N01 verification-and-residuals pass): `9a836` N01
re-verified at pinned `03ccf854…` — the 11–12 December closeout stands
(settings resolvers, five named scripts via `scripts/vault_roots.py`,
settings-derived discovery, legacy-navigation guards, disposable-root
suites all in-tree). Closed residuals: CP1 `e016749b` binds the last two
display-only `~/Public/global-knowledge` prose literals
(`KnowledgeIndex.vue` lede, `LocalWikiReader.vue` diff-modal baseline)
to `vaultPaths.effective.public` and corrects the `README.md` topology
lines to the configured roots (defaults `~/Documents/Vault`,
`~/Documents/Shared`, `~/Public`); CP2 `e5c75394` derives
`canon_roots()` solely from `settings.public_vault_root` (+ explicit
`UDOS_CANON_ROOT`), removing the hard-coded default literal, pinned by a
disposable-custom-public refusal test. Evidence: focused backend set
40 passed, seed-vault digests match, home-path OK, frontend suite
112 files / 528 passed, `vue-tsc` unchanged (6 pre-existing
`src/assistant-ui` errors). The CI-wired `e2e/vault-n01.spec.ts` is
locally blocked by a pre-existing missing-`react` environment fault
(concurrent session's uncommitted `@assistant-ui` dependency fix,
preserved untouched in `stash@{0}`); reproduced at the pinned revision,
not an N01 regression — re-run once that dependency lands. Edges
unchanged: `9a836` stays **After `f919b`** (hard, satisfied-by-code);
no edge `ae2f0` → `9a836`; `7e8b4` parallel, not a successor; successors
remain the Wave 2 chain `9a836 → e3da7 → d903f → 13473 → efaca → dff49`
(operator to confirm those IDs still name cards before creating
edges); soft-After candidates `fb070`, `90aa6`, `a7e78` unchanged. No
board rows were moved by this amendment; the edges above are the record
the board takes. Handover:
`docs/handovers/9A836_N01_VAULT_REMAP_VERIFICATION_2026-12-13.md`.

Amendment 2026-12-14 (N07 `dff49` source review/publication closeout):
**no rows moved** (edges-only precedent). `dff49` N07 stays at its Act-17
physical row; semantic class **Wave-2 tail / convergence input to `f1185`**.
Edges recorded (board operator creates; confirm live full IDs/columns for
`e3da7`/`d903f`/`13473`/`efaca`, `6d43c`, `dff49`, `f1185` first — D2):
`dff49` **After `efaca`** (hard for closure; transitively After
`9a836`/`e3da7`/`d903f`/`13473`, all satisfied-by-code); soft-After `6d43c`
N06 (shipped 2026-12-13, board flip owed — N07 does not work-block on the
flip; no direct `a80a9` C04 edge); **new proposed hard edge** `f1185`
**After `dff49`** (hard-for-closure; in addition to its existing After
`6d43c` + `2a4bc` — `f1185` may start planning but must not close until
N07's remote-SHA/CI record exists; Round 3/4 claims additionally wait on
`55528`/`a7e78`); `55528`/`a7e78`/`7e8b4`/`ec4f6`/`98110` hard only for
live/canon claims (none claimed); `38478`/`5bf4a`/`c843c` unchanged
Done/Reference After `f1185`; explicit non-edges `15a98`, `05a9a` (owns
branch protection — recorded absent, 404/`[]`), and Act 1–16 physical
adjacency. Evidence at pinned `77a675ce…`: governance/path checks and
`validate_all.sh` exit 0; split backend 2491 passed / 5 failed (N06's
named pre-existing local set; CI run `49123192526` green at the same SHA),
`ucode_plus` 10 passed; `vue-tsc` exit 0 (snapshot known-red superseded);
Vitest 113/532; build exit 0; `audit:actions` 1339/0; Chromium 20/20.
S1 inventory vs K07: all checkouts `main`-only; HomeNook local/remote
drift + dirty tree (owner session, classify only); Groovebox detached
worktree exception stands; GK recovery tags present local+remote, proposal
`1b19557` ancestor of tag tip `5ef7c6b`, not merged to `main` (K07 "no
common ancestor" corrected: merge-base `c69c46c`). **Deviation:** this
round forbids pushing — CP2 is committed locally on `main` only, remote
`main` remains at the pinned SHA, and the push + remote-SHA/CI receipt is
owed outside the round; `dff49` board closure waits on that receipt.
`qualified: False` unchanged; Rounds 3–4 stay open-owned by
`55528`/`a7e78`. Handover:
`docs/handovers/N07_SOURCE_PUBLICATION_CLOSEOUT_2026-12-14.md`.

Amendment 2026-12-14 (`38478` consolidation umbrella re-verification):
bounded verification only — the 2026-12-12 closeout stands at pinned
`9c96ab71…` (clean `main`, one worktree). S1: every C01–C08 SHA
confirmed present in-checkout (`55e7da7`, `144e1fa`, `561e127`,
`110743f`, `0ea555b`, `acb9065`, `a15cab9`, `eda480e6`); C02 proposal
archived as tag, not merged to GK `main`, no canon writes. S2:
`check_extension_register.py` and `validate_extension_manifests.py`
exit 0; `test_docs_mirror.py` + `test_extension_register.py` 28
passed; mirror roots uCore/uCode/uCodePlus only, write-back retired.
S3: documentation-guides, home-path policy and planning governance
all pass; `git diff --check` clean. Edges unchanged: `38478` **After
`98110` C01** (hard-evidence, cross-board), **After `7e8b4` C02**
(soft/satisfied-by-consumption), **After `2a4bc` C03** (hard-evidence
via `f1185`), **After `6d43c` N06** (hard, shipped), **After `f1185`
C08** (hard, final predecessor) — disposition **Done/Reference after
`f1185`**; no follower (`f1185` is the follower of `38478`'s work);
explicit non-edges as recorded 2026-12-12 (`ec4f6`, `ae2f0`, `2bff7`,
`55528`, `15a98`, `05a9a`, Act 7–16, `9a836` unaffected). The N07
amendment above proposes one new hard-for-closure edge `f1185` After
`dff49`; confirming its adoption is an operator decision and creates
no direct `38478`–`dff49` edge. S4: the local flow task store holds
no `38478` card, so live full IDs/labels/columns for `98110`,
`c68be`, `1a80a`, `2ecec`, `6d43c`, `f1185`, `dff49` must be
operator-confirmed before any edge creation or flip; evidence
condition for closing `38478` now as Done/Reference is met. No board
rows were moved by this amendment; the edges above are the record
the board takes. Handover:
`docs/handovers/CONSOLIDATION_38478_REVERIFICATION_2026-12-14.md`.
**Deviation:** this round forbids pushing — CP1 is committed locally
on `main` only; push and board actions are owed outside the round.
**Deviation:** this round forbids pushing — CP1 is committed locally
on `main` only; push and board actions are owed outside the round.

Amendment 2026-12-14 (`79cd1` GridCore canonical migration, bounded first
pass): pinned `a4f98472…` (clean `main`, one worktree). S0 audit: the
card's 2026-08-14 state is stale — `types/palette/index.ts` already gone,
buffer primitives already canonical, Vite aliases already present,
`@uCode3` absent (grep = 0); sibling uCode at `1cc4262f…` has no
`scaleBuffer`/`GRID_PRESETS`/`placeSeed`/stamp/quadrant/renderer-element
equivalents and its canonical `load-layer-map` is verified divergent
(ignores `cell.char`, no expanded pattern-63 mapping). This round is
forbidden from editing outside this repository, so plan S3/S4 (uCode
ports) stay owed cross-repo. Landed uCore-side only: CP1 dead
`grid-core/buffer.ts` deleted (`f872a6e0`); CP2–CP4 live modules
(`gridui-canvas`, `g0-renderer`, `glyph-atlas`, `mosaic-bitmap`,
`gridStamp` ex-`stamp`, `load-layer-map`, `render-seed`, `world-quadrant`
+ tests) relocated beside the surface under `surfaces/ucode/` (Phase-A
precedent), dead algebra exports deleted, `gridAlgebra.ts` keeps the used
`GRID_PRESETS`/`scaleBuffer`/editor dims, `grid-core/` deleted
(`0bf8b8ab`); CP5 `@udos/viewport-renderer` tsconfig path +
content-contract allowlist follows the relocated renderer + boundary-doc
correction (`80b60d8b`). `gridcore.css` kept in uCore (D4). Gates at HEAD:
vue-tsc 0, vitest 114 files / 551 tests, build 0, audit:actions 0,
home-path OK, content-contract 28 errors / 60 warnings unchanged vs
pinned baseline. **Deviation:** this round forbids pushing — CP1–CP6 are
committed locally on `main` only; push, browser/e2e verification (no
dev-server channel this round; element byte-identical, parity asserted
by construction not observed) and board flips are owed outside the round.
Edges: no rows moved. Already recorded — `c66c3` After `79cd1`
(hard-evidence), `60bc8` soft After `79cd1`, `119a9` soft (GridCore
waypoints), `233d0` soft/satisfied (cited premise already canonical).
New, for the operator to create after confirming live IDs/columns:
`4f52c` soft After `79cd1` iff recipe-layout work touches
`UCodeSurface.vue`; `b1ecd` soft After `79cd1`; `05a9a` hard only if the
migration joins the checkpoint release. Explicit no-edge: `55528`,
`94e2c`, `80696`; `f1185`/`dff49` are evidence consumers, never
predecessors. `79cd1` stays umbrella/reference until the uCode-side
ports (S3/S4) land; the bounded first pass above is the dispatchable Act
work. Handover: `docs/handovers/79CD1_GRIDCORE_CANONICAL_MIGRATION_2026-12-14.md`.

Amendment 2026-12-14 (C08 `f1185` consolidation closeout,
CI-evidence re-verification): **no rows moved** (edges-only
precedent). `f1185` stays at its Plan-1 physical row; semantic home
**Wave 3 — consolidation closeout**, terminal node of
`a80a9 C04 → c68be C05 → 1a80a C06 → 6d43c N06 → f1185 C08`
(+ `a80a9 → 2ecec C07 → 6d43c`). Bounded re-verification at pinned
`c3d49482…` (clean `main`, one worktree, remote `main` == pinned;
protection 404/`[]`, K07 gap owed to `05a9a`): S0/S1 every chain SHA
present (`55e7da7`, `144e1fa`, `561e127`, `110743f`, `0ea555b`,
`acb9065`, `a15cab9`, `eda480e6`); register/manifests/guides
checkers exit 0; `test_docs_mirror.py` + `test_extension_register.py`
28 passed; mirror roots uCore/uCode/uCodePlus only. S2:
`validate_all.sh`, planning governance, home-path policy (OK, no
path change) and backend-environment all exit 0; docs-nonregression
exits 0 at this revision (plan ll.43/67 "two findings" superseded for
current-state purposes by the sprint-plan dated addendum, history
untouched). Pinned `c3d49482…` CI run `49185443617` green (all
three jobs); frontend/full-backend not re-run locally (no such
file touched). Edges recorded (board operator creates after
confirming live full IDs/labels/columns): `f1185` **After `6d43c`**
(hard, final predecessor) and **After `2a4bc`** (hard, direct);
transitively After `a80a9`/`98110`/`7e8b4` — all
satisfied-by-evidence on `main`, board flips owed. **Hard-for-closure
edge adopted (D2, proposed 2026-12-14 N07 amendment): `f1185` After
`dff49`** — evidence-satisfied: CP2 `9c96ab71…` is on remote `main`,
CI run `49173549293` green (all three jobs); operator confirms
adoption before creating the edge. Followers/non-edges: `55528`
AV-03 (hard only if Final-Qualification Round 3 claimed — not
claimed; Round 1 only, `qualified: False` intact), `15a98`
F07/C08 (different card sharing the "C08" label — explicit
non-edge), `05a9a` F08/C10 (branch protection/release; non-edge).
Downstream closures After `f1185` unchanged: `38478`, `5bf4a`,
`c843c` Done/Reference after `f1185` (operator flips; repo records
only); `f1185` predecessor of nothing in the Act/Review lists.
S3 not fired (no in-scope drift). Deferred unchanged: live
Google/Apple/WordPress rounds (`55528`/`a7e78`/`98110`), Linux
adapters, remote Drone + profile auth (K09/K14), GK
content/edition approval + 518-path provenance, SnackMachine/uCode2
runtime qualification, branch protection → `05a9a`, catalogue
promotions. Handover:
`docs/handovers/C08_CONSOLIDATION_CLOSEOUT_2026-12-14.md`.
**Deviation:** this round forbids pushing — CP1 is committed
locally on `main` only; the push + per-SHA CI receipt and all

Amendment 2026-12-14 (F08/C10 `05a9a` qualification, bounded pass at
pinned `8e0a8216…`, clean `main`, one worktree): **no rows moved**
(edges-only precedent). `05a9a` stays at its Plan-lane physical row;
semantically it is the **terminal gate of the Slice-1 foundation
checkpoint** — F08 is the last Slice-1 row, Slice 2 starts after
Slice 1 contracts stabilise, and the roadmap's "Slice 1 remains short
of release certification" holds precisely because F08 was open.
Physical placement reads as "first executed"; for a terminal gate
that is false ordering, corrected semantically by edges, not by
moving the row. Evidence read this round: `79cd1` GridCore migration
shipped (`0bf8b8ab`), `f1185` C08 closeout re-verified, `15a98`
F07/C08 continuation shipped — all three are the hard-After closure
inputs below. Bounded re-qualification: Dec-08 feedback on `d48763f`
dispositioned (inherited-red; `557ee29` fix verified operative — pin
`154a9c1…` carries `help`/`teletext.open` `HostCommand` variants,
`conftest.py:32-36` isolates vault env, tasker tests green); the
three Dec-08 tests + tasker pass (6) under leaked CI env; governance /
smoke / seed / packaging / vue-tsc / build / 551 frontend tests /
action audit (1332 controls, 0 missing) / path policy / credential
scan exit 0; remote CI at the pinned SHA green (49204511029). CP2
(`df325294`) regenerated `UI_ACTION_INVENTORY.tsv` alone; CP3 is this
evidence. Local backend 2538 passed / 5 failed / 3 skipped — the five
classified non-CI remainders (companion-HEAD `ucode-terminal` skew vs
pin, two out-of-repo global-knowledge drifts, snackbar `homenook`
allowlist, env-sensitive docker test) are recorded with owners in
the handover. Edges (operator to create after confirming live
IDs/columns): **hard-After for closure** `79cd1`, `f1185`, `15a98`;
**soft-After** `ae2f0` (K05/C09 evidence input). Explicit no-edge:
`55528` AV-03, `94e2c` Cronova cutover (stale "act 2026-12-08" —
re-date separately), `80696`, adaptive routing/Hivemind, `b8c39`,
Act 1–5 feature cards (`7e8b4`, `a80a9`, `ec4f6`, `2bff7`, `4f52c`) —
F08 qualifies the foundation checkpoint scope, not the whole board;
each Act card's own handover evidence is input, not prerequisite.
`05a9a` precedes any release claim and the versioned-artifact /
clean-install follow-ons; AV-03 live-device qualification and Linux
(AV-04) remain after, as recorded remainder. Deferred unchanged:
live empty-Workflow + actual Terminal proof (operator machine),
versioned artifact + clean-install smoke, Linux qualification,
branch protection (K07 gap → `05a9a`), Playwright e2e evidence.
Handover: `docs/handovers/F08_QUALIFICATION_2026-12-14.md`.
**Deviation:** this round forbids pushing — CP2/CP3 are committed
locally on `main` only; the push + per-SHA CI receipt, all board
edges/flips, and the `05a9a` row disposition are owed outside the
round.

board edges/flips are owed outside the round.

Amendment 2026-12-16 (K03/C13 `ec4f6` bounded pass at pinned
`f9cf2fcb…`, clean `main`, one worktree): **no rows moved**
(edges-only precedent). `ec4f6` stays physically at its Act slot
only as a bounded verification lane; semantically it is Wave 5 and
**hard-evidence After `98110` + `7e8b4` (+ `fdf6b`, satisfied-by-
code)** for closure — unchanged from the edge recorded above; if
the operator prefers physical truth, move it after the `7e8b4`
disposition and `98110` evidence land. Bounded pass executed:
GK re-verified unchanged at `7296d7e…` (no common ancestor, 518
local-only unapproved, three held specs stand); shipped edition
contract re-proved (93 passed, named `98110` feed skip); release
manifests now require modern/teletext reader parity; `#keyword` ->
`interest:<slug>` bridge added; `global_knowledge_root()` now
consumes a verified `active.json` (env still wins, fail closed
otherwise). Deferred unchanged: real payloads/compiler (`98110`),
feed re-import, GK selective import + held-spec revision, live
`allow_canon` install, signing, browser overlay walkthrough.
Handover: `docs/handovers/K03_EDITION_CONTRACT_2026-12-16.md`.
**Deviation:** this round forbids pushing — checkpoints are
committed locally on `main` only; board edges/flips and live
`98110` confirmation are owed outside the round. No K1-K5 gate,
`7e8b4`, `98110`, or `ec4f6` closure is claimed.
