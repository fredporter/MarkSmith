// @vitest-environment jsdom
import { flushPromises, mount } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { useSnackbarOpsStore } from "../../../stores/snackbarOps";
import SnackbarSnacksPanel from "./SnackbarSnacksPanel.vue";

/**
 * The Snacks run path mirrors Skills/Routines (S2 of the 1506c7d rework): a
 * confirmation-required snack is gated by a visible in-panel tick instead of
 * the blocking `window.confirm` dialog — the reported "tick box not working"
 * fault in an iframe/preview context.
 */
let pinia = createPinia();

beforeEach(() => {
  localStorage.clear();
  pinia = createPinia();
  setActivePinia(pinia);
});

afterEach(() => {
  vi.unstubAllGlobals();
});

function seedSnacks() {
  const store = useSnackbarOpsStore();
  store.executables = [
    {
      id: "guarded_snack",
      name: "Guarded Snack",
      category: "maintenance",
      description: "Needs confirmation.",
      kind: "snack",
      icon: "restaurant_menu",
      enabled: true,
      requires_confirmation: true,
      actions: [],
    },
    {
      id: "plain_snack",
      name: "Plain Snack",
      category: "general",
      description: "Runs immediately.",
      kind: "snack",
      icon: "restaurant_menu",
      enabled: true,
      requires_confirmation: false,
      actions: [],
    },
  ] as never;
  return store;
}

async function mountSnacks() {
  const wrapper = mount(SnackbarSnacksPanel, {
    global: { plugins: [pinia] },
  });
  await flushPromises();
  return wrapper;
}

function snackRow(wrapper: Awaited<ReturnType<typeof mountSnacks>>, name: string) {
  const row = wrapper.findAll(".snack-card").find((card) => card.text().includes(name));
  if (!row) throw new Error(`${name} card not rendered`);
  return row;
}

function triggerButton(row: ReturnType<typeof snackRow>) {
  const button = row.findAll("button").find((b) => b.text().includes("Trigger Now"));
  if (!button) throw new Error("Trigger Now button not rendered");
  return button;
}

it("renders the Cards view by default with a List alternative", async () => {
  seedSnacks();
  vi.stubGlobal("fetch", vi.fn(async () => new Response("{}", { status: 200 })));
  const wrapper = await mountSnacks();
  expect(wrapper.findAll(".snack-card")).toHaveLength(2);
  expect(wrapper.find(".server-table-wrap").exists()).toBe(false);
  await wrapper.get('button[aria-label="List view"]').trigger("click");
  expect(wrapper.find(".server-table-wrap").exists()).toBe(true);
  expect(wrapper.findAll(".snack-card")).toHaveLength(0);
});

it("keeps Trigger Now disabled until the confirmation tick is set", async () => {
  seedSnacks();
  const fetchMock = vi.fn(async () => new Response("{}", { status: 200 }));
  vi.stubGlobal("fetch", fetchMock);
  const confirmSpy = vi.spyOn(window, "confirm").mockReturnValue(true);

  const wrapper = await mountSnacks();
  const row = snackRow(wrapper, "Guarded Snack");
  const trigger = triggerButton(row);
  expect((trigger.element as HTMLButtonElement).disabled).toBe(true);

  await row.get(".exe-confirm input").setValue(true);
  expect((trigger!.element as HTMLButtonElement).disabled).toBe(false);
  expect(confirmSpy).not.toHaveBeenCalled();

  const plainRow = snackRow(wrapper, "Plain Snack");
  expect(plainRow.find(".exe-confirm").exists()).toBe(false);
  const plainTrigger = triggerButton(plainRow);
  expect((plainTrigger.element as HTMLButtonElement).disabled).toBe(false);
});

it("POSTs once with x-ucore-confirm when ticked, then clears the tick", async () => {
  seedSnacks();
  const fetchMock = vi.fn(async (_url: string, _init?: RequestInit) =>
    new Response(JSON.stringify({ success: true }), {
      status: 200,
      headers: { "Content-Type": "application/json" },
    }),
  );
  vi.stubGlobal("fetch", fetchMock);

  const wrapper = await mountSnacks();
  const row = snackRow(wrapper, "Guarded Snack");
  await row.get(".exe-confirm input").setValue(true);
  await triggerButton(row).trigger("click");
  await flushPromises();

  const runCall = fetchMock.mock.calls.find(([url]) =>
    String(url).includes("/api/executables/guarded_snack/run"),
  );
  expect(runCall).toBeTruthy();
  const headers = (runCall![1] as RequestInit).headers as Record<string, string>;
  expect(headers["x-ucore-confirm"]).toBe("true");
  expect(
    (row.get(".exe-confirm input").element as HTMLInputElement).checked,
  ).toBe(false);
});

it("surfaces a refusal status and body verbatim", async () => {
  seedSnacks();
  const fetchMock = vi.fn(async () =>
    new Response("Forbidden: local administrator required", { status: 403 }),
  );
  vi.stubGlobal("fetch", fetchMock);

  const wrapper = await mountSnacks();
  const row = snackRow(wrapper, "Guarded Snack");
  await row.get(".exe-confirm input").setValue(true);
  await triggerButton(row).trigger("click");
  await flushPromises();

  expect(wrapper.text()).toContain("HTTP 403");
  expect(wrapper.text()).toContain("Forbidden: local administrator required");
});

it("consolidates registry snacks and installed snacks into one list, no Roundtable or Scheduled work", async () => {
  seedSnacks();
  vi.stubGlobal("fetch", vi.fn(async (url: string) =>
    String(url).includes("/api/registry")
      ? new Response(JSON.stringify({ snacks: [{ id: "apple-notes", title: "Apple Notes", kind: "apple-sync", detail: "Notes sync point.", status: "planned" }] }), { status: 200 })
      : new Response("{}", { status: 200 })));
  const wrapper = await mountSnacks();
  expect(wrapper.findAll(".snack-card")).toHaveLength(3);
  expect(wrapper.text()).toContain("Apple Notes");
  expect(wrapper.text()).not.toContain("Roundtable models");
  expect(wrapper.text()).not.toContain("Scheduled work");
  expect(wrapper.findAll("h3")).toHaveLength(1);
});
