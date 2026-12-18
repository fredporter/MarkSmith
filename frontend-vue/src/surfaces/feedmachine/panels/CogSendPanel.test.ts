// @vitest-environment jsdom
import { flushPromises, mount } from "@vue/test-utils";
import { beforeEach, describe, expect, it, vi } from "vitest";
import CogSendPanel from "./CogSendPanel.vue";

vi.mock("../../../api/social", () => ({
  listSocialWorkspaces: vi.fn(async () => [
    {
      name: "fitzroysttheatre",
      url: "https://usocial.example.workers.dev",
      secret_migration: { encryption_key: false, cogsend_api_key: false },
    },
  ]),
  getSetupStories: vi.fn(async () => [
    {
      id: "feedmachine-fitzroysttheatre",
      title: "Feedmachine / CogSend — Fitzroy St Theatre",
      workspace: "fitzroysttheatre",
      start: "cd ~/Code/Feedmachine/social && python3 scripts/setup_story.py",
      url: "http://127.0.0.1:8489",
      missingSteps: ["Step 1: migrate encryption key to Snackbar"],
    },
  ]),
  getSocialConnections: vi.fn(async () => [
    { id: "c1", platform: "instagram", handle: "@fitzroysttheatre", status: "active" },
  ]),
  getSocialDrafts: vi.fn(async () => [{ id: "d1", title: "Lead post", status: "draft" }]),
  getSocialQueue: vi.fn(async () => []),
  getSocialFeed: vi.fn(async () => ({
    items: [{ id: "f1", media: ["a.jpg", "b.jpg"] }],
  })),
}));

describe("CogSendPanel", () => {
  beforeEach(() => vi.clearAllMocks());

  it("shows channels, drafts, queue, carousel and setup story status", async () => {
    const wrapper = mount(CogSendPanel);
    await flushPromises();
    const text = wrapper.text();
    expect(text).toContain("@fitzroysttheatre");
    expect(text).toContain("Lead post");
    expect(text).toContain("Nothing scheduled");
    expect(text).toContain("a.jpg");
    expect(text).toContain("Setup Story outstanding");
    expect(text).toContain("Step 1: migrate encryption key to Snackbar");
    expect(text).toContain("snacks are Snackbar device skills only");
  });
});
