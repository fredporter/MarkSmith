---
title: USX standardisation plan
tags: [usx, standardisation, wizard, late-shift]
personal: false
status: canonical
date: 2026-12-24
---

# USX standardisation plan

Canonical plan, approved by Fred 2026-12-24. This document is the single
source of truth for bringing every MarkSmith-family surface onto USX.
Measurements live in [USX-BENCHMARKS.md](USX-BENCHMARKS.md); the overnight
execution contract is summarised in §9 and rostered as Wizard #9 in
`~/Code/cronova/wizard/ROSTER.md`. Related: [USX-GATE.md](USX-GATE.md),
[THEME-PACKS-AND-ACCOUNTS.md](THEME-PACKS-AND-ACCOUNTS.md).

Rule of the house, unchanged: USX Recipe as designed — recipe components
only, no inline styling, no made-up per-surface styles, semantic tokens
only. A surface is standardised when the gate is clean (or every remaining
hit is a named, allowlisted exception), the rendered geometry is verified
at 360 / 768 / 1200, and the benchmark delta is recorded. Nothing else
counts as done.

## 1. Foundation: the 4-stack

USX standardisation sits on Fred's 4-stack (the Web Profits Academy
4-layer stack, run with Muse instead of Claude):

| Layer | Here |
|---|---|
| Terminal | Dell-Mint (Linux host) + iMac (Apple host), Muse Code on both; MacBook syncs when it returns |
| Memory | Binders / Vault, `MEMORY.md`, this plan and the benchmarks file — one home per fact, sync never duplicate |
| Connectivity | Connectors, MarkSmith MCP, SnackMachine bridge, CogSend — the lanes that let a batch reach the surface it audits |
| Skills | The canonical USX skill set (§7), Setup Stories, late-shift / Wizard batches |

Formalising the ordering matters for this plan: a standardisation batch is
a gated skill chain over scoped memory (plan + benchmarks + queue) reached
through connectivity, run from the terminal layer. Foundation skills and
preflight come before surface work inside every batch (§9), not after.

## 2. Theme: USX is the only actual Theme

- **Theme = USX only.** It is the one actual theme. Colours, radii,
  spacing, typography and every other style token always come from USX.
  No other pack may override them; `theme-packs.css` carries no
  colour/style rules.
- Preferences offers exactly one Theme option: USX (default).
  Persistence: `themePack: "usx"`; setup answers `theme_pack: "usx"`.
- Any future theme is a new decision by Fred, not a pack quietly growing
  style rules. Until then, a non-USX colour or style anywhere is debt.

## 3. Terminally is verbiage-only

Kingdom, Hitchhiker's Guide, Stranger Things, Lonely Planet and NetHack
live in the single **Terminally** pack as **verbiage variants only**:
wording, names and labels. Selecting one never changes colours, fonts,
radii or any style token.

- Verbiage pack options: Standard / Storytelling / Plain language /
  Technical, plus the Terminally group above.
- Legacy saved values migrate (`themePack: "kingdom"` →
  `themePack: "usx"` + `verbiagePack: "terminally-kingdom"`;
  `terminologyPack` → `verbiagePack`). "Verbage" / "Terminology pack" are
  retired names; the aligned term is **Verbiage pack**.
- Standardisation batches must not reintroduce style variance under a
  verbiage name. If a variant needs a visual difference, it is a USX
  token/component proposal, approval-gated like everything else.

## 4. Fonts

Exactly three fonts, applied via USX font tokens only:

| Role | Default | Selector options |
|---|---|---|
| Interface | Inter | Inter / Merriweather / JetBrains Mono |
| Reading | Merriweather | Inter / Merriweather / JetBrains Mono |
| Code / terminal | JetBrains Mono | JetBrains Mono; Prose code may also use Press Start 2P or Bedstead |

Gridcore faces are Press Start 2P (terminal) and Bedstead (teletext).
Display rule: [USX-DISPLAY-RULE.md](USX-DISPLAY-RULE.md). Font size
across viewports is standardised; user settings keep font and icon
plus/minus.

Legacy font ids migrate: system/sans → inter, serif → merriweather,
mono → jetbrains-mono. A literal `font-family` or a literal font size
on a surface is gate debt (see benchmarks: the literal-font-size rule
is the second-largest debt class).

## 5. Colour scheme: Light / Dark / System

- Colour scheme is **Light, Dark or System**; default System, following
  `prefers-color-scheme` live. Legacy `auto` migrates to `system`.
- Both schemes are first-class: every standardised surface is verified
  rendered in Light and Dark (System resolves to one of them; it is not a
  third palette). A surface verified in only one scheme is half-verified
  and the benchmark row says so.
- Scheme variance comes from token values only — no per-surface
  dark-mode overrides, no literal hex that only works in one scheme.

## 6. Tokens: `@udos/usx-tokens`

- The token package is `@udos/usx-tokens` (`packages/usx-tokens/` in
  MarkSmith): colour, component, spacing, touch and typography tokens,
  plus the dark theme. Surfaces consume semantic `--usx-*` tokens; they
  never spell token values.
- Token-definition files are the one legitimate home for literal values.
  The gate allowlists them by name (§8) instead of counting them as debt
  — that distinction is the raw → legit → adjusted arithmetic in the
  benchmarks.
- Where a consumer cannot resolve CSS custom properties (Mermaid theme
  objects, exported SVG palettes in `.ts`), the literal values are named
  token mirrors: commented as mirrors of specific tokens, allowlisted by
  name, and re-checked when tokens change. Silent drift is the failure
  mode being designed out.
- New visual values enter as tokens first, then components consume them.
  A surface inventing a value locally is debt even if it looks right.

## 7. Skills: one canonical set

One canonical USX skill set, in MarkSmith `skills/`:

- `usx-recipe` — the recipe and the audit gate
  (`skills/usx-recipe/scripts/audit_gate.py`). New reading pages:
  [USX-PROSE-SURFACE.md](USX-PROSE-SURFACE.md).
- `usx-typography-audit` — typography/token audit and the display rule.
- `ui-surface-markup-audit` — markup-note accounting and rendered-surface
  verification, including the click-flow path.
- `gridcore-page` lives in uCode `skills/gridcore-page/SKILL.md` (moved 2 January 2027).

Mirrors: installed copies under `~/.config/muse/skills/` on each host
(Sonic `sonic host apply` installs, `sonic host check` proves presence +
activation), and the Agent Digital copies under
`~/workspace/custom-skills/` (snake_case dirs). Mirrors are never edited
in place and never a second source of truth: edit canonical, commit,
pull, re-apply. Skill dirs are kebab-case with `name` + `description`
frontmatter; `muse skills validate` must pass. uCode and wp-operations
keep their own skills; they consume this set, they do not fork it.

## 8. Layout standard: column structure, not content size

Fred, 2026-12-24 (addendum). Widths and layouts are based on **column
structure, not content size**:

- Every page/surface declares a column-structure layout class —
  **1-col, 2-col, 3-col or 4-col shell** — with min/max width tokens per
  class (e.g. `--usx-shell-1col-min/max` … `--usx-shell-4col-min/max`,
  exact token names settled when the tokens land; until then the class
  and its intended min/max are recorded in the batch report). A surface
  picks a class; it does not invent a width.
- **Sparse pages align with dense pages.** A page with little content
  uses the same shell class, outer padding and column alignment as its
  dense siblings. Content amount never shrinks, stretches or re-centres
  the shell. Empty space is honest; a narrow orphan page is a defect.
- **Shared outer padding** across all surfaces in a shell class, from
  tokens. Internal sizing and spacing likewise come from spacing tokens
  and the column grid — internal elements size to their column, not to
  their content, except named content-sized atoms (chips, pills, icon
  buttons) in the recipe.
- **Single scroll container.** One scroll region per surface (the shell
  content area). **No nested scroll** — no scrollable card inside a
  scrollable page, no double scrollbar — except named exceptions recorded
  in the batch report and the benchmarks (e.g. a code/log viewer, a
  canvas, a deliberately bounded list). An unnamed nested scroller is
  debt.
- Overflow is designed, not discovered: each shell class states its
  behaviour below its min width (columns stack in a stated order, toolbar
  groups wrap/collapse by recipe) — the 360px shell/toolbar overflow in
  the baseline is exactly the undesigned case.
- Nesting follows the column structure: nested regions align to the
  parent grid; a nested region does not introduce its own outer padding
  scale or width system.

Benchmarked per surface (see benchmarks file): width alignment delta
(rendered content width vs its shell-class token width, px), padding
variance (outer padding deviation from the shared token across sibling
surfaces, px), nested scroll count (scrollable regions beyond the single
container, named exceptions listed separately).

## 9. Component / surface order

Standardisation proceeds in this order. Figures are adjusted gate debt at
the 2026-12-24 baseline (benchmarks file); unnumbered entries were not
separately measured at baseline — unmeasured is never zero.

1. **Shell / toolbar** — surface debt 0, but geometry debt is real: 360px
   overflow on 11 shell routes. First because every other surface sits
   inside it; fixing the shell fixes the frame for all of them.
2. **Google** (GoogleStudioSurface) — 80.
3. **Documentation** (LocalWikiReader) — 74.
4. **Dispatch** (DispatchStoryView) — 39.
5. **Recipes** — 36. Includes deciding recipes/components status so the
   recipe layer itself is gate-clean.
6. **BrowserUI** — 23.
7. **Molecules** — unmeasured separately at baseline.
8. **SnackMachine** — 16 (surface figure; standalone app surfaces included
   as they are measured).
9. **Organisms** — unmeasured separately at baseline.
10. **Workflow** — 12.
11. **wp-operations** — outlier: standalone, manual-only, own skills;
    21. Standardised to USX tokens/recipe without pulling it into the
    MarkSmith/Snackbar runtime.
12. **Public webhost** (Dell `~/Public/`) — 113 adjusted of 130 raw.
    Already USX-styled once; the figure is the remaining measured debt,
    not a fresh start.
13. **Groovebox / HomeNook** — later. Baseline 220 / 185; they enter the
    queue after the MarkSmith core, by debt.

Within the order, the Wizard queue (benchmarks file in cronova) sequences
individual surfaces/tabs. Order changes are Fred's call, recorded here.

## 10. Gate enhancements

The audit gate (`skills/usx-recipe/scripts/audit_gate.py`) gets honest
before it gets strict. Required enhancements, in order:

1. **Emoji rule: implement it.** The docstring has claimed an
   emoji-button rule that does not exist. Implement the rule (measured
   exposure is tiny — ~1 true emoji line at baseline) rather than
   deleting the claim; icons come from the recipe, not emoji.
2. **Close the `.html` / `.ts` blind spots.** The gate scans
   `.vue/.css/.scss` only. Extend narrowly: a `style="` rule for `.ts`
   (catches generated inline styles, e.g. diagramHydrator's 9) and
   `.html` coverage for generated/static pages, with named allowlists
   for token mirrors (Mermaid/SVG palettes) instead of wholesale
   extension that buries real hits in allowlist noise.
3. **Per-rule summary.** Output ends with a per-rule and per-file summary
   (counts by rule, top files), so a run is readable without re-running.
4. **No 200-hit truncation.** Full output, always. A truncated report
   cannot support a before/after delta claim.
5. Allowlist token-definition hex by name, so adjusted debt is computed
   by the gate, not by hand in a report.

Strict mode stays strict on changed files in PRs; full-tree runs stay
report-only for legacy debt until a surface's turn in §9 lands.

## 11. Autonomous night-shift contract (summary)

Wizard #9 "USX Standardisation" runs under the late-shift authorisation.
Full contract in `~/Code/cronova/wizard/ROSTER.md`; queue and per-surface
benchmarks in `~/Code/cronova/wizard/USX-BENCHMARKS.md`. Summary:

- **One surface per batch.** A batch takes the next queue surface, does
  the preflight (plan, benchmarks, gate, skills), and stops at that
  surface's boundary.
- **Benchmark re-measure with delta.** Before and after figures for the
  surface, recorded as a delta row. No improvement claim without
  before/after; unmeasured is never recorded as zero.
- **Present/absent checklist** for every tab and sibling of the surface:
  each tab/sibling is checked present-and-verified or explicitly absent,
  so a batch cannot quietly skip a sibling.
- **Screenshots at 360 / 768 / 1200**, retained with the batch report,
  plus the measurement script and its JSON output — evidence, not claims.
  Light and Dark both (§5); layout metrics from §8 recorded alongside.
- **Blocked advances.** A blocked surface is recorded with its blocker
  and the batch moves to the next queue item; it does not stall the
  night or re-ask the same question.
- **Sync debt is carried honestly**: commits/pulls that could not land on
  a host (offline, dirty tree) are recorded as sync debt and landed when
  the host is clean/awake, never forced over a dirty lane.
- **Morning summary**: what ran, deltas, blockers, sync debt, next queue
  head — once, in the morning review, not overnight nagging.
- **Report-only approval gate** (§12) applies to every batch.

Benchmarks: [USX-BENCHMARKS.md](USX-BENCHMARKS.md) (canonical baseline
and delta format); working queue: `~/Code/cronova/wizard/USX-BENCHMARKS.md`.

## 12. Approval gate: report-only

- Wizard batches are **report-only**: they produce reports, measurements,
  screenshots and proposed changes. They do not merge or push code
  changes on their own.
- Fred's approval gate is unchanged: repository writes (issues, PRs,
  pushes, merges) need his approval each time; frontend styling polish
  remains Fred's lane with Codex, with Agent Digital on backend,
  structure, audits and recipe-bound surfaces Fred explicitly hands over.
- The standing late-shift exception covers its library batches
  (global-knowledge / uCode) committing, pushing and syncing; USX
  Standardisation is not inside that exception unless Fred puts it there.
- A batch that needs a decision records it as a pending decision in the
  queue file and advances (§11). Decisions are never taken by the batch.

## 13. Pending decisions

Recorded in the cronova queue file, mirrored here so they are not lost:

1. Whether USX Standardisation accelerates by converting the existing
   USX Lint / USX Layout roster slots (#1/#2) into standardisation slots,
   or runs as its own #9 rotation alongside them.
2. ~~The canonical home for markup notes~~ — resolved 2026-12-27: the
   in-browser markup feedback tool was removed at Fred's direction; the
   archived notes (`~/Documents/Vault/index/markup-notes.md` per host)
   are preserved untouched as history, not a live inbox.

## 14. Definition of done, per surface

- Gate clean on the surface, or every remaining hit a named allowlisted
  exception (token definition / token mirror).
- Rendered verification at 360 / 768 / 1200, Light and Dark, screenshots
  retained with script + JSON.
- Layout standard (§8): shell class declared, width alignment delta and
  padding variance at token values, nested scroll count 0 beyond named
  exceptions.
- Present/absent checklist complete for every tab/sibling.
- Benchmark delta row appended (append-only; §11, benchmarks file).
- Sync state recorded: landed on Dell / iMac / MacBook, or sync debt
  named with its blocker.
