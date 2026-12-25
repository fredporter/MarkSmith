import { expect, test } from "@playwright/test";

// The chat overlay was removed. Workflow skills replaced the Format Smith
// assistant tab, and /assistant redirects home.
for (const width of [1280, 390]) {
  test(`Workflow skills stay usable at ${width}px`, async ({ page }, testInfo) => {
    await page.setViewportSize({ width, height: 844 });
    await page.route("**/api/health", route => route.fulfill({ json: { status: "ok" } }));
    await page.route("**/api/**", async route => {
      const path = new URL(route.request().url()).pathname;
      if (!path.startsWith("/api/") || path === "/api/health") { await route.fallback(); return; }
      const json = path === "/api/connections"
        ? { setup: { completed: true }, connections: [], collections: {} }
        : path === "/api/user/preferences"
          ? { preferences: { themeMode: "light" } }
          : path === "/api/skills"
            ? { skills: [{ id: "attach_context", name: "Attach Context", description: "Attach notes", owner: "uCore", category: "writing", lane: "everyday", risk: "read", lifecycle: "read", enabled: true }] }
            : {};
      await route.fulfill({ json });
    });
    await page.goto("/workflow?tab=skills");
    await expect(page.getByText("Workflow Skills")).toBeVisible();
    await expect(page.getByRole("button", { name: "Open assistant" })).toHaveCount(0);
    await page.screenshot({ animations: "disabled", path: testInfo.outputPath("format-smith.png") });
  });
}

test("the retired assistant route returns home", async ({ page }) => {
  await page.route("**/api/**", async route => {
    const path = new URL(route.request().url()).pathname;
    if (!path.startsWith("/api/")) { await route.fallback(); return; }
    const json = path === "/api/connections"
      ? { setup: { completed: true }, connections: [], collections: {} }
      : {};
    await route.fulfill({ json });
  });
  await page.goto("/assistant");
  await expect(page).toHaveURL(/\/?$/);
  await expect(page.getByRole("button", { name: "Open assistant" })).toHaveCount(0);
  await expect(page.getByRole("textbox", { name: "OK Assistant" })).toHaveCount(0);
});
