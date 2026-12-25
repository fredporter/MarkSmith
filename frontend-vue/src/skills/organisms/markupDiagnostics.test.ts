// @vitest-environment jsdom
import { describe, expect, it } from "vitest";
import { assessIconRendering, buildSelector } from "./markupDiagnostics";

describe("assessIconRendering", () => {
  it("flags a wide view_list ligature as text fallback", () => {
    const result = assessIconRendering({
      text: "view_list",
      classes: ["material-symbols-outlined", "u-icon__glyph"],
      fontFamily: '"Material Symbols Outlined"',
      fontSizePx: 20,
      renderedTextWidth: 92,
      fontCheck: true,
    });
    expect(result.rendering).toBe("text-fallback");
    expect(result.evidence.join(" ")).toContain("4.6x");
  });

  it("recognises a one-em rendered glyph", () => {
    const result = assessIconRendering({
      text: "view_list",
      classes: ["material-symbols-outlined"],
      fontFamily: '"Material Symbols Outlined"',
      fontSizePx: 20,
      renderedTextWidth: 20,
      fontCheck: true,
    });
    expect(result.rendering).toBe("glyph");
  });

  it("stays unknown for ordinary text", () => {
    const result = assessIconRendering({
      text: "Mission Control",
      classes: ["title"],
      fontFamily: "Inter",
      fontSizePx: 16,
      renderedTextWidth: 120,
      fontCheck: false,
    });
    expect(result.rendering).toBe("unknown");
  });
});

describe("buildSelector", () => {
  it("includes tag, classes and nth-of-type", () => {
    document.body.innerHTML =
      '<main><button class="toggle wide">A</button><button class="toggle wide">B</button></main>';
    const second = document.querySelectorAll("button")[1];
    expect(buildSelector(second)).toContain("button.toggle.wide:nth-of-type(2)");
  });
});

import { accessibleName, componentName, implicitRole } from "./markupDiagnostics";

describe("element identity", () => {
  it("derives implicit role and accessible name", () => {
    document.body.innerHTML =
      '<section class="depot" aria-label="Depot"><button>Install</button></section>';
    const section = document.querySelector("section")!;
    const button = document.querySelector("button")!;
    expect(implicitRole(section)).toBe("region");
    expect(accessibleName(section)).toBe("Depot");
    expect(implicitRole(button)).toBe("button");
    expect(accessibleName(button)).toBe("Install");
  });

  it("unlabelled section has no region role", () => {
    document.body.innerHTML = '<section class="depot">x</section>';
    expect(implicitRole(document.querySelector("section")!)).toBeNull();
  });

  it("finds nearest Vue component name when exposed", () => {
    document.body.innerHTML = '<div id="host"><span id="leaf">x</span></div>';
    const host = document.querySelector("#host") as unknown as Record<string, unknown>;
    host.__vueParentComponent = { type: { __name: "DepotPanel" } };
    expect(componentName(document.querySelector("#leaf")!)).toBe("DepotPanel");
  });
});
