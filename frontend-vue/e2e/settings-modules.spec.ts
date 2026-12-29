import { expect, test, type Page, type Route } from '@playwright/test';

// Settings > Modules: card per installed repo, on/off toggle, core guard.
// Separate from uiHub main navigation; geometry phone + desktop.
const reply = (route: Route, body: unknown) =>
  route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify(body) });

const cards = [
  { id: 'marksmith', name: 'MarkSmith', repo: 'fredporter/MarkSmith', role: 'vault/binder companion', path: '/Users/fredbook/Code/MarkSmith', branch: 'main', head: 'abc1234', kind: 'core', enabled: true, toggleable: false, status: 'running', warning: 'Core: cannot be turned off from inside MarkSmith.' },
  { id: 'snackbar', name: 'SnackMachine', repo: 'fredporter/Snackbar', role: 'Apple sync, secrets', path: '/Users/fredbook/Code/Snackbar', branch: 'main', head: 'def5678', kind: 'optional', enabled: true, toggleable: true, status: 'installed', warning: 'Secret broker and device sync unavailable while off.' },
  { id: 'wp-operations', name: 'wp-operations', repo: 'fredporter/wp-operations', role: 'manual-only WordPress dev engine/dashboard', path: '/Users/fredbook/Code/wp-operations', branch: 'main', head: '1234abc', kind: 'optional', enabled: true, toggleable: true, status: 'installed', warning: '' },
];

async function mockApi(page: Page, theme: string) {
  let wpEnabled = true;
  await page.route('**/api/**', async route => {
    const path = new URL(route.request().url()).pathname;
    if (!path.startsWith('/api/')) return route.continue();
    if (path === '/api/user/preferences')
      return reply(route, { preferences: { themeMode: theme, advancedView: false } });
    if (path === '/api/setup-stories')
      return reply(route, { outstanding: [], count: 0, stepCount: 0 });
    if (path === '/api/modules')
      return reply(route, { modules: cards, count: cards.length });
    if (path === '/api/modules/wp-operations') {
      wpEnabled = JSON.parse(route.request().postData() || '{}').enabled;
      return reply(route, { ok: true, module: { ...cards[2], enabled: wpEnabled, status: wpEnabled ? 'installed' : 'disabled' } });
    }
    return reply(route, {});
  });
}

for (const [width, theme] of [[390, 'light'], [1280, 'dark']] as const) {
  test(`Settings Modules cards + toggle at ${width}px in ${theme}`, async ({ page }) => {
    await page.setViewportSize({ width, height: 844 });
    await mockApi(page, theme);
    await page.goto('/system?tab=modules');
    await expect(page.getByRole('heading', { name: 'Module Config', exact: true }))
      .toBeVisible({ timeout: 20000 });
    await expect(page.locator('.surface-tab-nav__label', { hasText: 'Module Config' }).first())
      .toHaveText('Module Config');
    await expect(page.locator('.modules__card')).toHaveCount(3);
    await expect(page.getByText('cannot be turned off')).toBeVisible();
    await expect(page.getByLabel('Enable MarkSmith module')).toBeDisabled();

    const geometry = await page.evaluate(() =>
      [...document.querySelectorAll('.modules__card')].map(el => {
        const rect = el.getBoundingClientRect();
        const toggle = el.querySelector('.modules__toggle')!.getBoundingClientRect();
        return { width: rect.width, height: rect.height,
                 toggleInside: toggle.left >= rect.left && toggle.right <= rect.right + 1 };
      }));
    for (const card of geometry) {
      expect(card.width).toBeGreaterThan(0);
      expect(card.height).toBeGreaterThan(0);
      expect(card.toggleInside).toBe(true);
    }
    expect(await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth))
      .toBe(false);

    await page.getByLabel('Enable wp-operations module').uncheck();
    await expect(page.getByText('wp-operations off.')).toBeVisible();
    await expect(page.getByText('Module off — dependent')).toBeVisible();
    await page.getByLabel('Enable wp-operations module').check();
    await expect(page.getByText('wp-operations on.')).toBeVisible();
  });
}
