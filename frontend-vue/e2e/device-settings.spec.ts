import { expect, test, type Page, type Route } from '@playwright/test';

// Device Settings geometry: no empty cards. The unresolved LocalAssistantPanel
// wrapper rendered as a blank box between Device Settings and Capability
// Readiness; every settings card must carry visible content, phone + desktop.
const reply = (route: Route, body: unknown) =>
  route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify(body) });

async function mockApi(page: Page, theme: string) {
  await page.route('**/api/**', async route => {
    const path = new URL(route.request().url()).pathname;
    if (!path.startsWith('/api/')) return route.continue();
    if (path === '/api/user/preferences') return reply(route, { preferences: { themeMode: theme, advancedView: false } });
    return reply(route, {});
  });
}

for (const [width, theme] of [[390, 'light'], [1280, 'dark']] as const) {
  test(`Device Settings has no empty box at ${width}px in ${theme}`, async ({ page }) => {
    const warnings: string[] = [];
    page.on('console', message => warnings.push(message.text()));
    await page.setViewportSize({ width, height: 844 });
    await mockApi(page, theme);
    await page.goto('/system?tab=preferences');
    await expect(page.getByRole('heading', { name: 'Device Settings' })).toBeVisible({ timeout: 20000 });
    await expect(page.getByRole('heading', { name: 'Capability Readiness' })).toBeVisible();

    const cards = await page.evaluate(() =>
      [...document.querySelectorAll('.settings-grid > .settings-card')].map(el => {
        const rect = el.getBoundingClientRect();
        return { width: rect.width, height: rect.height, text: (el as HTMLElement).innerText.trim() };
      }));
    expect(cards.length).toBeGreaterThan(0);
    for (const card of cards) {
      expect(card.width).toBeGreaterThan(0);
      expect(card.height).toBeGreaterThan(0);
      expect(card.text.length).toBeGreaterThan(0);
    }
    expect(warnings.some(text => text.includes('Failed to resolve component: LocalAssistantPanel'))).toBe(false);
    expect(await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth)).toBe(false);
  });
}
