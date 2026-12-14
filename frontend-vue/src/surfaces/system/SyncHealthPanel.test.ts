// @vitest-environment jsdom
import { flushPromises, mount } from "@vue/test-utils";
import { afterEach, expect, it, vi } from "vitest";
import SyncHealthPanel from "./SyncHealthPanel.vue";

const push = vi.fn();
vi.mock("vue-router", () => ({ useRouter: () => ({ push }) }));

afterEach(() => { vi.unstubAllGlobals(); push.mockClear(); });

it("shows held reason, free space and recovery from the platform snapshot", async () => {
  vi.stubGlobal("fetch", vi.fn(async (url: string) => {
    if (String(url).includes("notifications")) return Response.json({ notifications: [] });
    return Response.json({ platform: { status: "blocked", held_reason: "free_space:device:0", job_held: true, available_space: { target_free_bytes: 2048 }, archive_growth: { history_bytes: 1024 }, recovery_status: { fixity_status: "verified" } } });
  }));
  const wrapper = mount(SyncHealthPanel);
  await flushPromises();
  expect(wrapper.text()).toContain("free_space:device:0");
  expect(wrapper.text()).toContain("verified");
  expect(wrapper.text()).toContain("No failed or blocked sync jobs.");
  wrapper.unmount();
});

it("falls back to the System page when the deep-link target expired", async () => {
  const items = [{ id: "n1", workflow: "p1", reason: "remote_offline", state: "open", deep_link: "/api/archive-sync/runs/run-9" }];
  vi.stubGlobal("fetch", vi.fn(async (url: string) => {
    if (String(url).endsWith("/link")) return Response.json({ notification_id: "n1", deep_link: "/system" });
    if (String(url).includes("notifications")) return Response.json({ notifications: items });
    return Response.json({ platform: {} });
  }));
  const wrapper = mount(SyncHealthPanel);
  await flushPromises();
  await wrapper.get(".sync-health-item .usx-btn").trigger("click");
  await flushPromises();
  expect(push).toHaveBeenCalledWith("/system");
  wrapper.unmount();
});
