// @vitest-environment jsdom
import { flushPromises, mount } from "@vue/test-utils";
import { afterEach, expect, it, vi } from "vitest";
import AssistantRecipeView from "./AssistantRecipeView.vue";

afterEach(() => vi.unstubAllGlobals());

it("renders real assistant primitives and resets sample threads without sending data", async () => {
  const request = vi.fn();
  vi.stubGlobal("fetch", request);
  const wrapper = mount(AssistantRecipeView);
  await flushPromises();
  expect(wrapper.get("article strong").text()).toContain("Friday");
  const click = async (label: string) => {
    await wrapper.findAll("button").find(b => b.text().includes(label))!.trigger("click");
    await flushPromises();
  };
  await click("Checklist");
  expect(wrapper.findAll("article li")).toHaveLength(3);
  await click("Code");
  expect(wrapper.get("article pre").text()).toContain("assistant-ui");
  await wrapper.get("textarea").setValue("Sample question [unsafe](javascript:alert)");
  await wrapper.get('[aria-label="Send message"]').trigger("click");
  await flushPromises();
  expect(wrapper.text()).toContain("Sample question");
  expect(wrapper.find('a[href^="javascript:"]').exists()).toBe(false);
  expect(wrapper.findAll("article pre")).toHaveLength(2);
  await click("Reset preview");
  expect(wrapper.text()).not.toContain("Sample question");
  expect(request).not.toHaveBeenCalled();
  wrapper.unmount();
});
