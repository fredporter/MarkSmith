// @vitest-environment jsdom
import { beforeEach, expect, it } from "vitest";
import { router } from "./index";
import { isStrip2027HiddenPath } from "./strip2027";

beforeEach(async () => {
  await router.replace("/");
});

it.each([
  "/feeds",
  "/social",
  "/social/setup",
  "/google",
  "/dreamscape",
  "/bitchat",
  "/groovebox",
  "/homenook",
  "/sonic",
  "/ucode",
  "/snackbar",
])("redirects disposed path %s home", async (path) => {
  expect(isStrip2027HiddenPath(path)).toBe(true);
  await router.replace(path);
  expect(router.currentRoute.value.path).toBe("/");
});

it("keeps vault, workflow, documentation and publish reachable", async () => {
  for (const path of ["/vault", "/workflow", "/documentation", "/publish"]) {
    expect(isStrip2027HiddenPath(path)).toBe(false);
    await router.replace(path);
    expect(router.currentRoute.value.path).toBe(path);
  }
});

it("sends /workflow?tab=publish to the canonical /publish route", async () => {
  await router.replace("/workflow?tab=publish");
  expect(router.currentRoute.value.path).toBe("/publish");
});
