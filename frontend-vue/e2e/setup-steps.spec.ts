import { expect, test, type Page, type Route } from '@playwright/test';

// Setup Steps: USX story-form template, one step per viewport,
// embedded in-page (never a new page), total steps in tab + heading.
const reply = (route: Route, body: unknown) =>
  route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify(body) });

async function mockApi(page: Page, theme: string) {
  await page.route('**/api/**', async route => {
    const path = new URL(route.request().url()).pathname;
    if (!path.startsWith('/api/')) return route.continue();
    if (path === '/api/user/preferences')
      return reply(route, { preferences: { themeMode: theme, advancedView: false } });
    if (path === '/api/setup-stories')
      return reply(route, {
        outstanding: [{
          id: 'feedmachine-fitzroysttheatre',
          title: 'Feedmachine / CogSend — Fitzroy St Theatre',
          workspace: 'fitzroysttheatre',
          missingSteps: [
            'Step 1: migrate encryption key to Snackbar',
            'Step 7: CogSend API key into Snackbar',
          ],
          steps: [
            { label: 'Step 1: migrate encryption key to Snackbar', kind: 'migrate-encryption-key', namespace: 'snackbar/feedmachine/fitzroysttheatre/app-encryption-key' },
            { label: 'Step 7: CogSend API key into Snackbar', kind: 'cogsend-api-key', namespace: 'snackbar/feedmachine/fitzroysttheatre/api-token' },
          ],
        }],
        count: 1,
        stepCount: 2,
      });
    if (path.startsWith('/api/setup-stories/')) return reply(route, { ok: true });
    if (path === '/api/connections')
      return reply(route, { setup: { completed: true }, connections: [], collections: {} });
    return reply(route, {});
  });
}

for (const [width, theme] of [[390, 'light'], [1280, 'dark']] as const) {
  test(`Setup Steps one step per viewport at ${width}px in ${theme}`, async ({ page, context }) => {
    await page.setViewportSize({ width, height: 844 });
    await mockApi(page, theme);
    await page.goto('/system?tab=setup');
    await expect(page.getByRole('heading', { name: 'Setup Steps', exact: true }))
      .toBeVisible({ timeout: 20000 });
    await expect(page.locator('.surface-tab-nav__label', { hasText: 'Setup' }).first()).toHaveText('Setup');
    await expect(page.getByText('2 steps to complete').first()).toBeVisible();
    await expect(page.getByText('Step 1: migrate encryption key to Snackbar').first())
      .toBeVisible();
    await expect(page.getByText('Step 7: CogSend API key into Snackbar')).toHaveCount(0);

    const panel = page.locator('.setup-steps');
    const box = await panel.boundingBox();
    expect(box).not.toBeNull();
    expect(box!.height).toBeGreaterThan(844 * 0.6);
    expect(box!.y + box!.height).toBeLessThanOrEqual(844 + 1);
    expect(await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth))
      .toBe(false);

    await expect(page.locator('iframe')).toHaveCount(0);
    await expect(page.getByText(/setup_story\.py|8489/)).toHaveCount(0);
    await expect(page.getByRole('button', { name: /Migrate to Snackbar/ })).toBeEnabled();
    await page.getByRole('button', { name: /Migrate to Snackbar/ }).click();
    await expect(page.getByText('Encryption key migrated to Snackbar and verified.'))
      .toBeVisible();
    expect(context.pages()).toHaveLength(1);

    await page.getByRole('button', { name: /Next/ }).click();
    await expect(page.getByText('Step 7: CogSend API key into Snackbar').first())
      .toBeVisible();
    await expect(page.getByText('Step 2 of 2 to complete')).toBeVisible();
    await page.locator('input[type="password"]').fill('cog_test');
    await page.getByRole('button', { name: /Save to Snackbar/ }).click();
    await expect(page.getByText('CogSend API key saved to Snackbar.')).toBeVisible();
    expect(context.pages()).toHaveLength(1);
  });
}
