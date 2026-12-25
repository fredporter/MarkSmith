// @vitest-environment jsdom
import { shallowMount } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import { beforeEach, describe, expect, it } from "vitest";
import { useSettingsStore } from "../../../stores/settings";
import WorkspaceSettingsPanel from "./WorkspaceSettingsPanel.vue";

beforeEach(() => {
  localStorage.clear();
  setActivePinia(createPinia());
});

describe("WorkspaceSettingsPanel (entry 55)", () => {
  it("shows the two User workspaces and the settings controls, wizard hidden", () => {
    const wrapper = shallowMount(WorkspaceSettingsPanel);
    expect(wrapper.text()).toContain("fredporter");
    expect(wrapper.text()).toContain("fitzroysttheatre");
    expect(wrapper.text()).not.toContain("wizard");
    const controls = wrapper.findComponent({ name: "SocialConnectPanel" });
    expect(controls.exists()).toBe(true);
    expect(controls.props("developerMode")).toBe(false);
  });

  it("reveals wizard only in Developer Mode", async () => {
    const wrapper = shallowMount(WorkspaceSettingsPanel);
    useSettingsStore().setAdvancedView(true);
    await wrapper.vm.$nextTick();
    expect(wrapper.text()).toContain("wizard");
    expect(wrapper.text()).toContain("Developer Mode");
    expect(
      wrapper.findComponent({ name: "SocialConnectPanel" }).props("developerMode"),
    ).toBe(true);
  });
});
