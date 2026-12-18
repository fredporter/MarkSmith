import { expect, test, type Page, type Route } from '@playwright/test';

// Feedmachine surface geometry proof: tabs visible, section switching works,
// no horizontal overflow at 390px light and 1280px dark. Social lives here
// now — the uiHub dashboard tab and bare /social both redirect in.
const layouts = [[390, 'light'], [1280, 'dark']] as const;
const reply = (route: Route, body: unknown, status = 200) =>
  route.fulfill({ status, contentType: 'application/json', body: JSON.stringify(body) });

const prefs = {
  schema: 'ucore-interest-digest/1', enabled: true, paused: false,
  cadence: 'manual', relevance_threshold: 50, keywords: ['#garden'],
  sources: [{ url: 'https://example.com/feed', label: 'Example', enabled: true, keywords: ['#garden'] }],
  binder: 'garden', vault_layer: 'user',
  budgets: { max_items_per_run: 10, max_time_seconds_per_run: 300, max_storage_bytes: 10485760, max_network_bytes_per_run: 5242880 },
  last_run_at: null, last_run_job_ids: [],
};
const workspace = {
  name: 'fredporter', account_id: 'a'.repeat(32), worker: 'usocialfeed-fredporter',
  url: 'https://usocialfeed-fredporter.example.workers.dev', profile: '',
  has_key: true, has_api_key: true, vault: 'vault/fredporter',
  feed: { title: 'Fred Porter', description: 'Social feed', language: 'en', tags: [], cta: { label: '', url: '' } },
  feed_url: '/api/system/social/workspaces/fredporter/feed.json',
};

async function mockApi(page: Page, theme: string) {
  await page.route('**/api/**', async route => {
    const path = new URL(route.request().url()).pathname;
    if (!path.startsWith('/api/')) return route.continue();
    if (path === '/api/user/preferences') return reply(route, { preferences: { themeMode: theme } });
    if (path === '/api/feedmachine/interests') return reply(route, {
      preferences: prefs,
      plan: { state: 'ready', reason: '', items: [], skipped: [] },
      limits: { cadences: ['manual', 'daily', 'weekly'], max_sources: 25, max_keywords: 20, budgets: prefs.budgets },
    });
    if (path === '/api/feedmachine/dispatch/by-binder/garden') return reply(route, {
      dispatches: [{
        id: 'disp_1', title: 'Garden Party', token: 'fixture-token',
        mode_default: 'card', created_at: '2026-12-18T00:00:00Z',
        expires_at: null, views_count: 3,
      }],
    });
    if (path === '/api/system/social/workspaces') return reply(route, { workspaces: [workspace] });
    if (path.endsWith('/media')) return reply(route, { items: [], warning: '' });
    if (path.endsWith('/feed')) return reply(route, { workspace, feed: workspace.feed, items: [], slots: [] });
    if (path.endsWith('/connections')) return reply(route, { connections: [] });
    if (path === '/api/feed/query') return reply(route, { activities: [] });
    if (path === '/api/feed/sources') return reply(route, { sources: [] });
    if (path === '/api/feed/rules') return reply(route, { count: 0, rules: [] });
    if (path === '/api/connections') return reply(route, { setup: { completed: true }, connections: [], collections: {} });
    if (path === '/api/binder/list') return reply(route, { binders: [{ id: 'garden', title: 'Garden' }], trashed_ids: [] });
    if (path.startsWith('/api/workflow/')) return reply(route, { missions: [], tasks: [], boards: [] });
    if (path.includes('/capabilities')) return reply(route, { ready: true, repair: [] });
    if (path.includes('ui-hub')) return reply(route, { cards: [], invalid: [], conflicts: [] });
    return reply(route, {});
  });
}

async function expectNoOverflow(page: Page, width: number) {
  expect(await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth)).toBe(false);
  const box = await page.locator('body').boundingBox();
  expect(box).not.toBeNull();
  expect(box!.x + box!.width).toBeLessThanOrEqual(width + 1);
}

for (const [width, theme] of layouts) {
  test(`Feedmachine tabs and sections at ${width}px in ${theme}`, async ({ page }) => {
    await page.setViewportSize({ width, height: 844 });
    await mockApi(page, theme);
    await page.goto('/feeds');
    await expect(page).toHaveURL(/\/feeds$/);
    await expect(page.getByRole('heading', { name: 'Feedmachine', exact: true })).toBeVisible({ timeout: 20000 });
    for (const label of ['Feeds', 'Interests', 'Workspaces', 'Social', 'Dispatch']) {
      await expect(page.locator('.surface-tab-nav__link', { hasText: label })).toBeAttached();
    }
    await expect(page.getByRole('heading', { name: 'Feeds', exact: true })).toBeVisible();
    await expectNoOverflow(page, width);

    await page.locator('.surface-tab-nav__link', { hasText: 'Interests' }).click();
    await expect(page).toHaveURL(/section=interests/);
    await expect(page.getByRole('heading', { name: 'Interest digest' })).toBeVisible({ timeout: 20000 });
    await expectNoOverflow(page, width);

    await page.locator('.surface-tab-nav__link', { hasText: 'Workspaces' }).click();
    await expect(page).toHaveURL(/section=workspaces/);
    await expect(page.getByText('fitzroysttheatre')).toBeVisible();
    await expect(page.getByText('wizard', { exact: true })).toBeVisible();
    await expectNoOverflow(page, width);

    await page.locator('.surface-tab-nav__link', { hasText: 'Social' }).click();
    await expect(page).toHaveURL(/section=social/);
    await expect(page.getByRole('heading', { name: 'Social carousel' })).toBeVisible();
    await expect(page.locator('.feedmachine-carousel__slides li')).toHaveCount(12);
    await expect(page.getByRole('heading', { name: 'Social', exact: true })).toBeVisible({ timeout: 20000 });
    await expectNoOverflow(page, width);

    await page.locator('.surface-tab-nav__link', { hasText: 'Dispatch' }).click();
    await expect(page).toHaveURL(/section=dispatch/);
    await expect(page.getByRole('heading', { name: 'Dispatch stories' })).toBeVisible();
    await page.getByLabel('Mission / binder id').fill('garden');
    await page.getByRole('button', { name: 'Load dispatches' }).click();
    await expect(page.getByText('Garden Party')).toBeVisible({ timeout: 20000 });
    await expectNoOverflow(page, width);
  });

  test(`legacy social and feeds links land in Feedmachine at ${width}px in ${theme}`, async ({ page }) => {
    await page.setViewportSize({ width, height: 844 });
    await mockApi(page, theme);

    await page.goto('/social');
    await expect(page).toHaveURL(/\/feeds\?section=social/);
    await expect(page.getByRole('heading', { name: 'Social carousel' })).toBeVisible({ timeout: 20000 });

    await page.goto('/?tab=social');
    await expect(page).toHaveURL(/\/feeds\?section=social/);

    await page.goto('/feeds?section=workspace-settings');
    await expect(page.getByText('fitzroysttheatre')).toBeVisible({ timeout: 20000 });

    await page.goto('/workflow?tab=feeds&binder=garden');
    await expect(page).toHaveURL(/\/feeds\?binder=garden/);
    await expect(page.getByRole('heading', { name: 'Feeds', exact: true })).toBeVisible({ timeout: 20000 });
    await expectNoOverflow(page, width);
  });
}
