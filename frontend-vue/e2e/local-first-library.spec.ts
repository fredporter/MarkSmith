import { test, expect } from "@playwright/test";

/**
 * [119a9] local-first library — intercepted-fixture browser verification.
 *
 * No live accounts, staging or network data: every `/api/*` call behind
 * the four plan routes is fulfilled from local fixtures (K06/n01
 * precedent). Proves each route renders its owning surface and, for
 * `/ucode-plus`, that the Simulated NFC tap resolves through the
 * intercepted tap endpoint and displays the waypoint receipt. Live
 * desktop evidence remains a separate operator pass (plan Q7).
 */
const IDENTITY = {
  authenticated: true,
  active_profile_id: "profile-user-1",
  active_profile: { role: "wizard" },
  profiles: [{ id: "profile-user-1", role: "wizard" }],
};

const TAP_RECEIPT = {
  event_id: "evt-e2e-1",
  outcome: "success",
  waypoint_ref: "urn:uds:fixture:generic:waypoint-oakhaven-01",
  authorised_resource_refs: ["urn:uds:fixture:generic:binder-oakhaven-tomb"],
  registered_position: { lat: -31.9505, lon: 115.8605 },
  replayed: false,
  spool_receipt: "tap-receipt-e2e",
};

async function interceptApis(page: import("@playwright/test").Page) {
  await page.route("**/api/*", async (route) => {
    if (route.request().resourceType() !== "fetch" && route.request().resourceType() !== "xhr") {
      return route.continue();
    }
    const url = route.request().url();
    const reply = (body: unknown, status = 200) =>
      route.fulfill({ status, contentType: "application/json", body: JSON.stringify(body) });
    if (url.includes("/api/identity/me")) return reply(IDENTITY);
    if (url.includes("/api/spatial/tap")) return reply(TAP_RECEIPT);
    if (url.includes("/api/library/stats")) {
      return reply({ total_entries: 3, by_source: { user: 3 }, status: "ok" });
    }
    if (url.includes("/api/library/references/search")) {
      return reply({ query: "", filters: {}, count: 0, results: [] });
    }
    if (url.includes("/api/library/references/rebuild")) return reply({ entries: 0 });
    if (url.includes("/api/library/search")) {
      return reply({ query: "", count: 0, results: [] });
    }
    if (url.includes("/api/library/workspaces")) return reply({ workspaces: [] });
    if (url.includes("/api/feed/query")) return reply({ activities: [], items: [] });
    if (url.includes("/api/feed/sources")) return reply({ sources: [] });
    if (url.includes("/api/feed/rules")) return reply({ rules: [], proposals: [] });
    if (url.includes("/api/connections/records")) return reply({ records: [] });
    if (url.includes("/api/connections")) {
      return reply({ connections: [], setup: {}, counts: {}, records: [], duplicates: [], conflicts: [] });
    }
    if (url.includes("/api/binder/list")) return reply({ binders: [] });
    if (url.includes("/api/apps")) return reply({ platform: "macos" });
    return reply({});
  });
}

test("documentation renders the local wiki reader shell", async ({ page }) => {
  await interceptApis(page);
  await page.goto("/documentation");
  await expect(page.locator("body")).toContainText(/Documentation|Library|Wiki/i);
});

test("feeds tab renders the feeds surface", async ({ page }) => {
  await interceptApis(page);
  await page.goto("/workflow?tab=feeds");
  await expect(page.locator("body")).toContainText(/Feed/i);
});

test("binder tab renders without a page error", async ({ page }) => {
  await interceptApis(page);
  const errors: string[] = [];
  page.on("pageerror", (error) => errors.push(error.message));
  await page.goto("/workflow?tab=binder");
  await expect(page.locator("body")).toContainText(/Binder/i);
  expect(errors).toEqual([]);
});

test("simulated NFC tap resolves the Oakhaven waypoint", async ({ page }) => {
  await interceptApis(page);
  await page.goto("/ucode-plus");
  const summary = page.getByText("Simulated NFC tap");
  await summary.click();
  await page.getByRole("button", { name: /Simulate tap/ }).click();
  await expect(page.getByText("Tap resolved")).toBeVisible();
  await expect(page.getByText("urn:uds:fixture:generic:waypoint-oakhaven-01")).toBeVisible();
  await expect(
    page.getByText("urn:uds:fixture:generic:binder-oakhaven-tomb"),
  ).toBeVisible();
});
