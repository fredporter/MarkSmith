// @vitest-environment jsdom
import { flushPromises, mount } from "@vue/test-utils";
import { createPinia } from "pinia";
import { afterEach, expect, it, vi } from "vitest";
import AssistantPageSurface from "@/surfaces/assistant/AssistantPageSurface.vue";

afterEach(() => vi.unstubAllGlobals());

it("sends from the full-page Vue composer and renders a Markdown reply", async () => {
  const request = vi.fn(async () => Response.json({ content: "**Ready** for review" }));
  vi.stubGlobal("fetch", request);
  const wrapper = mount(AssistantPageSurface, { global: { plugins: [createPinia()], stubs: { RouterLink: true } } });
  await flushPromises();
  await wrapper.get("textarea").setValue("Review the draft");
  await wrapper.get('[aria-label="Send message"]').trigger("click");
  await flushPromises();
  expect(request).toHaveBeenCalledWith(expect.stringContaining("/api/assistant/chat"), expect.objectContaining({ method: "POST" }));
  expect(wrapper.get("strong").text()).toBe("Ready");
  wrapper.unmount();
});
