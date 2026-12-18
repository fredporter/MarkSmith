import { expect, test, type Page, type Route } from '@playwright/test';

// Mission Control lists only binders configured with a Goal/Mission;
// collection binders stay out. Geometry checked at phone + desktop widths.
const reply = (route: Route, body: unknown) =>
  route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify(body) });

async function mockApi(page: Page, theme: string) {
  const binders = [
    { id: 'launch', title: 'Launch', kind: 'mission', has_mission: true,
      mission: { title: 'Launch', goal: 'Ship it' } },
    { id: 'notes', title: 'Reference Notes', kind: 'collection', has_mission: false, mission: null },
  ];
  await page.route('**/api/**', async route => {
    const path = new URL(route.request().url()).pathname;
    if (!path.startsWith('/api/')) return route.continue();
    if (path === '/api/user/preferences') return reply(route, { preferences: { themeMode: theme } });
    if (path === '/api/binder/list') return reply(route, { binders, trashed_ids: [] });
    if (path === '/api/workflow/missions') return reply(route, { missions: [] });
    if (path === '/api/workflow/tasks') return reply(route, { tasks: [] });
    if (path === '/api/workflow/lists') return reply(route, { boards: [] });
    if (path === '/api/connections') return reply(route, { setup: { completed: true }, connections: [], collections: {} });
    return reply(route, {});
  });
}

for (const [width, theme] of [[390, 'light'], [1280, 'dark']] as const) {
  test(`Mission Control lists mission binders only at ${width}px in ${theme}`, async ({ page }) => {
    await page.setViewportSize({ width, height: 844 });
    await mockApi(page, theme);
    await page.goto('/workflow?tab=mission-control');
    await expect(page.getByRole('heading', { name: 'Mission Control', exact: true })).toBeVisible();
    const missions = page.locator('.mission-binders');
    await expect(missions.getByRole('heading', { name: 'Launch' })).toBeVisible({ timeout: 20000 });
    await expect(missions.getByText('Reference Notes')).toHaveCount(0);
    const select = page.locator('.usx-top-row select[aria-label="Mission"]');
    await expect(select.locator('option')).toHaveCount(2); // placeholder + Launch only
    const box = await missions.boundingBox();
    expect(box).not.toBeNull();
    expect(box!.x + box!.width).toBeLessThanOrEqual(width + 1);
    expect(await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth)).toBe(false);
  });
}
