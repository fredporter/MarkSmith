import { describe, expect, it } from "vitest";
import {
  CAROUSEL_MAX_SLIDES,
  FEEDMACHINE_TABS,
  FEEDMACHINE_WORKSPACES,
  orderedCarouselSlides,
  resolveFeedmachineSection,
} from "./sections";

describe("resolveFeedmachineSection", () => {
  it("defaults to feeds and resolves every tab id", () => {
    expect(resolveFeedmachineSection(undefined)).toBe("feeds");
    expect(resolveFeedmachineSection("nonsense")).toBe("feeds");
    for (const tab of FEEDMACHINE_TABS) {
      expect(resolveFeedmachineSection(tab.id)).toBe(tab.id);
    }
  });

  it("preserves legacy deep links", () => {
    expect(resolveFeedmachineSection("interests")).toBe("interests");
    expect(resolveFeedmachineSection("workspace-settings")).toBe("workspaces");
    expect(resolveFeedmachineSection("social-connect")).toBe("workspaces");
    expect(resolveFeedmachineSection(undefined, "social")).toBe("social");
    expect(resolveFeedmachineSection("carousel")).toBe("social");
  });

  it("prefers section over tab", () => {
    expect(resolveFeedmachineSection("dispatch", "social")).toBe("dispatch");
  });
});

describe("Feedmachine workspaces and carousel", () => {
  it("lists the three Feedmachine-owned workspaces", () => {
    expect(FEEDMACHINE_WORKSPACES.map((workspace) => workspace.name)).toEqual([
      "fredporter",
      "fitzroysttheatre",
      "wizard",
    ]);
    expect(FEEDMACHINE_WORKSPACES[2].mode).toBe("Developer Mode");
  });

  it("keeps carousel order and caps at twelve slides", () => {
    const media = Array.from({ length: 15 }, (_, index) => `slide-${index + 1}`);
    expect(orderedCarouselSlides(media)).toEqual(media.slice(0, CAROUSEL_MAX_SLIDES));
    expect(orderedCarouselSlides(["a", "", "b"])).toEqual(["a", "b"]);
  });
});
