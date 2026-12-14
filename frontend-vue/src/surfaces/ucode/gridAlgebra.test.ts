import { describe, expect, it } from "vitest";
import { createBuffer } from "@udos/gridcore/buffer/cell";
import { DEFAULT_GRID_EDITOR_COLS, DEFAULT_GRID_EDITOR_ROWS, GRID_PRESETS, scaleBuffer } from "./gridAlgebra";
import { LAYER_GRID } from "@udos/gridcore/layers/layer-grid";

describe("gridAlgebra (79cd1: used remainder of grid-core/algebra.ts)", () => {
  it("derives the editor dimensions from the canonical layer grid", () => {
    expect(DEFAULT_GRID_EDITOR_COLS).toBe(LAYER_GRID.cols);
    expect(DEFAULT_GRID_EDITOR_ROWS).toBe(LAYER_GRID.rows);
  });

  it("keeps the 16-preset catalogue with unique names (incl. the editor preset)", () => {
    expect(GRID_PRESETS).toHaveLength(16);
    expect(new Set(GRID_PRESETS.map((p) => p.name)).size).toBe(16);
    const editor = GRID_PRESETS.find((p) => p.name === "editor")!;
    expect(editor.cols).toBe(LAYER_GRID.cols);
    expect(editor.rows).toBe(LAYER_GRID.rows);
    expect(editor.aspect).toBe(`${LAYER_GRID.cols}:${LAYER_GRID.rows}`);
    expect(GRID_PRESETS.find((p) => p.name === "widescreen-80x45")!.description).toContain("(4K exact)");
  });

  it("scaleBuffer nearest-neighbour samples up and down", () => {
    const buf = createBuffer(2, 2);
    buf[0][0] = { char: "A", fg: 1, bg: 0 };
    buf[0][1] = { char: "B", fg: 2, bg: 0 };
    buf[1][0] = { char: "C", fg: 3, bg: 0 };
    buf[1][1] = { char: "D", fg: 4, bg: 0 };
    const up = scaleBuffer(buf, 4, 4);
    expect(up).toHaveLength(4);
    expect(up.every((row) => row.length === 4)).toBe(true);
    expect(up[0][0].char).toBe("A");
    expect(up[0][3].char).toBe("B");
    expect(up[3][0].char).toBe("C");
    expect(up[3][3].char).toBe("D");
    // Cells are copies, not references into the source buffer.
    up[0][0].char = "Z";
    expect(buf[0][0].char).toBe("A");
    const down = scaleBuffer(buf, 1, 1);
    expect(down[0][0].char).toBe("A");
  });
});
