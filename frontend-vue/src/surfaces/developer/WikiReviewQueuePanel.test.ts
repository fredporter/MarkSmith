// @vitest-environment jsdom
import { flushPromises, mount } from "@vue/test-utils";
import { afterEach, expect, it, vi } from "vitest";
import WikiReviewQueuePanel from "./WikiReviewQueuePanel.vue";

afterEach(() => vi.unstubAllGlobals());

it("lists the queue and accepts, staging a patch for Wizard", async () => {
  const submission = {
    id: "20261225-map-abc", title: "Map Reading", body: "# Map Reading",
    target: "global-knowledge/navigation/map_reading.md", author: "Fred",
    tier: "published-cloud", status: "pending", revision: 1,
    created_at: "2026-12-25T00:00:00+00:00",
    checks: { passed: true, errors: [], warnings: [], tags: ["navigation"], wiki_links: [], tier_label: "Published" },
  };
  const fetchMock = vi.fn(async (url: string, init?: RequestInit) => {
    if (init?.method === "POST") {
      return { ok: true, json: async () => ({ ...submission, status: "accepted", staged_patch: "/spool/accepted-patches/x.patch" }) };
    }
    if (url.includes("/submissions/")) return { ok: true, json: async () => submission };
    return { ok: true, json: async () => ({ submissions: [submission], count: 1 }) };
  });
  vi.stubGlobal("fetch", fetchMock);
  const wrapper = mount(WikiReviewQueuePanel);
  await flushPromises();
  expect(wrapper.text()).toContain("Wizard review queue");
  expect(wrapper.text()).toContain("Map Reading");
  await wrapper.get(".wiki-review__item").trigger("click");
  await flushPromises();
  const accept = wrapper.findAll("button").find((b) => b.text().includes("Accept — stage patch"));
  await accept?.trigger("click");
  await flushPromises();
  expect(wrapper.text()).toContain("nothing merged or committed");
});
