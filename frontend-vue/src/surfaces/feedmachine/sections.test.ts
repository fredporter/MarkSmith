import { describe, expect, it } from "vitest";
import {
  CAROUSEL_MAX_SLIDES,
  FEEDMACHINE_TABS,
  SPACES,
  isSpaceSettingsLink,
  orderedCarouselSlides,
  resolveFeedMachineSection,
  resolveSpace,
  spaceDisplayName,
} from "./sections";

describe("resolveFeedMachineSection", () => {
  it("defaults to feeds and resolves every tab id", () => {
    expect(resolveFeedMachineSection(undefined)).toBe("feeds");
    expect(resolveFeedMachineSection("nonsense")).toBe("feeds");
    for (const tab of FEEDMACHINE_TABS) {
      expect(resolveFeedMachineSection(tab.id)).toBe(tab.id);
    }
  });

  it("preserves legacy deep links", () => {
    expect(resolveFeedMachineSection("interests")).toBe("interests");
    expect(resolveFeedMachineSection(undefined, "social")).toBe("social");
    expect(resolveFeedMachineSection("carousel")).toBe("social");
  });

  it("names the legacy workspace-settings links for the redirect (entry 55)", () => {
    for (const alias of ["workspaces", "workspace", "workspace-settings", "social-connect", "space", "space-settings"]) {
      expect(isSpaceSettingsLink(alias)).toBe(true);
      expect(isSpaceSettingsLink(undefined, alias)).toBe(true);
      // No longer a FeedMachine section: the router redirects instead.
      expect(resolveFeedMachineSection(alias)).toBe("feeds");
    }
    expect(isSpaceSettingsLink("social")).toBe(false);
    expect(isSpaceSettingsLink(undefined)).toBe(false);
    expect(FEEDMACHINE_TABS.map((tab) => tab.id)).not.toContain("workspaces");
  });

  it("prefers section over tab", () => {
    expect(resolveFeedMachineSection("dispatch", "social")).toBe("dispatch");
  });
});

describe("Spaces and carousel", () => {
  it("lists the three Spaces with Fred's confirmed names", () => {
    expect(SPACES.map((space) => [space.id, space.name])).toEqual([
      ["fredporter", "wonderland"],
      ["fitzroysttheatre", "agentdigital"],
      ["wizard", "everland"],
    ]);
    expect(SPACES[2].mode).toBe("Developer Mode");
    expect(resolveSpace("wonderland")?.id).toBe("fredporter");
    expect(resolveSpace("agentdigital")?.id).toBe("fitzroysttheatre");
    expect(spaceDisplayName("wizard")).toBe("everland");
  });

  it("keeps carousel order and caps at twelve slides", () => {
    const media = Array.from({ length: 15 }, (_, index) => `slide-${index + 1}`);
    expect(orderedCarouselSlides(media)).toEqual(media.slice(0, CAROUSEL_MAX_SLIDES));
    expect(orderedCarouselSlides(["a", "", "b"])).toEqual(["a", "b"]);
  });
});
