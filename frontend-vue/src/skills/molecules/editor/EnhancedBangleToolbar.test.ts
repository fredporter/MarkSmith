// @vitest-environment jsdom

import { mount } from "@vue/test-utils";
import { afterEach, describe, expect, it, vi } from "vitest";
import EnhancedBangleToolbar from "./EnhancedBangleToolbar.vue";

function stubMatchMedia(matches: boolean) {
  vi.stubGlobal("matchMedia", vi.fn((query: string) => ({
    matches,
    media: query,
    onchange: null,
    addEventListener: vi.fn(),
    removeEventListener: vi.fn(),
    addListener: vi.fn(),
    removeListener: vi.fn(),
    dispatchEvent: vi.fn(() => false),
  })));
}

describe("EnhancedBangleToolbar", () => {
  afterEach(() => {
    vi.unstubAllGlobals();
  });
  it("exposes at least 25 formatting and authoring commands", () => {
    const wrapper = mount(EnhancedBangleToolbar);
    const buttons = wrapper.findAll("button.toolbar-button");
    const headings = wrapper.findAll('select[aria-label="Heading level"] option').slice(1);
    expect(buttons.length + headings.length).toBeGreaterThanOrEqual(25);
  });

  it("emits button and heading commands", async () => {
    const wrapper = mount(EnhancedBangleToolbar);
    await wrapper.get('button[aria-label^="Bold"]').trigger("click");
    await wrapper.get('select[aria-label="Heading level"]').setValue("heading-4");
    expect(wrapper.emitted("command")).toEqual([["bold"], ["heading-4"]]);
  });

  it("provides shortcut legends and labelled command groups", () => {
    const wrapper = mount(EnhancedBangleToolbar);
    expect(wrapper.get('button[aria-label^="Bold"]').attributes("title")).toContain("⌘B");
    expect(wrapper.findAll('[role="group"]').map((group) => group.attributes("aria-label"))).toContain("Research");
  });

  it("emits the outline command from the Structure section", async () => {
    // Q2(a) adopted: the Outline button keeps the recorded ResearchPanel-toggle
    // behaviour; the EditorPanel-side assertion lives in EditorPanel.test.ts.
    const wrapper = mount(EnhancedBangleToolbar);
    await wrapper.get('button[aria-label="Outline"]').trigger("click");
    expect(wrapper.emitted("command")).toContainEqual(["outline"]);
  });

  it("emits the settings command from the Document section", async () => {
    // Q4 adopted: Settings opens the existing frontmatter/properties editor
    // in EditorPanel (duplicating the header tune button).
    const wrapper = mount(EnhancedBangleToolbar);
    await wrapper.get('button[aria-label="Settings"]').trigger("click");
    expect(wrapper.emitted("command")).toContainEqual(["settings"]);
  });

  it("keeps primary commands visible and overflow in a menu on mobile (matchMedia stubbed)", async () => {
    stubMatchMedia(true);
    const wrapper = mount(EnhancedBangleToolbar);
    // useBreakpoint reads matchMedia on mount, so the mobile ref flips after mount.
    await wrapper.vm.$nextTick();
    // Mobile path renders a Primary formatting section and moves the overflow
    // commands into the "More formatting" menu section.
    expect(wrapper.findAll('[role="group"]').map((group) => group.attributes("aria-label"))).toContain("Primary formatting");
    expect(wrapper.findAll('[role="group"]').map((group) => group.attributes("aria-label"))).toContain("More formatting");
    expect(wrapper.findAll('button[aria-label^="Bold"]').length).toBeGreaterThan(0);
    // Desktop text formatting section is marked as an extra at mobile width.
    expect(wrapper.get('.enhanced-toolbar__desktop-extra').attributes("aria-label")).toBe("Text formatting");
  });
});
