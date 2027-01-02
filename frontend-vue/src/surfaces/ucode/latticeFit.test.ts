import { describe, expect, it } from "vitest";
import { cellRatioHolds, fitNativeCell } from "./latticeFit";

describe("native lattice fit", () => {
  it("uses integer zoom of the 8×8 and 12×20 native cells", () => {
    expect(
      fitNativeCell({
        cols: 42,
        rows: 27,
        glyphW: 8,
        glyphH: 8,
        availW: 42 * 16,
        availH: 27 * 16,
      }),
    ).toEqual({ cellW: 16, cellH: 16 });
    expect(
      fitNativeCell({
        cols: 40,
        rows: 25,
        glyphW: 12,
        glyphH: 20,
        availW: 40 * 24,
        availH: 25 * 40,
      }),
    ).toEqual({ cellW: 24, cellH: 40 });
  });

  it("keeps a tall cell at 3:5 when the keypad leaves a short panel", () => {
    const fit = fitNativeCell({
      cols: 40,
      rows: 25,
      glyphW: 12,
      glyphH: 20,
      availW: 560,
      availH: 280,
    });
    expect(cellRatioHolds(fit.cellW, fit.cellH, 12, 20)).toBe(true);
    expect(fit.cellW / fit.cellH).toBeCloseTo(3 / 5, 5);
  });

  it("keeps 3:5 at the keypad-open 604×606 panel", () => {
    const fit = fitNativeCell({
      cols: 40,
      rows: 25,
      glyphW: 12,
      glyphH: 20,
      availW: 604,
      availH: 606,
    });
    expect(fit).toEqual({ cellW: 12, cellH: 20 });
    expect(cellRatioHolds(fit.cellW, fit.cellH, 12, 20)).toBe(true);
  });
});
