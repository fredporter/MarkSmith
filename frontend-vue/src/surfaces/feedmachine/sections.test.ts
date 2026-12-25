import { describe, expect, it } from "vitest";
import {
  CAROUSEL_MAX_SLIDES,
  FEEDMACHINE_TABS,
  FEEDMACHINE_WORKSPACES,
  isWorkspaceSettingsLink,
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
    expect(resolveFeedmachineSection(undefined, "social")).toBe("social");
    expect(resolveFeedmachineSection("carousel")).toBe("social");
  });

  it("names the legacy workspace-settings links for the redirect (entry 55)", () => {
    for (const alias of ["workspaces", "workspace", "workspace-settings", "social-connect"]) {
      expect(isWorkspaceSettingsLink(alias)).toBe(true);
      expect(isWorkspaceSettingsLink(undefined, alias)).toBe(true);
      // No longer a Feedmachine section: the router redirects instead.
      expect(resolveFeedmachineSection(alias)).toBe("feeds");
    }
    expect(isWorkspaceSettingsLink("social")).toBe(false);
    expect(isWorkspaceSettingsLink(undefined)).toBe(false);
    expect(FEEDMACHINE_TABS.map((tab) => tab.id)).not.toContain("workspaces");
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
