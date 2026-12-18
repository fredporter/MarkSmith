import { expect, test, type Page, type Route } from '@playwright/test';

// Editor is a first-class Workflow tab again: visible with nothing open,
// and the uiHub Editor card route (/workflow?tab=editor) lands on a
// layout where the workspace tree and authoring pane share the width
// without crushing each other or overflowing the viewport.

const reply = (route: Route, body: unknown) =>
  route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify(body) });

async function mockApi(page: Page, theme: string) {
  await page.route('**/api/**', async route => {
    const path = new URL(route.request().url()).pathname;
    if (!path.startsWith('/api/')) return route.continue();
    if (path === '/api/user/preferences') return reply(route, { preferences: { themeMode: theme } });
    if (path === '/api/binder/list') return reply(route, { binders: [], trashed_ids: [] });
    if (path === '/api/workflow/missions') return reply(route, { missions: [] });
    if (path === '/api/workflow/tasks') return reply(route, { tasks: [] });
    if (path === '/api/workflow/lists') return reply(route, { boards: [] });
    if (path === '/api/editor/workspace') return reply(route, { tree: [{ id: 'notes', name: 'Notes', type: 'folder', path: 'Notes', children: [{ id: 'notes/welcome.md', name: 'welcome.md', type: 'file', path: 'Notes/welcome.md' }] }] });
    if (path === '/api/connections') return reply(route, { setup: { completed: true }, connections: [], collections: {} });
    if (path.includes('/capabilities')) return reply(route, { ready: true, repair: [] });
    if (path === '/api/queue') return reply(route, { jobs: [] });
    if (path === '/api/host/schedules') return reply(route, { schedules: [] });
    return reply(route, {});
  });
}

for (const [width, theme] of [[390, 'light'], [1280, 'dark']] as const) {
  test(`Editor tab and card-route layout at ${width}px in ${theme}`, async ({ page }) => {
    await page.setViewportSize({ width, height: 844 });
    await mockApi(page, theme);

    // Tab is present in Workflow navigation with nothing open, and opens Editor.
    await page.goto('/workflow?tab=mission-control');
    await expect(page.locator('html')).toHaveAttribute('data-theme', theme);
    const editorTab = page.getByRole('link', { name: 'Editor', exact: true });
    await expect(editorTab.first()).toBeVisible({ timeout: 20000 });
    await editorTab.first().click();
    await expect(page).toHaveURL(/tab=editor/);

    // The uiHub Editor card route, cold: tree + authoring pane, no overflow.
    await page.goto('/workflow?tab=editor');
    const tree = page.locator('.workflow-workspace-tree');
    const pane = page.locator('.authoring-recipe-wrapper');
    await expect(pane).toBeVisible({ timeout: 20000 });
    await expect(tree).toHaveCount(1);
    expect(await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth)).toBe(false);

    const paneBox = await pane.boundingBox();
    expect(paneBox).not.toBeNull();
    expect(paneBox!.width).toBeGreaterThan(width * 0.4);
    expect(paneBox!.x + paneBox!.width).toBeLessThanOrEqual(width + 1);

    if (width > 900) {
      // Desktop: tree sits beside the pane, neither crushed.
      const treeBox = await tree.boundingBox();
      expect(treeBox).not.toBeNull();
      expect(treeBox!.width).toBeGreaterThan(180);
      expect(treeBox!.x + treeBox!.width).toBeLessThanOrEqual(paneBox!.x + 1);
    } else {
      // Mobile: tree is a drawer behind the Browse files toggle.
      await expect(page.getByRole('button', { name: 'Browse files' })).toBeVisible();
    }
  });
}
