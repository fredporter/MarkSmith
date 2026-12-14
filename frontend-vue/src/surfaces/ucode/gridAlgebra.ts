/**
 * Grid presets + buffer scaling used by the uCode surface (79cd1 round).
 *
 * This is the used remainder of the former `grid-core/algebra.ts`:
 * - `GRID_PRESETS` (the uCode surface's viewport-preset catalogue; the
 *   canonical `@udos/gridcore` has the `GridPreset` type but no catalogue)
 * - `scaleBuffer` (nearest-neighbour buffer scaling; canonical
 *   `resizeBuffer` pads/crops instead of sampling, so it is not a drop-in)
 * - `DEFAULT_GRID_EDITOR_COLS/ROWS` (derived from canonical `LAYER_GRID`)
 *
 * The dead exports of the old algebra module (`resolveColumns`,
 * `resolveProseWidth`, `calcViewport`, `viewportPixelSize`, `crop`, `centre`,
 * `getGridPreset`, `columnSpec*`, `Viewport`, `LAYER_DOTS` re-export) had no
 * caller anywhere in this repo and were deleted with `grid-core/` in 79cd1.
 * Column resolution now has no local owner; `@udos/gridcore/viewport/calculator`
 * is the canonical home if a surface needs it again.
 */

import type { GridBuffer, GridCell } from "@udos/gridcore/buffer/cell";
import type { GridPreset } from "@udos/gridcore/types";
import { LAYER_GRID } from "@udos/gridcore/layers/layer-grid";

// The layer lattice is derived once, in GridCore: a 40 × 25 page expands at 2:3 to
// 80 × 75 mosaic sub-cells (and 120 × 125 dots). Never re-derive it here.
export const DEFAULT_GRID_EDITOR_COLS = LAYER_GRID.cols;
export const DEFAULT_GRID_EDITOR_ROWS = LAYER_GRID.rows;

/* ─── Grid Presets ─────────────────────────────────────────────── */

export const GRID_PRESETS: GridPreset[] = [
  // ─── Current Active Surfaces (40×25, 20px cell) ──────────────
  {
    name: "terminal",
    cols: 40,
    rows: 25,
    aspect: "8:5",
    description: "Terminal — 800×500 @20px, pressstart2p",
  },
  {
    name: "teletext",
    cols: 40,
    rows: 25,
    aspect: "8:5",
    description: "Teletext — 800×500 @20px, Bedstead 12×20",
  },
  {
    name: "editor",
    cols: DEFAULT_GRID_EDITOR_COLS,
    rows: DEFAULT_GRID_EDITOR_ROWS,
    aspect: `${DEFAULT_GRID_EDITOR_COLS}:${DEFAULT_GRID_EDITOR_ROWS}`,
    description: "Grid editor — square mapped cells",
  },

  // ─── Retro Terminal (80×24, 24px base cell) ──────────────────
  {
    name: "terminal-retro",
    cols: 80,
    rows: 24,
    aspect: "10:3",
    description: "1920×576 @1x · 3840×1152 @2x · retro sweet spot",
  },
  {
    name: "terminal-wide",
    cols: 120,
    rows: 24,
    aspect: "5:1",
    description: "2880×576 @1x · 5760×1152 @2x",
  },

  // ─── Teletext (40×25, 24px base cell) ────────────────────────
  {
    name: "teletext-retro",
    cols: 40,
    rows: 25,
    aspect: "8:5",
    description: "960×600 @1x · 1920×1200 @2x · 2880×1800 @3x ideal",
  },
  {
    name: "teletext-hd",
    cols: 80,
    rows: 50,
    aspect: "8:5",
    description: "1920×1200 @1x · 3840×2400 @2x",
  },

  // ─── Aspect Ratio Presets (24×24 base cell) ──────────────────
  {
    name: "square-80",
    cols: 80,
    rows: 80,
    aspect: "1:1",
    description: "1920×1920 @1x · 3840×3840 @2x",
  },
  {
    name: "square-60",
    cols: 60,
    rows: 60,
    aspect: "1:1",
    description: "1440×1440 @1x · 2880×2880 @2x",
  },
  {
    name: "mini",
    cols: 28,
    rows: 28,
    aspect: "1:1",
    description: "672×672 @1x · widget / dashboard tile",
  },

  {
    name: "classic-80x60",
    cols: 80,
    rows: 60,
    aspect: "4:3",
    description: "1920×1440 @1x · 3840×2880 @2x",
  },
  {
    name: "classic-40x30",
    cols: 40,
    rows: 30,
    aspect: "4:3",
    description: "960×720 @1x · 1920×1440 @2x",
  },

  {
    name: "widescreen-128x72",
    cols: 128,
    rows: 72,
    aspect: "16:9",
    description: "3072×1728 @1x · 6144×3456 @2x",
  },
  {
    name: "widescreen-80x45",
    cols: 80,
    rows: 45,
    aspect: "16:9",
    description: "1920×1080 @1x · 3840×2160 @2x (4K exact)",
  },

  {
    name: "ultrawide-160x91",
    cols: 160,
    rows: 91,
    aspect: "16:9.1",
    description: "3840×2184 @1x · 7680×4368 @2x",
  },
  {
    name: "ultrawide-80x45",
    cols: 80,
    rows: 45,
    aspect: "16:9",
    description: "1920×1080 @1x · ultrawide compatible",
  },
];

/* ─── Grid Buffer Transforms ───────────────────────────────────── */

/**
 * Scale a grid buffer to new dimensions using nearest-neighbour.
 *
 * Useful for adapting a grid buffer to a different viewport size
 * while preserving character content.
 */
export function scaleBuffer(
  buf: GridBuffer,
  newCols: number,
  newRows: number,
): GridBuffer {
  const oldRows = buf.length;
  const oldCols = oldRows > 0 ? buf[0].length : 0;
  const result: GridBuffer = [];

  for (let r = 0; r < newRows; r++) {
    const srcRow = Math.min(Math.floor((r / newRows) * oldRows), oldRows - 1);
    const row: GridCell[] = [];
    for (let c = 0; c < newCols; c++) {
      const srcCol = Math.min(Math.floor((c / newCols) * oldCols), oldCols - 1);
      row.push({ ...buf[srcRow][srcCol] });
    }
    result.push(row);
  }
  return result;
}
