/**
 * Seed placement — centre a seed's buffer onto a larger target buffer.
 *
 * `renderSeed` / `patternToChar` now come from @udos/gridcore/seeds/render-seed
 * (verified codepoint-identical to the previous local JSON-table version for
 * all 64 patterns). `placeSeed` has no canonical equivalent yet; it stays
 * here pending the uCode-side port (Phase B of the canonical migration) and
 * must not be dropped.
 *
 * Relocated from grid-core/seeds/render-seed.ts in the 79cd1 round: until the
 * canonical port lands, this surface-local placement helper lives beside the
 * uCode surface that consumes it, not under grid-core/.
 */

import type { GridBuffer } from "@udos/gridcore/buffer/cell";
import { renderSeed } from "@udos/gridcore/seeds/render-seed";
import type { GridSeed } from "@udos/gridcore/seeds/grid-seed";

export function placeSeed(
  target: GridBuffer,
  seed: GridSeed,
  originCol: number,
  originRow: number,
): GridBuffer {
  const src = renderSeed(seed);
  for (let r = 0; r < seed.rows; r++) {
    for (let c = 0; c < seed.cols; c++) {
      const tr = originRow + r;
      const tc = originCol + c;
      if (tr >= 0 && tr < target.length && tc >= 0 && tc < target[0].length) {
        target[tr][tc] = src[r][c];
      }
    }
  }
  return target;
}
