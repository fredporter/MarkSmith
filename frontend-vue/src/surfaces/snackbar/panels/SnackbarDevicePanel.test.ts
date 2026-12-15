// @vitest-environment jsdom
import { flushPromises, mount } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import { beforeEach, expect, it } from "vitest";
import { createMemoryHistory, createRouter } from "vue-router";
import SnackbarDevicePanel, { DEVICE_SECTIONS } from "./SnackbarDevicePanel.vue";

beforeEach(() => setActivePinia(createPinia()));

async function mountPanel(query: Record<string, string> = {}) {
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: "/snackbar", component: SnackbarDevicePanel },
      { path: "/workflow", component: { template: "<div />" } },
    ],
  });
  await router.push({ path: "/snackbar", query: { tab: "device", ...query } });
  await router.isReady();
  const wrapper = mount(SnackbarDevicePanel, {
    global: { plugins: [router], stubs: { RouterLink: true } },
  });
  await flushPromises();
  return { router, wrapper };
}

it("orders the left column Lists, Inbox, Contacts, Clipboard, Applications, Install", async () => {
  expect(DEVICE_SECTIONS.map((s) => s.id)).toEqual([
    "lists",
    "inbox",
    "contacts",
    "clipboard",
    "apps",
    "install",
  ]);
  const { wrapper } = await mountPanel();
  const buttons = wrapper.findAll(".device-panel__btn");
  expect(buttons.map((b) => b.get(".device-panel__label").text().trim())).toEqual([
    "Lists",
    "Inbox",
    "Contacts",
    "Clipboard",
    "Applications",
    "Install",
  ]);
  wrapper.unmount();
});

it("honours the section query and falls back to lists", async () => {
  const { wrapper } = await mountPanel({ section: "contacts" });
  const active = wrapper.find(".device-panel__btn--active");
  expect(active.get(".device-panel__label").text()).toBe("Contacts");
  const fallback = await mountPanel({ section: "bogus" });
  expect(fallback.wrapper.find(".device-panel__btn--active .device-panel__label").text()).toBe("Lists");
  expect(fallback.wrapper.text()).toContain("Your task lists live in Workflow.");
  fallback.wrapper.unmount();
  wrapper.unmount();
});

it("selecting a section writes tab=device and the section to the query", async () => {
  const { router, wrapper } = await mountPanel();
  const inbox = wrapper
    .findAll(".device-panel__btn")
    .find((b) => b.text().includes("Inbox"))!;
  await inbox.trigger("click");
  await flushPromises();
  expect(router.currentRoute.value.query.tab).toBe("device");
  expect(router.currentRoute.value.query.section).toBe("inbox");
  expect(wrapper.find(".device-panel__btn--active .device-panel__label").text()).toBe("Inbox");
  wrapper.unmount();
});
