import { expect, test, type Page, type Route } from '@playwright/test';

// Snackbar surface geometry: status-card dashboard, no Logs tab (Server only),
// no horizontal overflow at phone and desktop widths, light and dark.
const reply = (route: Route, body: unknown) =>
  route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify(body) });

async function mockApi(page: Page, theme: string) {
  await page.route('**/api/**', async route => {
    const path = new URL(route.request().url()).pathname;
    if (!path.startsWith('/api/')) return route.continue();
    if (path === '/api/user/preferences') return reply(route, { preferences: { themeMode: theme, advancedView: false } });
    if (path === '/api/registry') return reply(route, {
      skills: { device: [], workflow: [], dev: [] },
      snacks: [
        { id: 'snackbar-popcorn-menu', title: 'SnackShack menu', status: 'live' },
        { id: 'snackbar-secret-store', title: 'Secret Store', status: 'live' },
      ],
      schedules: [{ id: 'clipboard_maintenance', title: 'Clipboard', lane: 'snack', schedule: '04:30 daily' }],
      secretStore: { status: 'broker verified' },
    });
    if (path === '/api/snackbar/device-sync-points') return reply(route, {
      workspaces: [], collections: [{ slug: 'fst', enabled: false }],
      sync_points: [{ kind: 'contacts', label: 'Contacts', count: 1858, last_sync: '2026-12-18T10:38:54Z', status: 'live', per_binder: {} }],
    });
    if (path === '/api/snackbar/sync') return reply(route, { connections: [] });
    return reply(route, {});
  });
}

for (const [width, theme] of [[390, 'light'], [1280, 'dark']] as const) {
  test(`Snackbar dashboard status cards at ${width}px in ${theme}`, async ({ page }) => {
    await page.setViewportSize({ width, height: 844 });
    await mockApi(page, theme);
    await page.goto('/snackbar');
    for (const title of ['Sync', 'SnackShack menu', 'Secret Store', 'Routines']) {
      await expect(page.getByRole('heading', { name: title, exact: true })).toBeVisible({ timeout: 20000 });
    }
    await expect(page.getByText('Logs', { exact: true })).toHaveCount(0);
    await expect(page.getByText('Thunderbird')).toHaveCount(0);
    await expect(page.getByText('Cloud Office')).toHaveCount(0);
    const cards = page.locator('.snackbar-status__card');
    await expect(cards).toHaveCount(4);
    for (let i = 0; i < 4; i++) {
      const box = await cards.nth(i).boundingBox();
      expect(box).not.toBeNull();
      expect(box!.x).toBeGreaterThanOrEqual(0);
      expect(box!.x + box!.width).toBeLessThanOrEqual(width + 1);
    }
    expect(await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth)).toBe(false);
  });
}
