import { expect, test, type Page, type Route } from '@playwright/test';

// Dashboard bundled inside the binder: rendered at the top of the binder
// view from the binder's own config + operating files. Geometry at
// phone + desktop widths, light + dark.
const reply = (route: Route, body: unknown) =>
  route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify(body) });

async function mockApi(page: Page, theme: string) {
  await page.route('**/api/**', async route => {
    const path = new URL(route.request().url()).pathname;
    if (!path.startsWith('/api/')) return route.continue();
    if (path === '/api/user/preferences') return reply(route, { preferences: { themeMode: theme } });
    if (path === '/api/binder/list')
      return reply(route, { binders: [{ id: 'fst', title: 'Fitzroy St Theatre' }], trashed_ids: [] });
    if (path === '/api/binder/fst/dashboard')
      return reply(route, {
        dashboard: {
          title: 'FST dashboard', enabled: true, bundled: true,
          widgets: ['shows', 'tasks', 'forecast', 'documents', 'contacts', 'imports'],
          shows: [{ name: 'Grindr The Opera', detail: 'Melbourne from 22 Jan' }],
          tasks: { open: 2, done: 1, next: ['First task'] },
          contacts: { count: 4 },
          documents: { count: 297, recent: [{ title: 'Forecast', filename: 'f.md' }] },
          forecast: { latest: { title: 'Seven-Day Forecast', filename: 'f.md' } },
          imports: { count: 3, latest: 'sales.csv' },
        },
      });
    if (path === '/api/binder/fst')
      return reply(route, {
        binder: {
          metadata: { id: 'fst', title: 'Fitzroy St Theatre', state: 'ingesting' },
          brief: '', draft: '', requirements: [], sources: [], plan: [],
          evidence: [], decisions: [], editions: [], documents: [],
        },
      });
    if (path === '/api/workflow/missions') return reply(route, { missions: [] });
    if (path === '/api/workflow/tasks') return reply(route, { tasks: [] });
    if (path === '/api/workflow/lists') return reply(route, { boards: [] });
    if (path === '/api/connections')
      return reply(route, { setup: { completed: true }, connections: [], collections: {} });
    return reply(route, {});
  });
}

for (const [width, theme] of [[390, 'light'], [1280, 'dark']] as const) {
  test(`Binder dashboard inside binder at ${width}px in ${theme}`, async ({ page }) => {
    await page.setViewportSize({ width, height: 844 });
    await mockApi(page, theme);
    await page.goto('/workflow?tab=binder&binder=fst');
    const dashboard = page.locator('.binder-dashboard');
    await expect(dashboard.getByRole('heading', { name: /FST dashboard/ }))
      .toBeVisible({ timeout: 20000 });
    await expect(dashboard.getByText('Bundled in this binder')).toBeVisible();
    await expect(dashboard.getByText('Grindr The Opera')).toBeVisible();
    await expect(dashboard.getByText('2 open · 1 done')).toBeVisible();
    await expect(dashboard.getByText('Seven-Day Forecast')).toBeVisible();
    const box = await dashboard.boundingBox();
    expect(box).not.toBeNull();
    expect(box!.x + box!.width).toBeLessThanOrEqual(width + 1);
    const cards = await dashboard.locator('.binder-dashboard__card').all();
    expect(cards.length).toBe(6);
    for (const card of cards) {
      const cardBox = await card.boundingBox();
      expect(cardBox!.x + cardBox!.width).toBeLessThanOrEqual(width + 1);
    }
    expect(await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth))
      .toBe(false);
  });
}
