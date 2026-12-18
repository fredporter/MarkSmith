import { expect, test, type Page, type Route } from '@playwright/test';

// Server surface geometry: Overview/Services/Logs/System Pages tabs, health
// only on Overview (no duplicate services/apps/activity sections), legacy
// tab=dashboard lands on Overview, no overflow phone + desktop, light/dark.
const reply = (route: Route, body: unknown) =>
  route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify(body) });

async function mockApi(page: Page, theme: string) {
  await page.route('**/api/**', async route => {
    const path = new URL(route.request().url()).pathname;
    if (!path.startsWith('/api/')) return route.continue();
    if (path === '/api/user/preferences') return reply(route, { preferences: { themeMode: theme, advancedView: false } });
    if (path === '/api/server/health') return reply(route, {
      services: [{ name: 'MarkSmith', status: 'up', port: 8484, uptime: 99, type: 'system', description: 'Backend' }],
      up: 1, degraded: 0, down: 0, health_pct: 100,
    });
    if (path === '/api/services') return reply(route, {
      services: [{ id: 'marksmith', name: 'MarkSmith', kind: 'service', description: 'Backend', status: 'up', port: 8484, type: 'system', actions: [], meta: {} }],
    });
    if (path === '/api/server/logs') return reply(route, { logs: [] });
    return reply(route, {});
  });
}

for (const [width, theme] of [[390, 'light'], [1280, 'dark']] as const) {
  test(`Server tabs at ${width}px in ${theme}`, async ({ page }) => {
    await page.setViewportSize({ width, height: 844 });
    await mockApi(page, theme);
    await page.goto('/server?tab=dashboard');
    await expect(page.getByRole('heading', { name: 'Server Overview' })).toBeVisible({ timeout: 20000 });
    await expect(page.getByText('Managed Endpoints')).toHaveCount(0);
    await expect(page.getByText('Apple Activity')).toHaveCount(0);
    for (const tab of ['Overview', 'Services', 'Logs', 'System Pages']) {
      await expect(page.getByRole('link', { name: tab, exact: true }).first()).toBeVisible();
    }
    expect(await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth)).toBe(false);

    await page.goto('/server?tab=services');
    await expect(page.getByRole('heading', { name: 'Services', exact: true })).toBeVisible({ timeout: 20000 });
    await expect(page.getByText('Connected apps and sync')).toHaveCount(0);

    await page.goto('/server?tab=system');
    await expect(page.getByRole('heading', { name: 'Server Overview' })).toBeVisible({ timeout: 20000 });
    await expect(page.getByText('System Healthy')).toBeVisible();
    await page.goto('/server?tab=pages');
    await expect(page.getByRole('heading', { name: 'System Pages' })).toBeVisible({ timeout: 20000 });
    await expect(page.getByText('Service Crash Recovery')).toBeVisible();
    expect(await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth)).toBe(false);
  });
}
