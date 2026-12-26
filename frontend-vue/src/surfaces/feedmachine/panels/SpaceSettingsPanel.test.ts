// @vitest-environment jsdom
import { shallowMount } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import { beforeEach, describe, expect, it } from "vitest";
import { useSettingsStore } from "../../../stores/settings";
import SpaceSettingsPanel from "./SpaceSettingsPanel.vue";

beforeEach(() => {
  localStorage.clear();
  setActivePinia(createPinia());
});

describe("SpaceSettingsPanel (entry 55; Workspace became Space)", () => {
  it("shows the two User Spaces and the settings controls, everland hidden", () => {
    const wrapper = shallowMount(SpaceSettingsPanel);
    expect(wrapper.text()).toContain("wonderland");
    expect(wrapper.text()).toContain("agentdigital");
    expect(wrapper.text()).not.toContain("everland");
    const tabs = wrapper.findComponent({ name: "SurfaceTabNav" }).props("tabs");
    expect(tabs.map((tab: { label: string }) => tab.label)).toEqual([
      "Spaces", "Tailscale", "CogSocial",
    ]);
    const controls = wrapper.findComponent({ name: "SocialConnectPanel" });
    expect(controls.exists()).toBe(true);
    expect(controls.props("developerMode")).toBe(false);
  });

  it("reveals everland only in Developer Mode", async () => {
    const wrapper = shallowMount(SpaceSettingsPanel);
    useSettingsStore().setAdvancedView(true);
    await wrapper.vm.$nextTick();
    expect(wrapper.text()).toContain("everland");
    expect(wrapper.text()).toContain("Developer Mode");
    expect(
      wrapper.findComponent({ name: "SocialConnectPanel" }).props("developerMode"),
    ).toBe(true);
  });
});
