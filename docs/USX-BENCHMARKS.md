---
title: USX benchmarks
tags: [usx, benchmarks, wizard, late-shift]
personal: false
status: canonical
date: 2026-12-24
---

# USX benchmarks

Canonical measurements for the [USX standardisation
plan](USX-STANDARDISATION-PLAN.md). Working queue:
`~/Code/cronova/wizard/USX-BENCHMARKS.md` (Wizard #9).

## Rules

- **Append-only.** Rows are never edited or deleted. A correction is a
  new row that names the row it corrects. History is the evidence.
- **No improvement without before/after.** A claim of improvement needs
  a measured before figure and a measured after figure for the same
  surface, same method, recorded as a delta row. "Looks cleaner" is not
  a benchmark.
- **Unmeasured is never zero.** A surface or metric not measured is
  recorded `unmeasured`. Zero means measured and found none.
- Every row names its date, host, repo HEAD (or surface version), and
  method (gate command / measurement script), so it can be re-run.
- Layout metrics (plan §8) are part of every surface measurement from
  2026-12-24 onward: **width alignment delta** (rendered content width
  minus shell-class token width, px), **padding variance** (outer
  padding deviation from the shared token across sibling surfaces, px),
  **nested scroll count** (scrollable regions beyond the single scroll
  container; named exceptions listed separately, not hidden in the
  count). Baseline values for these three are `unmeasured` until the
  first standardisation batch measures them — they are not zero.

## Baseline — 2026-12-24, MarkSmith HEAD `87c6d0b2`

Gate: `skills/usx-recipe/scripts/audit_gate.py`, full tree, report-only.
Raw = all gate hits. Legit = hits in legitimate homes (token definitions
and named exceptions). Adjusted = raw − legit. Excl. FP = adjusted with
false positives removed.

### MarkSmith total

| Scope | Raw | Legit | Adjusted | Excl. FP |
|---|---:|---:|---:|---:|
| MarkSmith total | 480 | 155 | 325 | 323 |

Recorded sub-counts at baseline (pair as recorded 2026-12-24; the first
re-measure of each must state its definition before any delta is claimed
against it):

| Sub-count | Recorded pair |
|---|---|
| style | 7 / 31 |
| checkbox / pill | 23 / 66 |

### Top surfaces (adjusted debt)

| Surface | Adjusted |
|---|---:|
| google (GoogleStudioSurface) | 80 |
| documentation (LocalWikiReader) | 74 |
| dispatch (DispatchStoryView) | 39 |
| browserui | 23 |
| snackbar | 16 |
| workflow | 12 |
| system | 2 |
| feedmachine | 0 |
| dashboard | 0 |

Recipes (36) and the shell/toolbar surface (0) are in the plan's
component order; molecules and organisms were not separately measured at
baseline (`unmeasured`, not zero). feedmachine 0 and dashboard 0 are
measured zeros.

### Family / other surfaces

| Surface | Figure |
|---|---:|
| PublishSmith | 9 |
| wp-operations | 21 |
| Sonic (SonicScrewdriver) | 34 |
| Public webhost (Dell `~/Public/`) | 130 raw / 113 adjusted |
| Groovebox | 220 |
| HomeNook | 185 |

### Geometry baseline (Wizard USX Layout round 2, 2026-12-24)

16 routes × 360 / 768 / 1200:

- **360px: shell/toolbar overflow on 11 routes.** 768 and 1200 clean.
- Feeds: toggle covers the Apply button (clipping-aware overlap checks
  alone would miss it — the button is covered, not clipped).
- TopRow: description clipped, no title.
- Double focus: library and system.
- Layout metrics (§8): width alignment delta `unmeasured`, padding
  variance `unmeasured`, nested scroll count `unmeasured` at baseline.

### Dry-run entry — Preferences / system surface (2026-12-24)

Dry run of the standardisation contract against the Preferences/system
surface, code-only:

- Baseline row already recorded above: **system adjusted 2**.
- The UI lane for this surface was dirty at dry-run time (concurrent
  Preferences lane), so no surface work was done and nothing was staged
  from that lane.
- **Geometry deferred** until the Preferences lane lands: no 360/768/1200
  screenshots, no layout metrics, no Light/Dark rendered check.
- **No claim.** This entry records that the contract was walked through
  (preflight, baseline row, present/absent intent, delta format) and
  where it stopped. It is not a standardisation result and the system
  figure remains 2 until a real batch re-measures it.

## Delta table format

Every standardisation batch appends one row per surface measured:

| Date | Surface | HEAD / version | Metric | Before | After | Delta | Method | Evidence |
|---|---|---|---|---:|---:|---:|---|---|
| YYYY-MM-DD | name | sha | adjusted gate debt | n | n | −n | gate command | report + screenshots + script + JSON paths |

Rules for delta rows:

- One metric per row. Gate debt, geometry findings, width alignment
  delta, padding variance and nested scroll count are separate rows.
- Before must be a figure already in this file (baseline or a prior
  delta row) or measured at batch start and recorded in the same batch.
- Evidence paths point at retained artefacts: batch report, 360/768/1200
  screenshots (Light and Dark), measurement script and its JSON output.
- A surface that could not be measured gets a row with `unmeasured` and
  the blocker named — never a silent gap, never a zero.
- Sync debt (host offline / dirty tree) is noted in the batch report and
  morning summary; it does not change the figures.

## Append log

| Date | Entry |
|---|---|
| 2026-12-24 | Baseline recorded at MarkSmith HEAD `87c6d0b2` (above), incl. geometry baseline and Preferences/system dry-run entry. Layout metrics unmeasured at baseline. |
