// @vitest-environment jsdom

import { mount } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import { beforeEach, describe, expect, it, vi } from "vitest";
import WebScraperModal from "./WebScraperModal.vue";
import { useWorkspaceStore } from "../../../stores/workspace";
import type { ScrapedContent } from "../../../utils/webScraper";

const mocks = vi.hoisted(() => ({
  fetchScrape: vi.fn<() => Promise<unknown>>(),
}));

vi.mock("../../../utils/webScraper", async (importOriginal) => {
  const actual = await importOriginal<typeof import("../../../utils/webScraper")>();
  return { ...actual, fetchScrape: mocks.fetchScrape };
});

const fetchScrape = mocks.fetchScrape as unknown as (
  url: string,
) => Promise<ScrapedContent | null>;

const push = vi.fn(async () => undefined);

vi.mock("vue-router", () => ({
  useRouter: () => ({ push }),
}));

const card = {
  title: "Card Title",
  description: "Card description.",
  url: "https://example.com/story",
  tags: ["research"],
};

const scrapedFixture: ScrapedContent = {
  title: "Scraped Title",
  description: "Scraped description.",
  url: card.url,
  text: "plain extracted text",
  html: "<article><p>Body.</p></article>",
};

beforeEach(() => {
  setActivePinia(createPinia());
  vi.clearAllMocks();
  vi.stubGlobal("fetch", vi.fn(async () => ({
    ok: true,
    status: 200,
    json: async () => ({ ...scrapedFixture }),
    text: async () => JSON.stringify({ ...scrapedFixture }),
  })));
});

function mountModal() {
  const pinia = createPinia();
  setActivePinia(pinia);
  return mount(WebScraperModal, {
    props: { card, visible: true },
    global: { plugins: [pinia], stubs: { Teleport: true } },
  });
}

function stubWorkspaceCreate() {
  const ws = useWorkspaceStore();
  return vi.spyOn(ws, "createFile").mockImplementation(async (_parent: string, name: string) => ({
    id: `/research/${name}`,
    name,
    type: "file" as const,
    path: `/research/${name}`,
    extension: "md",
  }));
}

describe("WebScraperModal open-in-Bangle confirm", () => {
  it("asks 'Open in Bangle?' and offers an open-original link before creating anything", async () => {
    const wrapper = mountModal();
    const createFile = stubWorkspaceCreate();

    expect(wrapper.text()).toContain("Open in Bangle?");
    expect(wrapper.text()).toContain("Open original: https://example.com/story");
    expect(wrapper.get(".scraper-modal__btn--primary").text()).toContain("Open in Bangle");
    expect(createFile).not.toHaveBeenCalled();
  });

  it("creates the research document on confirm and emits opened with the result", async () => {
    (mocks.fetchScrape as unknown as ReturnType<typeof vi.fn>).mockResolvedValue(scrapedFixture);
    const wrapper = mountModal();
    const createFile = stubWorkspaceCreate();

    await wrapper.get(".scraper-modal__btn--primary").trigger("click");
    await vi.waitFor(() => expect(createFile).toHaveBeenCalled());
    await vi.waitFor(() => expect(wrapper.emitted("opened")).toHaveLength(1));

    expect(createFile).toHaveBeenCalledWith("/research", "scraped-title.md");
    const opened = wrapper.emitted("opened");
    expect(opened).toHaveLength(1);
    expect(opened?.[0]?.[0]).toMatchObject({ filename: "scraped-title.md", scrapeFailed: false });
    expect(push).toHaveBeenCalledWith({
      path: "/workflow",
      query: { tab: "editor", file: "/research/scraped-title.md" },
    });
  });

  it("shows the fallback notice when the scrape fails but still saves the plain-link document", async () => {
    vi.stubGlobal("fetch", vi.fn(async () => ({ ok: false, status: 502, json: async () => ({}), text: async () => "{}" })));
    const wrapper = mountModal();
    const createFile = stubWorkspaceCreate();

    (mocks.fetchScrape as unknown as ReturnType<typeof vi.fn>).mockResolvedValue(null);
    await wrapper.get(".scraper-modal__btn--primary").trigger("click");
    await vi.waitFor(() => expect(wrapper.emitted("opened")).toHaveLength(1));
    await wrapper.vm.$nextTick();

    expect(createFile).toHaveBeenCalledWith("/research", "card-title.md");
    expect(wrapper.text()).toContain("could not be fetched");
  });

  it("surfaces a create error instead of emitting opened", async () => {
    (mocks.fetchScrape as unknown as ReturnType<typeof vi.fn>).mockResolvedValue(scrapedFixture);
    const wrapper = mountModal();
    vi.spyOn(useWorkspaceStore(), "createFile").mockRejectedValue(new Error("parent must be a folder"));

    await wrapper.get(".scraper-modal__btn--primary").trigger("click");
    await vi.waitFor(() => expect(wrapper.text()).toContain("parent must be a folder"));

    expect(wrapper.emitted("opened")).toBeUndefined();
    expect(wrapper.find("[role='alert']").exists()).toBe(true);
  });
});
