import { expect, test, type Page, type Route } from '@playwright/test';

// Feedmachine owns dispatch + interests; MarkSmith frontend must call the
// canonical /api/feedmachine/* routes, never the legacy aliases kept for
// stored links/assets. Geometry is asserted on the rendered surfaces.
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
const plan = { state: 'ready', reason: '', items: [{ url: 'https://example.com/feed', label: 'Example', relevance: 80, tags: ['#garden'] }], skipped: [] };

async function mockApi(page: Page, theme: string, seen: string[]) {
  await page.route('**/api/**', async route => {
    const request = route.request();
    const path = new URL(request.url()).pathname;
    if (!path.startsWith('/api/')) return route.continue();
    seen.push(request.method() + ' ' + path);
    if (path === '/api/user/preferences') return reply(route, { preferences: { themeMode: theme } });
    if (path === '/api/feedmachine/dispatch/token/fixture-token') return reply(route, {
      status: 'active',
      dispatch: { id: 'disp_fixture', title: 'Feedmachine Dispatch', lead_text: 'Canonical route', mode_default: 'card' },
      story_markdown: '# Welcome\n\nCanonical Feedmachine route.\n\n---\n\n? [ ] Attend / Yes / No',
    });
    if (path === '/api/feedmachine/dispatch/rsvp/fixture-token') return reply(route, { status: 'success', burned: false });
    if (path === '/api/feedmachine/interests') return reply(route, {
      preferences: prefs, plan,
      limits: { cadences: ['manual', 'daily', 'weekly'], max_sources: 25, max_keywords: 20, budgets: prefs.budgets },
    });
    if (path === '/api/binder/list') return reply(route, { binders: [{ id: 'garden', title: 'Garden', kind: 'collection', has_mission: false, mission: null }], trashed_ids: [] });
    if (path === '/api/workflow/missions') return reply(route, { missions: [] });
    if (path === '/api/workflow/tasks') return reply(route, { tasks: [] });
    if (path === '/api/workflow/lists') return reply(route, { boards: [] });
    if (path === '/api/feed/query') return reply(route, { activities: [] });
    if (path === '/api/feed/sources') return reply(route, { sources: [] });
    if (path === '/api/feed/rules') return reply(route, { rules: [] });
    if (path === '/api/connections') return reply(route, { setup: { completed: true }, connections: [], collections: {} });
    if (path.includes('/capabilities')) return reply(route, { ready: true, repair: [] });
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
  test('dispatch story uses Feedmachine route at ' + width + 'px in ' + theme, async ({ page }) => {
    const seen: string[] = [];
    await page.setViewportSize({ width, height: 844 });
    await mockApi(page, theme, seen);
    await page.goto('/p/fixture-token');
    await expect(page.getByRole('heading', { name: 'Feedmachine Dispatch' })).toBeVisible({ timeout: 20000 });
    await expect(page.locator('.dispatch-card')).toBeVisible();
    const card = await page.locator('.dispatch-card').boundingBox();
    expect(card).not.toBeNull();
    expect(card!.x).toBeGreaterThanOrEqual(0);
    expect(card!.x + card!.width).toBeLessThanOrEqual(width + 1);
    expect(seen).toContain('GET /api/feedmachine/dispatch/token/fixture-token');
    expect(seen.some(item => item.includes('/api/dispatch/'))).toBe(false);
    await expectNoOverflow(page, width);
  });

  test('interests in Feeds uses Feedmachine route at ' + width + 'px in ' + theme, async ({ page }) => {
    const seen: string[] = [];
    await page.setViewportSize({ width, height: 844 });
    await mockApi(page, theme, seen);
    await page.goto('/feeds?section=interests');
    await expect(page).toHaveURL(/\/feeds\?section=interests/);
    await expect(page.getByRole('heading', { name: 'Interest digest' })).toBeVisible({ timeout: 20000 });
    const panel = page.locator('.interests-settings');
    await expect(panel).toContainText('Example');
    const box = await panel.boundingBox();
    expect(box).not.toBeNull();
    expect(box!.x).toBeGreaterThanOrEqual(0);
    expect(box!.x + box!.width).toBeLessThanOrEqual(width + 1);
    expect(seen).toContain('GET /api/feedmachine/interests');
    expect(seen.some(item => item.includes('/api/profile/interests'))).toBe(false);
    await expectNoOverflow(page, width);
  });
}
