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

it("orders the left column Reminders, Contacts, Notes, Mail, Messages, Calendar, Files, Applications, Install", async () => {
  expect(DEVICE_SECTIONS.map((s) => s.id)).toEqual([
    "lists",
    "contacts",
    "notes",
    "mail",
    "messages",
    "calendar",
    "files",
    "apps",
    "install",
  ]);
  const { wrapper } = await mountPanel();
  const buttons = wrapper.findAll(".device-panel__btn");
  expect(buttons.map((b) => b.get(".device-panel__label").text().trim())).toEqual([
    "Reminders",
    "Contacts",
    "Notes",
    "Mail",
    "Messages",
    "Calendar",
    "Files",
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
  expect(fallback.wrapper.find(".device-panel__btn--active .device-panel__label").text()).toBe("Reminders");
  expect(fallback.wrapper.find(".device-panel__intro").exists()).toBe(false);
  fallback.wrapper.unmount();
  wrapper.unmount();
});

it("selecting a section writes tab=device and the section to the query", async () => {
  const { router, wrapper } = await mountPanel();
  const notes = wrapper
    .findAll(".device-panel__btn")
    .find((b) => b.text().includes("Notes"))!;
  await notes.trigger("click");
  await flushPromises();
  expect(router.currentRoute.value.query.tab).toBe("device");
  expect(router.currentRoute.value.query.section).toBe("notes");
  expect(wrapper.find(".device-panel__btn--active .device-panel__label").text()).toBe("Notes");
  wrapper.unmount();
});

it("card/list view toggle switches the main-area record layout", async () => {
  const { wrapper } = await mountPanel({ section: "mail" });
  expect(wrapper.find(".device-panel__records--cards").exists()).toBe(true);
  expect(wrapper.find(".device-panel__header").exists()).toBe(false);
  expect(wrapper.find(".device-panel__intro").exists()).toBe(false);
  expect(wrapper.get('[aria-label="List view"]').classes()).toContain("device-panel__view-btn");
  expect(wrapper.get('[aria-label="Cards view"]').classes()).toContain("usx-btn--icon");
  await wrapper.get('[aria-label="List view"]').trigger("click");
  expect(wrapper.find(".device-panel__records--list").exists()).toBe(true);
  await wrapper.get('[aria-label="Cards view"]').trigger("click");
  expect(wrapper.find(".device-panel__records--cards").exists()).toBe(true);
  wrapper.unmount();
});
