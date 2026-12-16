# K03 / C13 · Wizard review/submission and Global Knowledge editions (`ec4f6`)

Bounded in-repo pass at pinned `f9cf2fcba9900604b87e818297fab0081e6a7cec`
(clean `main`, one worktree). Implements the plan-mode bounded pass:
**verification + two small contract tightenings** (release reader
parity, interest-slug bridge) **+ one consumer** (`active.json`
resolution) **+ records**. No live canon write, no GK edit, no
compiler, no payloads. Claims **no** closure for the K1–K5 gate,
`7e8b4`, `98110`, or `ec4f6`; board flips stay with the operator.

## Operator decisions (recorded default, not taken silently)

No operator reply is on record this round; defaults below are the
bounded-pass choices, each a board decision to confirm or reverse:

| # | Decision | Default taken |
| --- | --- | --- |
| D-K03-1 | Tracking evidence vs Wizard approval to close C02 | **Deferred.** No closure claim; Wizard approval + 518-path provenance open. |
| D-K03-2 | Approve `active.json` consumer (S5); fail closed vs fall back | **Approved bounded:** env wins; verify via `status()`; **fail closed** on unverified pointer. Own checkpoint, separately revertible. |
| D-K03-3 | Require `readers` parity on release manifests (S3) | **Approved.** Fixture churn measured bounded; candidate lane unchanged. |
| D-K03-4 | Interest-slug derivation + owner (S4) | **Approved:** naming authority `editions.py`; K01 cleaning reused read-only. |
| D-K03-5 | Live `98110` compiler/datasets/feed state | **Unconfirmed** ⇒ bounded pass only; feed skips stay skips. |
| D-K03-6 | Owner for three held GK specs; proposal fate | **Deferred** (GK/Wizard-owned; no GK edit here). |
| D-K03-7 | Edges-only vs physical move; live IDs/columns | **Edges only** (precedent); no row moved. |
| D-K03-8 | Release licence allow-list | **Confirmed unchanged:** `CC0-1.0`, `public-domain`, `CC-BY-4.0`; widening stays operator decision. |

## S1 — live read-only GK re-verification (2026-12-16T03:55:20Z)

Method: read-only git in `~/Code/global-knowledge` (`status`,
`rev-parse`, `worktree list`, `merge-base`, `tag -l`, `shasum`,
`wc -c`) + `gh api` parity. No fetch/push/pull/merge/reset/delete;
no GK edit; `~/Public/global-knowledge` stat-checked only (no
`active.json` present).

- `main` = `7296d7ea4efab8647274ff6f42ae55738e52a757`, clean, one
  worktree; remote identical (`fredporter/global-knowledge`, not
  archived/fork, `pushedAt 2026-12-15T07:40:51Z`). **Unchanged**
  since the 16 Dec C02 pass — no drift past `7296d7e…`.
- Proposal `1b19557a4b9d0e5d3818b68c0b618ba6fe79fa3b` →
  `5ef7c6b09bae522000424a12457ae42ae50e1e7a` still unmerged; merge
  base with `main` still `c69c46c5491cddf186b8fe4519fdfe447bee4568`;
  no common ancestor with the local line (`merge-base` exits 1).
- Hashes re-confirmed: `EDITION_PLAN.md` 2130 B
  `cdacb8e793101a58781585d73d6619cfad2c877bd657d2fc31e9074e3489017d`;
  `standards/COMMUNICATIONS-LOOP-SPEC.md` 3583 B
  `15551b2aa27c99135df5800c10eb907b15e4da3e66c666223764cb8a013465f8`;
  `standards/GRIDCORE-LATTICE-SPEC.md` 6100 B
  `54a66cdf5b1b210ced32bb9df5d2c309f018f91d4a7d710daa9e361511390e6c`.
  Identical to the 16 Dec C02 values. `VERSION` present (1
  upstream-only path stands). **No corpus files approved**; holds
  on `CONTAINER-STANDARDS`, `KNOWLEDGE_LAYERING_AND_CONTRIBUTION_SPEC`,
  `SOVEREIGN_HOST_REFERENCE` stand. Zero GK/Public writes.

## S2 — shipped contract re-proved (run-only)

## S3 — reader parity required for release manifests (CP2)

`readers` was optional, so a release manifest could omit teletext
entirely. `validate_manifest(..., release=True)` now refuses a
manifest with no `readers` field by field path (`readers:`), while
`release=False` still accepts one without readers. Fixture churn
measured bounded: `_manifest` helpers in `test_editions_manifest.py`,
`test_editions_install.py`, `test_editions_k5_rehearsal.py`, and
`test_distribution_profiles.py` now declare both readers over their
mapping topics (teletext 200/300/400, colours 2/3/6).

## S4 — interest-slug bridge (CP3)

`interest_edition_for_keyword(keyword)` in `editions.py` derives
`interest:<slug>` from a validated K01 `#keyword` (`#garden` →
`interest:garden`), reusing the K01 tag rule read-only and
normalising case/underscore (`#Night_Sky` → `interest:night-sky`).
Empty, non-`#`, illegal, base-edition colliding (`#core`), and
slug-colliding (`#a-b` vs `#a_b`) inputs are refused by field path.
No manifest or payload is generated.

## S5 — `active.json` consumer (CP4)

`global_knowledge_root()` previously resolved env-or-default only,
so an activated edition never switched the reader. When
`UKNOWLEDGE_GLOBAL_ROOT` is unset and the default root carries an
`active.json`, it now verifies through `editions.status()` first:
verified → default root (the activated tree); unverified/tampered/
malformed pointer → **fail closed** (`EditionVerificationFailed`,
named field path); no pointer → default root. Env keeps winning.
Lazy import avoids the `config` → `editions` cycle (`editions.py`
imports `is_within` from `config.py`). The real
`~/Public/global-knowledge` has no `active.json`, so production
resolution is unchanged until an operator activates there.

## Deferred (unchanged, with owners)

Real Core/Essential/Reference/Complete/interest payloads and the
compiler/datasets manifest (`98110`); feed re-import (skips stay);
selective import of the 518 paths and revision of the three held
specs (GK/Wizard-owned); any live `allow_canon` install onto the
real Public baseline; Setup editions surface; delta packages, index
rebuilds, storage-budget admission; signing/trust root (digest-only);
cloud transport; wiring the `curate_canon` apply leg; auto-feeding
accepted submissions into a candidate; three-layer *browser* overlay
walkthrough; case-sensitive-volume run. Teletext constants still
exist twice (Python `editions.py`, TS catalogue) — widening either
requires a reader change first.

## Checkpoints

CP1 = S1+S2 records. CP2 = S3. CP3 = S4. CP4 = S5. CP5 = S6
supersession notes + final checks. No row moved; no closure claimed.


`.venv/bin/python -m pytest tests/knowledge/
tests/test_knowledge_overlay.py tests/test_corpus_reconciliation.py
tests/test_interest_profile.py -q` → **93 passed, 1 skipped**.
K5 file alone (`-rs`) → 4 passed, 1 skipped: `feed re-import
evidence owed by 98110 C01 (uCorePub codec absent)` (line 316) —
explicit named skip, never a silent pass. Already shipped (not
rebuilt): editions validator + atomic installer; Wizard
submission/review (`accepted` + not-stale ⇒ eligible, never canon);
editions API behind `manage_knowledge_canon`.
