/** Mode 7 page layout: two traditional 40×25 pages on wide outputs, one page at 4:3. */
export const TELETEXT_PAGE_COLS = 40;
export const TELETEXT_PAGE_ROWS = 25;
export const TELETEXT_GUTTER_COLS = 2;
export const TELETEXT_SPREAD_MIN_WIDTH = 900;

export function teletextCanSpread(width: number, height: number): boolean {
  if (width < TELETEXT_SPREAD_MIN_WIDTH || height <= 0) return false;
  return width / height > 4 / 3;
}

export function teletextSpreadColumns(spread: boolean): number {
  return spread ? TELETEXT_PAGE_COLS * 2 + TELETEXT_GUTTER_COLS : TELETEXT_PAGE_COLS;
}
