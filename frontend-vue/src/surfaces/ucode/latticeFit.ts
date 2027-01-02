/** Native Mode 1 / Mode 7 cell fit.
 *
 * Mode 1 text cells are 8×8. Mode 7 text cells are 12×20 (3×5).
 * Integer zoom is used when at least one native cell fits. Below that,
 * the scale keeps the glyph ratio exact so a short keypad panel cannot
 * widen a tall cell past 3:5.
 */

export type NativeCellFit = {
  cellW: number;
  cellH: number;
};

function gcd(a: number, b: number): number {
  let x = Math.abs(Math.round(a));
  let y = Math.abs(Math.round(b));
  while (y) {
    const next = x % y;
    x = y;
    y = next;
  }
  return x || 1;
}

export function fitNativeCell(input: {
  cols: number;
  rows: number;
  glyphW: number;
  glyphH: number;
  availW: number;
  availH: number;
}): NativeCellFit {
  const cols = Math.max(1, input.cols);
  const rows = Math.max(1, input.rows);
  const glyphW = Math.max(1, Math.round(input.glyphW));
  const glyphH = Math.max(1, Math.round(input.glyphH));
  const availW = Math.max(0, input.availW);
  const availH = Math.max(0, input.availH);

  const zoomW = Math.floor(availW / (cols * glyphW));
  const zoomH = Math.floor(availH / (rows * glyphH));
  const integerZoom = Math.min(zoomW, zoomH);
  if (integerZoom >= 1) {
    return { cellW: glyphW * integerZoom, cellH: glyphH * integerZoom };
  }

  const divisor = gcd(glyphW, glyphH);
  const stepW = glyphW / divisor;
  const stepH = glyphH / divisor;
  const units = Math.max(
    1,
    Math.floor(
      Math.min(availW / (cols * stepW) || 1, availH / (rows * stepH) || 1),
    ),
  );
  return { cellW: stepW * units, cellH: stepH * units };
}

export function cellRatioHolds(
  cellW: number,
  cellH: number,
  glyphW: number,
  glyphH: number,
): boolean {
  return cellW * glyphH === cellH * glyphW;
}
