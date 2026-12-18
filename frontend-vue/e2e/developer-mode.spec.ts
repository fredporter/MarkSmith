import { expect, test, type Page, type Route } from '@playwright/test';

// Developer Mode swap: same profile, Wizard workspace content.
// Off = User Workflow/Mission Control; on = Dev Flow + Dev Skills.
const reply = (route: Route, body: unknown) =>
  route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify(body) });

async function mockApi(page: Page, developer: boolean, theme: string) {
  await page.route('**/api/**', async route => {
    const path = new URL(route.request().url()).pathname;
    if (!path.startsWith('/api/')) return route.continue();
    if (path === '/api/user/preferences') return reply(route, { preferences: { themeMode: theme, advancedView: developer } });
    if (path === '/api/registry') return reply(route, { skills: { device: [], workflow: [{ id: 'knowledge-curation', owner: 'Workflow' }], dev: [{ id: 'usx-recipe', owner: 'Wizard' }] } });
    if (path === '/api/binder/list') return reply(route, { binders: [], trashed_ids: [] });
    if (path === '/api/workflow/missions') return reply(route, { missions: [] });
    if (path === '/api/workflow/tasks') return reply(route, { tasks: [] });
    if (path === '/api/workflow/lists') return reply(route, { boards: [] });
    if (path === '/api/connections') return reply(route, { setup: { completed: true }, connections: [], collections: {} });
    return reply(route, {});
  });
}

for (const [width, theme] of [[390, 'light'], [1280, 'dark']] as const) {
  test(`Developer Mode swaps Workflow content at ${width}px in ${theme}`, async ({ page }) => {
    await page.setViewportSize({ width, height: 844 });
    await mockApi(page, true, theme);
    await page.goto('/workflow?tab=mission-control');
    await expect(page.getByRole('heading', { name: 'Dev Flow', exact: true })).toBeVisible({ timeout: 20000 });
    await expect(page.getByText(/profile unchanged/)).toBeVisible();
    await page.goto('/workflow?tab=skills');
    await expect(page.getByRole('heading', { name: 'Dev Skills', exact: true })).toBeVisible({ timeout: 20000 });
    await expect(page.getByText('usx-recipe')).toBeVisible();
    expect(await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth)).toBe(false);
  });
  test(`User mode keeps Mission Control at ${width}px in ${theme}`, async ({ page }) => {
    await page.setViewportSize({ width, height: 844 });
    await mockApi(page, false, theme);
    await page.goto('/workflow?tab=mission-control');
    await expect(page.getByRole('heading', { name: 'Mission Control', exact: true })).toBeVisible({ timeout: 20000 });
    await expect(page.getByRole('heading', { name: 'Dev Flow', exact: true })).toHaveCount(0);
  });
}
