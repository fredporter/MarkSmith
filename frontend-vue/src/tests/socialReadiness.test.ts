import { describe, expect, it } from "vitest";
import {
  slotAccepts,
  slotAspectCss,
  slotFamily,
  slotMediaRef,
  socialReadiness,
  type SocialSlot,
  type SocialWorkspace,
} from "../api/social";

function workspace(overrides: Partial<SocialWorkspace> = {}): SocialWorkspace {
  return {
    name: "fredporter",
    account_id: "e3fed086f7fc46f2c5b4907aec90cf87",
    worker: "usocial",
    url: "https://usocial.fredporter.workers.dev",
    profile: "",
    has_key: false,
    has_api_key: false,
    vault: "/Users/fredbook/Documents/Shared/social-feed-vault",
    feed: {
      title: "Fred Porter",
      description: "",
      language: "en",
      tags: [],
      cta: { label: "", url: "" },
    },
    feed_url: "/api/system/social/workspaces/fredporter/feed.json",
    ...overrides,
  };
}

describe("socialReadiness", () => {
  it("treats both workspaces identically for the same state", () => {
    const fred = socialReadiness(workspace());
    const fitzroy = socialReadiness(
      workspace({
        name: "fitzroysttheatre",
        url: "https://usocial.fitzroysttheatre.workers.dev",
        has_key: true,
        vault: "/Users/fredbook/Documents/Shared/fitzroysttheatre-social",
        feed: {
          title: "Fitzroy St Theatre",
          description: "",
          language: "en",
          tags: [],
          cta: { label: "", url: "" },
        },
      }),
    );
    expect(fred.remaining).toBe(2);
    expect(fitzroy.remaining).toBe(1);
    expect(fred.complete).toBe(false);
    expect(fitzroy.complete).toBe(false);
  });

  it("reports complete only when every required item is present", () => {
    const ready = socialReadiness(
      workspace({
        has_key: true,
        has_api_key: true,
        feed: {
          title: "Fred Porter",
          description: "Notes and performances.",
          language: "en",
          tags: ["notes"],
          cta: { label: "Visit", url: "https://example.com" },
        },
      }),
    );
    expect(ready.remaining).toBe(0);
    expect(ready.complete).toBe(true);
    expect(socialReadiness(workspace({ has_key: true, has_api_key: true }), "media").remaining).toBe(0);
  });

  it("slot helpers gate by mime kind and prefer the R2 reference", () => {
    const slot: SocialSlot = {
      id: "hero_image",
      label: "Hero image",
      kind: "image",
      aspect: "variable",
      recipe: "card-matrix",
      sort: 1,
      current: {
        source: "local",
        id: "abc",
        title: "Hero",
        mime: "image/jpeg",
        path: "library/hero.jpg",
        sha256: "abc",
        r2_key: "social/studio/abc/hero.jpg",
        preview_url: "/preview",
      },
      updated_at: "2026-12-13T00:00:00Z",
      history_count: 1,
    };
    expect(slotAccepts(slot, "image/png")).toBe(true);
    expect(slotAccepts(slot, "video/mp4")).toBe(false);
    expect(slotAccepts({ ...slot, kind: "any" }, "video/mp4")).toBe(true);
    expect(slotMediaRef(slot)).toBe("social/studio/abc/hero.jpg");
    expect(slotMediaRef({ ...slot, current: null })).toBe("");
    expect(slotAspectCss(slot)).toBe("16 / 9");
    expect(slotAspectCss({ ...slot, aspect: "9:16" })).toBe("9 / 16");
    expect(slotFamily({ ...slot, id: "social-photo-3" })).toBe("Social photos");
    expect(slotFamily({ ...slot, id: "social-tile-2" })).toBe("Social tiles");
    expect(slotFamily({ ...slot, id: "video-vox-1" })).toBe("Video vox");
    expect(slotFamily({ ...slot, id: "video-trailer-1" })).toBe("Video trailers");
  });

  it("media story requires the API key, vault and URL only", () => {
    const media = socialReadiness(workspace(), "media");
    expect(media.remaining).toBe(1);
    expect(media.apiKey).toBe(false);
    expect(media.vault).toBe(true);
    expect(media.url).toBe(true);
  });
});
