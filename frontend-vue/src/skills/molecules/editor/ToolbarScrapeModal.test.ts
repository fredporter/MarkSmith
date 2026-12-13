// @vitest-environment jsdom

import { mount } from "@vue/test-utils";
import { createPinia } from "pinia";
import { describe, expect, it, vi } from "vitest";
import ToolbarScrapeModal from "./ToolbarScrapeModal.vue";
import * as webScraper from "../../../utils/webScraper";
import type { ScrapedContent } from "../../../utils/webScraper";

const scrapedFixture: ScrapedContent = {
  title: "Example Story",
  description: "A summary.",
  url: "https://example.com/story",
  canonical: "https://example.com/story",
  favicon: "https://example.com/favicon.ico",
  site: "example.com",
  text: "plain text fallback",
  html: "<article><h2>Key point</h2><p>With <strong>bold</strong> text.</p><script>alert(1)</script></article>",
};

function mountModal() {
  return mount(ToolbarScrapeModal, {
    global: { plugins: [createPinia()], stubs: { Teleport: true } },
  });
}

describe("ToolbarScrapeModal preview modes", () => {
  it("shows rendered, markdown and HTML modes via the toggle", async () => {
    vi.spyOn(webScraper, "fetchScrape").mockResolvedValue(scrapedFixture);
    const wrapper = mountModal();

    await wrapper.get("input[type='url']").setValue("https://example.com/story");
    await wrapper.get(".scrape-actions button").trigger("click");
    await wrapper.vm.$nextTick();

    // Rendered mode: formatted HTML, sanitised (script stripped).
    expect(wrapper.text()).toContain("Example Story");
    expect(wrapper.find(".formatted-html-preview strong").text()).toBe("bold");
    expect(wrapper.html()).not.toContain("<script");
    expect(wrapper.get(".scrape-preview__favicon").attributes("src")).toBe(
      "https://example.com/favicon.ico",
    );

    // Markdown mode: converted source.
    const tabs = wrapper.findAll(".scrape-preview__tabs button");
    await tabs[1].trigger("click");
    expect(wrapper.text()).toContain("## Key point");
    expect(wrapper.text()).toContain("**bold**");

    // HTML mode: raw (escaped) source, shown as text.
    await tabs[2].trigger("click");
    expect(wrapper.find(".scrape-preview__source").text()).toContain("<article>");
    expect(wrapper.text()).toContain("Canonical:");
  });

  it("falls back to markdown text when no HTML was returned", async () => {
    vi.spyOn(webScraper, "fetchScrape").mockResolvedValue({
      ...scrapedFixture,
      html: undefined,
      text: "only plain text",
    });
    const wrapper = mountModal();

    await wrapper.get("input[type='url']").setValue("https://example.com/story");
    await wrapper.get(".scrape-actions button").trigger("click");
    await wrapper.vm.$nextTick();

    expect(wrapper.find(".formatted-html-preview").exists()).toBe(false);
    expect(wrapper.text()).toContain("only plain text");
  });
});
