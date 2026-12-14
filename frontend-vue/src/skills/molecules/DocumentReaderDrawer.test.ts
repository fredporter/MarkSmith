// @vitest-environment jsdom
import { flushPromises, mount } from "@vue/test-utils";
import { afterEach, describe, expect, it, vi } from "vitest";
import DocumentReaderDrawer from "./DocumentReaderDrawer.vue";

vi.mock("../../utils/diagramHydrator", () => ({ hydrateDiagrams: vi.fn() }));

afterEach(() => {
  Reflect.deleteProperty(Element.prototype, "scrollTo");
});

const contentsDoc = {
  title: "Guide",
  content: "---\ntitle: Guide\ntags:\n  - learning\n---\n# Guide\n\n## First\n\nBody.\n\n## Second\n\nMore.\n\n## Third\n\nEnd.",
  source: "manual",
  path: "guide.md",
};
const proseDoc = {
  title: "Part 1: First Steps",
  content: "# First Steps\n\nWelcome to uCode.",
  source: "manual",
  path: "README.md",
};
const queue = [
  { title: "Part 1", name: "README.md", source: "manual", path: "README.md" },
  { title: "Part 2", name: "02.md", source: "manual", path: "02.md" },
];

describe("DocumentReaderDrawer", () => {
  it("keeps reading location, full-screen and queue navigation", async () => {
    Object.defineProperty(Element.prototype, "scrollTo", { configurable: true, value: vi.fn() });
    const wrapper = mount(DocumentReaderDrawer, {
      props: { doc: proseDoc, queue, position: 0, sourceLabel: "uCode User Guide" },
      attachTo: document.body,
    });
    await flushPromises();

    expect(wrapper.get(".doc-sidepanel__title").text()).toBe("Part 1: First Steps");
    expect(wrapper.get('[aria-label="Reading location"]').text()).toContain("1 of 2");
    expect(wrapper.get('[aria-label="Previous document"]').attributes("disabled")).toBeDefined();
    expect(wrapper.get(".document-renderer__prose").classes()).toContain("usx-prose");

    await wrapper.get('[aria-label="Full screen"]').trigger("click");
    expect(wrapper.find(".doc-sidepanel--fullscreen").exists()).toBe(true);
    document.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape" }));
    await flushPromises();
    expect(wrapper.find(".doc-sidepanel--fullscreen").exists()).toBe(false);

    await wrapper.get('[aria-label="Next document"]').trigger("click");
    expect(wrapper.emitted("navigate")).toEqual([[1]]);
    await wrapper.get('[aria-label="Return to library"]').trigger("click");
    expect(wrapper.emitted("close")).toHaveLength(1);
    wrapper.unmount();
  });

  it("toggles document properties and contents like the Knowledge reader", async () => {
    Object.defineProperty(Element.prototype, "scrollTo", { configurable: true, value: vi.fn() });
    const wrapper = mount(DocumentReaderDrawer, {
      props: { doc: contentsDoc, sourceLabel: "uCode User Guide" },
      attachTo: document.body,
    });
    await flushPromises();

    expect(wrapper.find('[aria-label="Document properties"]').exists()).toBe(true);
    expect(wrapper.find('[aria-label="Table of contents"]').exists()).toBe(true);
    expect(wrapper.find(".document-properties").exists()).toBe(false);
    expect(wrapper.find(".reading-contents").exists()).toBe(false);

    await wrapper.get('[aria-label="Document properties"]').trigger("click");
    expect(wrapper.get(".document-properties").text()).toContain("learning");
    await wrapper.get('[aria-label="Table of contents"]').trigger("click");
    expect(wrapper.get(".reading-contents").text()).toContain("First");
    expect(wrapper.get('[aria-label="Table of contents"]').attributes("aria-pressed")).toBe("true");
    wrapper.unmount();
  });

  it("renders source without treating it as Markdown", async () => {
    Object.defineProperty(Element.prototype, "scrollTo", { configurable: true, value: vi.fn() });
    const wrapper = mount(DocumentReaderDrawer, {
      props: {
        doc: {
          title: "BBC BASIC Lab \u00b7 Source",
          content: "10 PRINT \"HELLO\"\n20 END",
          source: "ucode-library",
          path: "programs/basic-lab/src/basic_lab.bbc",
          format: "code",
          language: "basic",
        },
        sourceLabel: "uCode Software Library",
      },
    });
    await flushPromises();
    expect(wrapper.get("pre code").text()).toContain('10 PRINT "HELLO"');
    expect(wrapper.get("pre code").attributes("data-language")).toBe("basic");
    expect(wrapper.find(".document-renderer__prose").exists()).toBe(false);
    wrapper.unmount();
  });
});
