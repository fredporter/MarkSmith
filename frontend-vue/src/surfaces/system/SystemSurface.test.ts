import { readFileSync } from "node:fs";
import { describe, expect, it } from "vitest";

// Entry 56 (25 Dec markup): Capability Readiness / OpenRouter is
// Developer-lane content. It must render inside the Developer
// (`advanced`) tab — gated on Developer Mode + canManageSystem —
// and never on the Device (`preferences`) tab.
const source = readFileSync(new URL("./SystemSurface.vue", import.meta.url), "utf8");

describe("SystemSurface lane placement", () => {
  it("keeps Capability Readiness out of the Device tab", () => {
    const device = source.indexOf("currentTab === 'preferences'");
    const setup = source.indexOf("currentTab === 'setup'");
    const readiness = source.indexOf("Capability Readiness");
    expect(device).toBeGreaterThan(-1);
    expect(readiness).toBeGreaterThan(setup);
    expect(source.slice(device, setup)).not.toContain("OpenRouter");
  });

  it("renders Capability Readiness inside the Developer tab", () => {
    const advanced = source.indexOf("currentTab === 'advanced'");
    const readiness = source.indexOf("Capability Readiness");
    const devSkills = source.indexOf("<DevSkillsPanel />");
    expect(advanced).toBeGreaterThan(-1);
    expect(readiness).toBeGreaterThan(advanced);
    expect(readiness).toBeLessThan(devSkills);
  });

  it("gates the Developer tab and loads readiness only there", () => {
    expect(source).toContain(
      "tab.id === 'advanced' && !(preferences.advancedView && identityStore.canManageSystem)",
    );
    expect(source).toContain('if (tab !== "advanced") return;');
  });

  it("uses the 25 Dec markup tab labels", () => {
    expect(source).toContain('{ id: "identity", label: "User Settings", icon: "person" }');
    expect(source).toContain('{ id: "preferences", label: "Device Settings", icon: "devices" }');
    expect(source).not.toContain('{ id: "space", label: "Space Setup", icon: "workspaces" }');
    expect(source).toContain('{ id: "modules", label: "Module Config", icon: "extension" }');
  });
});
