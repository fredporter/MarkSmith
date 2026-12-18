import { expect, test, type Page, type Route } from "@playwright/test";

// uiHub (Dashboard at /): toggling tab orientation to vertical must not
// kill the main content column. Regression: Fred, 2026-12-18 —
// "on uihub tabs toggle is killing the main content" (content was 32px).
const reply = (route: Route, body: unknown) =>
  route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify(body) });

async function mockApi(page: Page, theme: string) {
  await page.route("**/api/**", async route => {
    const path = new URL(route.request().url()).pathname;
    if (!path.startsWith("/api/")) return route.continue();
    if (path === "/api/user/preferences")
      return reply(route, { preferences: { themeMode: theme, advancedView: false } });
    if (path === "/api/connections")
      return reply(route, { setup: { completed: true }, connections: [], collections: {} });
    if (path === "/api/ui-hub/cards")
      return reply(route, { cards: [], invalid: [], conflicts: [] });
    return reply(route, {});
  });
}

for (const [width, theme] of [[390, "light"], [1280, "dark"]] as const) {
  test(`uiHub vertical tabs keep main content at ${width}px in ${theme}`, async ({ page }) => {
    await page.setViewportSize({ width, height: 844 });
    await mockApi(page, theme);
    await page.goto("/");
    const content = page.locator(".surface__content").first();
    await expect(content).toBeVisible({ timeout: 20000 });
    await expect(page.getByRole("group", { name: "Installed Surfaces view" })).toBeVisible();

    const before = await content.boundingBox();
    expect(before).not.toBeNull();
    expect(before!.width).toBeGreaterThan(width * 0.6);

    await page.getByTitle("Switch to vertical tab layout").click();
    await expect(page.locator(".surface--tab-nav-vertical")).toBeVisible();

    const after = await content.boundingBox();
    expect(after, "content still has a box in vertical mode").not.toBeNull();
    // Main content must remain the dominant column, not crushed by the nav.
    expect(after!.width).toBeGreaterThan(width * 0.5);
    expect(after!.height).toBeGreaterThan(200);
    await expect(page.getByRole("group", { name: "Installed Surfaces view" })).toBeVisible();
    expect(await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth)).toBe(false);

    // Toggle back: horizontal restores full-width content.
    await page.getByTitle("Switch to horizontal tab layout").click();
    const restored = await content.boundingBox();
    expect(restored!.width).toBeGreaterThan(width * 0.6);
  });
}

test("uiHub vertical tabs with Finder sidebar open keep main content at 1280px", async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 844 });
  await mockApi(page, "light");
  await page.goto("/");
  const content = page.locator(".surface__content").first();
  await expect(content).toBeVisible({ timeout: 20000 });

  await page.getByTitle("Finder").click();
  await page.getByTitle("Switch to vertical tab layout").click();
  await expect(page.locator(".surface--tab-nav-vertical")).toBeVisible();

  const after = await content.boundingBox();
  expect(after).not.toBeNull();
  expect(after!.width).toBeGreaterThan(1280 * 0.4);
  expect(await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth)).toBe(false);
});
