// @vitest-environment jsdom
import { beforeEach, expect, it } from "vitest";
import { router } from "./index";

// Entry 55 (Fred, 2026-12-25): Feedmachine workspace settings render in
// place under System > Workspace; every old Feedmachine workspace link
// redirects there instead of showing a duplicate settings surface.
beforeEach(async () => {
  await router.replace("/");
});

it.each([
  "/feeds?section=workspaces",
  "/feeds?section=workspace",
  "/feeds?section=workspace-settings",
  "/feeds?section=social-connect",
  "/feeds?tab=workspace-settings",
  "/feedmachine?section=workspace-settings",
  "/system?tab=social-connect",
  "/system?tab=workspace-settings",
])("redirects %s to System > Workspace", async (path) => {
  await router.replace(path);
  expect(router.currentRoute.value.path).toBe("/system");
  expect(router.currentRoute.value.query.tab).toBe("workspace");
});

it("keeps other query context and the hash through the redirect", async () => {
  await router.replace("/feeds?section=workspace-settings&binder=garden#social-local");
  expect(router.currentRoute.value.path).toBe("/system");
  expect(router.currentRoute.value.query).toEqual({ binder: "garden", tab: "workspace" });
  expect(router.currentRoute.value.hash).toBe("#social-local");
});

it("leaves the other Feedmachine sections where they are", async () => {
  await router.replace("/feeds?section=social");
  expect(router.currentRoute.value.path).toBe("/feeds");
  expect(router.currentRoute.value.query.section).toBe("social");
});
