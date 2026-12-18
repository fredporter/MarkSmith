// @vitest-environment jsdom
import { flushPromises, shallowMount } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import { createMemoryHistory, createRouter } from "vue-router";
import { beforeEach, describe, expect, it } from "vitest";
import FeedmachineSurface from "./FeedmachineSurface.vue";
import { FEEDMACHINE_TABS } from "./sections";

async function mountSurface(path: string) {
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [{ path: "/feeds", component: FeedmachineSurface }],
  });
  await router.push(path);
  await router.isReady();
  const wrapper = shallowMount(FeedmachineSurface, {
    global: { plugins: [router] },
  });
  await flushPromises();
  return { router, wrapper };
}

beforeEach(() => {
  localStorage.clear();
  setActivePinia(createPinia());
});

describe("FeedmachineSurface", () => {
  it("offers Feeds, Interests, Workspaces, Social and Dispatch tabs", async () => {
    const { wrapper } = await mountSurface("/feeds");
    const nav = wrapper.findComponent({ name: "SurfaceTabNav" });
    expect(nav.props("tabs")).toEqual(FEEDMACHINE_TABS);
    expect(nav.props("modelValue")).toBe("feeds");
    expect(wrapper.findComponent({ name: "FeedsPanel" }).exists()).toBe(true);
  });

  it.each([
    ["/feeds?section=interests", "interests", "InterestsSettingsPanel"],
    ["/feeds?section=workspace-settings", "workspaces", "SocialConnectPanel"],
    ["/feeds?section=social", "social", "SocialDashboardPanel"],
    ["/feeds?section=dispatch", "dispatch", "DispatchPanel"],
  ])("deep link %s opens %s", async (path, section, panel) => {
    const { wrapper } = await mountSurface(path);
    expect(wrapper.findComponent({ name: "SurfaceTabNav" }).props("modelValue")).toBe(section);
    expect(wrapper.findComponent({ name: panel }).exists()).toBe(true);
  });

  it("switching tabs writes section to the query and keeps other context", async () => {
    const { router, wrapper } = await mountSurface("/feeds?binder=garden");
    await wrapper
      .findComponent({ name: "SurfaceTabNav" })
      .vm.$emit("update:modelValue", "social");
    await flushPromises();
    expect(router.currentRoute.value.path).toBe("/feeds");
    expect(router.currentRoute.value.query).toEqual({ binder: "garden", section: "social" });
  });

  it("shows the workspace roster and CogSend panel in their sections", async () => {
    const workspaces = await mountSurface("/feeds?section=workspaces");
    expect(workspaces.wrapper.text()).toContain("fitzroysttheatre");
    expect(workspaces.wrapper.text()).toContain("wizard");
    const social = await mountSurface("/feeds?section=social");
    expect(social.wrapper.text()).toContain("CogSend workspaces");
    expect(social.wrapper.text()).toContain("12 slides");
    expect(social.wrapper.findComponent({ name: "CogSendPanel" }).exists()).toBe(true);
  });
});
