// @vitest-environment jsdom
import { mount } from "@vue/test-utils";
import { createPinia } from "pinia";
import { describe, expect, it } from "vitest";
import KnowledgeIndex from "./KnowledgeIndex.vue";
import { useVaultPathsStore } from "../../../stores/vaultPaths";
import type {
  KnowledgeDocumentView,
  KnowledgeLayerCounts,
  KnowledgeTopicView,
} from "../documentationNav";

const topics: KnowledgeTopicView[] = [
  { name: "Navigation", path: "global-knowledge/navigation", count: 22, overviewPath: "global-knowledge/navigation/README.md" },
  { name: "Water", path: "global-knowledge/water", count: 26 },
];
const rootDocuments: KnowledgeDocumentView[] = [
  { name: "README.md", title: "Global Knowledge", path: "global-knowledge/README.md", source: "public" },
];
const layerCounts: KnowledgeLayerCounts = { personal: 4, shared: 6, public: 268 };

function mountIndex(advanced = false, pinia = createPinia()) {
  return mount(KnowledgeIndex, {
    global: { plugins: [pinia] },
    props: {
      topics,
      rootDocuments,
      layerCounts,
      totalDocuments: 268,
      loading: false,
      error: "",
      advanced,
    },
  });
}

describe("KnowledgeIndex", () => {
  it("renders a knowledge index with counts, topics and canon guides", () => {
    const wrapper = mountIndex();
    expect(wrapper.get("h1").text()).toBe("Global Knowledge");
    expect(wrapper.get(".knowledge-index__eyebrow").text()).toBe("Knowledge index");
    expect(wrapper.text()).toContain("2 topics");
    expect(wrapper.text()).toContain("268 documents");
    expect(wrapper.findAll(".doc-card")).toHaveLength(3); // 2 topics + 1 guide, one card catalogue
    expect(wrapper.get(".doc-card").text()).toContain("22 documents");
    expect(wrapper.text()).toContain("Global Knowledge");
    expect(wrapper.find(".wiki-index-browse").exists()).toBe(true);
  });

  it("emits topic, document and zone actions", async () => {
    const wrapper = mountIndex(true);
    await wrapper.get(".doc-card__main").trigger("click");
    expect(wrapper.emitted("openTopic")?.[0]?.[0]).toEqual(topics[0]);

    await wrapper.findAll(".doc-card__main")[2].trigger("click");
    expect(wrapper.emitted("openDocument")?.[0]?.[0]).toEqual(rootDocuments[0]);

    const personal = wrapper.findAll(".knowledge-layer-card .usx-btn")
      .find((button) => button.text().includes("personal"))!;
    await personal.trigger("click");
    expect(wrapper.emitted("search")?.[0]).toEqual(["personal"]);

    await wrapper.get(".knowledge-index__actions .usx-btn--primary").trigger("click");
    expect(wrapper.emitted("search")?.[1]).toEqual([]);

    await wrapper.get(".wiki-index-browse").trigger("click");
    expect(wrapper.emitted("browse")).toHaveLength(1);
    await wrapper.findAll(".knowledge-index__actions .usx-btn")[2].trigger("click");
    expect(wrapper.emitted("refresh")).toHaveLength(1);

    const federation = wrapper.findAll(".knowledge-index__actions .usx-btn")
      .find((button) => button.text().includes("Knowledge layers"))!;
    await federation.trigger("click");
    expect(wrapper.emitted("federation")).toHaveLength(1);
  });

  it("names the configured public canon root in the lede, not a static literal", async () => {
    const pinia = createPinia();
    const wrapper = mountIndex(false, pinia);
    // Default (unconfigured) display root until vault-paths loads.
    expect(wrapper.get(".knowledge-index__lede").text())
      .toContain("~/Public/global-knowledge");
    // A customised public root is reflected in prose, not just the layer cards.
    useVaultPathsStore(pinia).effective.public = "/tmp/custom-public";
    await wrapper.vm.$nextTick();
    expect(wrapper.get(".knowledge-index__lede").text())
      .toContain("/tmp/custom-public/global-knowledge");
    expect(wrapper.get(".knowledge-index__lede").text())
      .not.toContain("~/Public/global-knowledge");
  });

  it("shows loading and error states truthfully", () => {
    const loading = mount(KnowledgeIndex, {
      global: { plugins: [createPinia()] },
      props: { topics, rootDocuments, layerCounts, totalDocuments: 268, loading: true, error: "", advanced: false },
    });
    expect(loading.get('[role="status"]').text()).toContain("Loading library");

    const error = mount(KnowledgeIndex, {
      global: { plugins: [createPinia()] },
      props: { topics: [], rootDocuments: [], layerCounts, totalDocuments: 0, loading: false, error: "Unavailable", advanced: false },
    });
    expect(error.get('[role="alert"]').text()).toBe("Unavailable");
  });
});
