import { describe, expect, it } from "vitest";
import { canReflashDryRun, groupChips, replaceVariableInSheet } from "./desktopCompiler";

describe("desktopCompiler helpers", () => {
  it("chip edits rewrite the editable sheet line", () => {
    const sheet = '[variables]\nDESKTOP_STYLE = "classic-modern"\nDESKTOP_DARK_MODE = false\n';
    expect(replaceVariableInSheet(sheet, "DESKTOP_STYLE", "flat-modern"))
      .toContain('DESKTOP_STYLE = "flat-modern"');
    expect(replaceVariableInSheet(sheet, "DESKTOP_DARK_MODE", true))
      .toContain("DESKTOP_DARK_MODE = true");
    expect(replaceVariableInSheet(sheet, "DESKTOP_APPS", ["vlc"]))
      .toContain('DESKTOP_APPS = ["vlc"]');
  });

  it("groups chips by block", () => {
    const groups = groupChips([
      { name: "$A", key: "A", group: "Desktop", label: "A", kind: "enum", value: "x", choices: [], bounds: [] },
      { name: "$B", key: "B", group: "Fonts", label: "B", kind: "int", value: 1, choices: [], bounds: [] },
    ]);
    expect(groups.map(([g]) => g)).toEqual(["Desktop", "Fonts"]);
  });

  it("reflash dry-run needs capsule + exact serial twice", () => {
    expect(canReflashDryRun("", "ABC", "ABC")).toBe(false);
    expect(canReflashDryRun("capsule-1", "ABC", "abc")).toBe(false);
    expect(canReflashDryRun("capsule-1", "ABC", "ABC")).toBe(true);
  });
});
