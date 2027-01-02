// @vitest-environment jsdom
import { flushPromises, mount } from "@vue/test-utils";
import { createPinia } from "pinia";
import { createMemoryHistory, createRouter } from "vue-router";
import { afterEach, expect, it, vi } from "vitest";
import DashboardSurface from "./DashboardSurface.vue";

afterEach(() => {
  vi.unstubAllGlobals();
});

it("shows a simple vault and editor home without the hub card matrix", async () => {
  vi.stubGlobal(
    "fetch",
    vi.fn(async () =>
      new Response(JSON.stringify({ setup: { completed: true } }), {
        status: 200,
        headers: { "Content-Type": "application/json" },
      }),
    ),
  );
  const pinia = createPinia();
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [{ path: "/", component: DashboardSurface }],
  });
  await router.push("/");
  await router.isReady();
  const wrapper = mount(DashboardSurface, {
    global: { plugins: [pinia, router] },
  });
  await flushPromises();
  expect(wrapper.text()).toContain("Vault");
  expect(wrapper.text()).toContain("Editor");
  expect(wrapper.text()).toContain("Documentation");
  expect(wrapper.html()).not.toContain("card-matrix");
  expect(wrapper.find("[aria-label='Installed cards that need attention']").exists()).toBe(false);
});
