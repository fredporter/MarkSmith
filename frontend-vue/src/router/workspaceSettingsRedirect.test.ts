// @vitest-environment jsdom
import { beforeEach, expect, it } from "vitest";
import { router } from "./index";

// 2027 strip phase 1: FeedMaster / Space setup is hidden. Old workspace
// links land home or on Device Settings, never on the Space tab.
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
  "/feeds?section=space",
  "/feeds?section=social",
])("redirects disposed FeedMaster path %s home", async (path) => {
  await router.replace(path);
  expect(router.currentRoute.value.path).toBe("/");
});

it.each([
  "/system?tab=social-connect",
  "/system?tab=workspace-settings",
  "/system?tab=workspace",
  "/system?tab=space",
])("redirects hidden Space tab %s to Device Settings", async (path) => {
  await router.replace(path);
  expect(router.currentRoute.value.path).toBe("/system");
  expect(router.currentRoute.value.query.tab).toBe("preferences");
});
