import { describe, expect, it } from "vitest";
import { teletextCanSpread, teletextSpreadColumns } from "./teletextPageLayout";

describe("teletext page layout", () => {
  it("keeps two traditional pages on a wide output and collapses at 4:3", () => {
    expect(teletextCanSpread(1100, 800)).toBe(true);
    expect(teletextCanSpread(1440, 900)).toBe(true);
    expect(teletextCanSpread(1024, 768)).toBe(false);
    expect(teletextCanSpread(604, 606)).toBe(false);
    expect(teletextSpreadColumns(true)).toBe(82);
    expect(teletextSpreadColumns(false)).toBe(40);
  });
});
