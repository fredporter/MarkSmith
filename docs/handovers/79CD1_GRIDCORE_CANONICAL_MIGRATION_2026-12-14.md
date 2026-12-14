# 79cd1 — GridCore canonical migration (uCore surface → uCode packages), 2026-12-14

Card: `79cd1`, P1, uCode / GridCore / viewport-renderer. Original card text is
preserved verbatim in the task record (source:
`ARCHIVED/cleanup-2026-08-18/uCore-runtime-state/tasker/backlog/gridcore-ucode-canonical-migration.md`).
Pinned revision: `a4f98472aa499325d762c5ad91b2c01ff8354d92` (clean `main`,
one worktree, remote `main` == pinned at S0). This round was instructed:
**do not push, do not open a PR, do not edit anything outside this
repository.** Every checkpoint below is therefore committed locally on
`main` only and **not pushed**; the push + remote receipt is owed outside
the round (N07 CP2 precedent).

Source plan: plan-only round for this card (S0–S8, checkpoints CP1–CP6,
decisions D1–D7). Operator decisions D1–D7 were not answered; each adopted
below is the plan's recommendation, recorded so dissent is easy.

## S0 — Preflight audit (read-only, verified in this checkout)

- `UCodeSurface.vue` not under active edit (`git log -3` on the file was
  empty output / last touched before the pinned revision; working tree clean).
- Card's 2026-08-14 "current state" is stale at `a4f9847`: `types.ts`,
  `palette.ts`, `index.ts` already gone; `buffer.ts` already re-exports
  canonical `@udos/gridcore/buffer/cell` types; Vite aliases
  `@udos/gridcore` (+ subpath regex) and `@udos/viewport-renderer` already
  present in `frontend-vue/vite.config.ts:121-141`; `@uCode3` alias does
  **not** exist in vite/tsconfig/package.json (grep = 0 — S7 verified no-op).
- Exhaustive live local imports before this round: `UCodeSurface.vue`
  (gridui-canvas, algebra, stamp, g0-renderer type, mosaic-bitmap,
  seeds/render-seed `placeSeed`, seeds/load-layer-map, seeds/world-quadrant)
  and `TeletextGenerationMatrix.vue` (+ its test mock). Baseline gates:
  `npm run type-check` exit 0; the 6 grid test files (21 tests) green.
- uCode sibling checkout audited read-only at `1cc4262f…`:
  `@udos/gridcore` has **no** `scaleBuffer`, `GRID_PRESETS`,
  `placeSeed`, `loadLayerMapBuffers`, `renderLayerMapResolution`,
  `worldQuadrant`, `intersectingStamps`/`stampBuffer`, `rasterizeMosaic`,
  `resolveColumns`/`calcViewport` (only `GridPreset` type + viewport
  calculator); `@udos/viewport-renderer` has **no** `<gridui-canvas>`
  drop-in (CanvasViewport/DOMViewport/widgets consume `Grid`, not the
  element's `GridBuffer` + attributes/events API that `UCodeSurface.vue`
  and the e2e specs use). Canonical `seeds/load-layer-map` is verified
  divergent (ignores `cell.char`; no expanded-pattern-63 mapping) — as
  recorded in the local loader's own header.
- `scripts/check_content_contract.py` at the pinned revision already
  reports 28 errors / 60 warnings (pre-existing: prose.reference /
  prose.literals / prose.namespace). This round changes no error count
  (see CP5).
  reports 28 errors / 60 warnings (pre-existing: prose.reference /
  prose.literals / prose.namespace). This round changes no error count
  (see CP5).

## Decisions adopted (plan recommendations; operator may dissent)

- **D1 (audit access):** sibling uCode checkout audited read-only at
  `1cc4262f…`; **no uCode edits in this round** (round instruction forbids
  edits outside this repository). The uCode-side ports (plan S3/S4) remain
  owed as a separate uCode round — see "Remaining canonical work".
- **D2 (renderer strategy):** option (a) port-verbatim is unconfirmable /
  unexecutable from this round (needs the forbidden uCode edit). Adopting
  CanvasViewport/DOMViewport (option b) would rewrite surface hosting + e2e
  against a `Grid`-typed API with no pixel-parity evidence — rejected.
  The `<gridui-canvas>` element, its tag name, attributes, events and
  glyph-renderer singletons are preserved byte-for-byte and relocated
  beside the surface (Phase-A precedent: `teletextCatalogue.ts`,
  `nmsReference.ts` — "uCore-owned, not canonical GridCore").
- **D3 (canonical homes):** none created (would require uCode edits).
  `stamp`, `placeSeed`, the corrected loader semantics, `worldQuadrant`,
  `scaleBuffer`/`GRID_PRESETS` stay surface-local under their new homes
  with their divergence headers intact, ready to port.
- **D4 (`gridcore.css`):** **keep** (plan recommendation). The file is
  load-bearing: `--gridcore-*` tokens consumed across surfaces and
  `check_content_contract.py:339` hard-codes it as palette home
  (`gridcore.palette` rule). Untouched this round; `main.ts:38` unchanged.
  `stores/gridcoreSettings.ts` stays uCore (out of scope, untouched).
- **D5 (dead exports):** delete. `buffer.ts` (`clear`, `bufferToString`,
  `stringToBuffer`, …) had no importer in `frontend-vue/src` (grep proof);
  algebra's `resolveColumns`, `resolveProseWidth`, `calcViewport`,
  `viewportPixelSize`, `crop`, `centre`, `getGridPreset`, `columnSpec*`,
  `Viewport`, `LAYER_DOTS` re-export had no frontend caller. Only "no
  uCore-frontend caller" is proven; an external consumer would have to
  re-add them from git history — recorded here as the accepted risk.
- **D6 (scratch archive):** `grid-core/seeds/layers/archive/v1-40x25-20261202T024636/`
  (adoption manifest + 3 JSONs) deleted with the directory (no importer;
  grep proof). Recoverable from git history at the pinned revision.
- **D7 (board):** edges-only, no rows moved (see delivery-order amendment).

- **D7 (board):** edges-only, no rows moved (see delivery-order amendment).

## CP1 — Dead local `buffer.ts` deleted

`frontend-vue/src/grid-core/buffer.ts` (164 lines) deleted. Acceptance:
grep for `grid-core/buffer` importers = 0; `npm run type-check` exit 0;
grid vitest suites green (21 tests). Commit: `f872a6e0`.

## CP2–CP4 — Relocate live modules beside the surface; delete `grid-core/`

One commit (`0bf8b8ab`; the rename+rewire+delete cannot be split without a
broken intermediate on `main`, per plan S5):

- Moved (git renames, content preserved except where noted):
  `gridui-canvas.ts`, `g0-renderer.ts`, `glyph-atlas.ts`, `mosaic-bitmap.ts`,
  `stamp.ts` → `gridStamp.ts`, `seeds/load-layer-map.ts`, `seeds/render-seed.ts`,
  `seeds/world-quadrant.ts`, and tests `glyph-atlas.test.ts`,
  `gridStamp.test.ts`, `render-seed.test.ts`, `layer-map.test.ts`,
  `world-quadrant.test.ts` — all now under
  `frontend-vue/src/surfaces/ucode/`.
- New `gridAlgebra.ts`: the used remainder of `algebra.ts` only —
  `GRID_PRESETS` (16 entries, verified name/description-identical by script
  diff against the deleted file), `scaleBuffer` (verbatim), and
  `DEFAULT_GRID_EDITOR_COLS/ROWS` derived from canonical `LAYER_GRID`.
  New `gridAlgebra.test.ts` pins dimensions, catalogue and scaling.
- Rewired: `UCodeSurface.vue` (7 import sites → `./gridui-canvas`,
  `./gridAlgebra`, `./gridStamp`, `./g0-renderer`, `./mosaic-bitmap`,
  `./render-seed`, `./load-layer-map`, `./world-quadrant`),
  `TeletextGenerationMatrix.vue` and its test mock (`./gridui-canvas`).
  Internal chains fixed (`gridui-canvas` → `./gridStamp`;
  `load-layer-map` → `./gridStamp`; tests → `./…`).
- Deleted: `grid-core/algebra.ts` (dead exports per D5) and the D6 archive.
  `frontend-vue/src/grid-core/` no longer exists.
- Acceptance: `grep -rn "grid-core/" frontend-vue/src frontend-vue/e2e`
  shows only historical comments (relocation notes in `load-layer-map.ts`,
  `render-seed.ts`, `gridAlgebra.ts`, and the two Phase-A headers) — **zero
  imports**; `npm run type-check` exit 0; ucode vitest suites green.

- Acceptance: `grep -rn "grid-core/" frontend-vue/src frontend-vue/e2e`
  shows only historical comments (relocation notes in `load-layer-map.ts`,
  `render-seed.ts`, `gridAlgebra.ts`, and the two Phase-A headers) — **zero
  imports**; `npm run type-check` exit 0; ucode vitest suites green.

## CP5 — tsconfig path + content-contract allowlist

- `frontend-vue/tsconfig.json`: added
  `"@udos/viewport-renderer": ["../../uCode/packages/viewport-renderer/src/index.ts"]`
  (plan S4 gap: vite alias existed, tsconfig path did not). No import uses
  it yet — it exists so the future renderer port type-checks on arrival.
- `scripts/check_content_contract.py`: the `frontend-vue/src/grid-core/`
  allowlist entry replaced by the five relocated renderer files
  (`g0-renderer.ts`, `glyph-atlas.ts`, `gridui-canvas.ts`,
  `mosaic-bitmap.ts`, `gridAlgebra.ts`). Post-change run: **28 errors /
  60 warnings — identical counts to the pinned-revision baseline** (no new
  findings; `gridcore.palette` stays warn-only). `docs/UCORE_UCODE_ROLE_BOUNDARY.md`
  render-layer rows corrected to `surfaces/ucode/`.
- `python3 scripts/check_home_path_policy.py`: OK.
- Commit: `80b60d8b`.

## Final verification (this round, at HEAD)

- `cd frontend-vue && npm run type-check` — exit 0.
- `cd frontend-vue && npx vitest run` — **114 files / 551 tests passed**
  (includes the relocated grid suites + new `gridAlgebra.test.ts`).
- `cd frontend-vue && npm run build` — exit 0 (`✓ built`, PWA generated;
  chunk-size warning pre-existing).
- `cd frontend-vue && npm run audit:actions` — exit 0
  (1339 controls, 0 missing).
- `python3 scripts/check_home_path_policy.py` — OK.
- `python3 scripts/check_content_contract.py` — 28 errors / 60 warnings,
  **unchanged vs pinned baseline** (pre-existing findings only).
- `git diff --check` clean on every checkpoint.
- **Not run:** Playwright e2e (`golden.spec.ts`, `ucode-review.av02.spec.ts`,
  `teletext-generation.spec.ts`) and browser tab verification (plan S8) —
  this round has no dev-server/browser evidence channel; the element,
  tag name and API are byte-identical, but visual parity is **asserted by
  construction, not observed**. Owed to the operator's browser pass (and
  `b1ecd` qualification) before board closure.

  `b1ecd` qualification) before board closure.

## Board placement (recorded in the delivery-order amendment)

Keep `79cd1` where it sits; **no rows moved**; edges only. The delivery
order already records `After 79cd1` on `c66c3` (hard-evidence),
`60bc8` (soft), `119a9` (soft, GridCore waypoints), `233d0` (soft/satisfied
— its cited premise, `UserSetupSurface.vue` importing
`@udos/gridcore/seeds/layer-map`, is already canonical). This round adds,
for the operator to create: `4f52c` soft After iff recipe-layout work
touches `UCodeSurface.vue`; `b1ecd` soft After (teletext qualification
against the settled renderer); `05a9a` hard only if this migration joins
the checkpoint release. Explicit no-edge: `55528`, `94e2c`, `80696`,
and `f1185`/`dff49` as predecessors. Live full IDs/labels/columns must be
operator-confirmed before any edge creation (flow store holds no `79cd1`
card in this session).

## Remaining canonical work (owed, cross-repo — NOT done this round)

1. **uCode `gridcore` ports (plan S3):** `stamp`/`placeSeed`/`worldQuadrant`,
   loader fix (honour `cell.char`; expanded pattern 63 → `█`) +
   `loadLayerMapBuffers`/`renderLayerMapResolution`, `scaleBuffer`/`GRID_PRESETS`
   — with tests. Until then the relocated copies are the only implementations.
2. **uCode `viewport-renderer` port (plan S4, D2a):** move
   `gridui-canvas` + `g0-renderer` + `glyph-atlas` + `mosaic-bitmap` into
   `@udos/viewport-renderer`, preserving tag/API/singletons; resolve the
   `@ucode-seeds` atlas imports package-side (relative paths or injected
   data). The tsconfig path added in CP5 unblocks the rewire.
3. **Rewire + delete (plan S5, second pass):** point `UCodeSurface.vue` /
   `TeletextGenerationMatrix.vue` at `@udos/*` and delete the relocated
   files above.
4. `gridcore.css` disposition stays "keep in uCore" (D4) unless the
   operator chooses the move (would rewrite
   `check_content_contract.py:339/:70-75` + boundary docs — not done).
5. Operator browser pass over `/ucode` tabs (grid, terminal, teletext,
   layer/world, pixel, glyphs) + the three e2e specs above.
6. Push of CP1–CP6 and board flips (operator-owned; this round forbids push).
