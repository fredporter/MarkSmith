import { expect, test, type Page, type Route } from '@playwright/test';

// Setup Steps: USX story-form template, one step per viewport,
// embedded in-page (never a new page), total steps in tab + heading.
const reply = (route: Route, body: unknown) =>
  route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify(body) });

const allSteps = [
  { label: 'Migrate encryption key to Snackbar', kind: 'migrate-encryption-key', namespace: 'snackbar/feedmachine/fitzroysttheatre/app-encryption-key' },
  { label: 'CogSend API key into Snackbar', kind: 'cogsend-api-key', namespace: 'snackbar/feedmachine/fitzroysttheatre/api-token' },
];

async function mockApi(page: Page, theme: string) {
  let migrated = false;
  await page.route('**/api/**', async route => {
    const path = new URL(route.request().url()).pathname;
    if (!path.startsWith('/api/')) return route.continue();
    if (path === '/api/user/preferences')
      return reply(route, { preferences: { themeMode: theme, advancedView: false } });
    if (path === '/api/setup-stories') {
      const steps = migrated ? allSteps.slice(1) : allSteps;
      return reply(route, {
        outstanding: [{
          id: 'feedmachine-fitzroysttheatre',
          title: 'Feedmachine / CogSend — Fitzroy St Theatre',
          workspace: 'fitzroysttheatre',
          missingSteps: steps.map(step => step.label),
          steps,
        }],
        count: 1,
        stepCount: steps.length,
      });
    }
    if (path.startsWith('/api/setup-stories/')) {
      if (path.endsWith('/migrate-encryption-key')) migrated = true;
      return reply(route, { ok: true });
    }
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
    await expect(page.getByText('Migrate encryption key to Snackbar').first())
      .toBeVisible();
    await expect(page.getByText('CogSend API key into Snackbar')).toHaveCount(0);
    await expect(page.getByText(/Step \d+:/)).toHaveCount(0);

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

    // Navigation must not stick on the last step.
    await page.getByRole('button', { name: /Next/ }).click();
    await expect(page.getByText('CogSend API key into Snackbar').first())
      .toBeVisible();
    await expect(page.getByText('Step 2 of 2 to complete')).toBeVisible();
    await page.getByRole('button', { name: /Previous/ }).click();
    await expect(page.getByText('Migrate encryption key to Snackbar').first())
      .toBeVisible();
    await expect(page.getByText('Step 1 of 2 to complete')).toBeVisible();
    // Exactly one slide in the DOM: leaving slides must not stack up.
    await expect(page.locator('.story-wizard__slide')).toHaveCount(1);

    await page.getByRole('button', { name: /Migrate to Snackbar/ }).click();
    await expect(page.getByText('Encryption key migrated to Snackbar and verified.'))
      .toBeVisible();
    expect(context.pages()).toHaveLength(1);

    // Remaining step renumbers to 1 of 1 and shows immediately.
    await expect(page.getByText('CogSend API key into Snackbar').first())
      .toBeVisible();
    await expect(page.getByText('1 step to complete').first()).toBeVisible();
    await expect(page.getByText('Step 1 of 1 to complete')).toBeVisible();
    await expect(page.getByText(/Step \d+:/)).toHaveCount(0);
    const cogsendLink = page.getByRole('link', { name: /Open CogSend Settings/ });
    await expect(cogsendLink).toBeVisible();
    await expect(cogsendLink).toHaveAttribute('href', 'https://usocial.fitzroysttheatre.workers.dev/');
    await expect(cogsendLink).toHaveAttribute('target', '_blank');
    // Field and button never overlap; one highlight line on entry.
    const keyInput = page.locator('input[type="password"]');
    await keyInput.focus();
    const geometry = await page.evaluate(() => {
      const box = (sel: string) => document.querySelector(sel)!.getBoundingClientRect();
      const field = box('.setup-steps__field');
      const input = box('.setup-steps__field input');
      const button = box('.setup-steps__step > button');
      const cs = getComputedStyle(document.querySelector('.setup-steps__field input')!);
      return { fieldBottom: field.bottom, inputBottom: input.bottom, buttonTop: button.top, outlineStyle: cs.outlineStyle, boxShadow: cs.boxShadow };
    });
    expect(geometry.inputBottom).toBeLessThanOrEqual(geometry.fieldBottom + 1);
    expect(geometry.buttonTop - geometry.inputBottom).toBeGreaterThanOrEqual(8);
    expect(geometry.outlineStyle).toBe('none');
    expect(geometry.boxShadow).toBe('none');
    await keyInput.fill('cog_test');
    await page.getByRole('button', { name: /Save to Snackbar/ }).click();
    await expect(page.getByText('CogSend API key saved to Snackbar.')).toBeVisible();
    expect(context.pages()).toHaveLength(1);
  });
}
