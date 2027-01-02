import { expect, test, type Page, type Route } from '@playwright/test';

// Mutually hidden lanes (Fred): Developer Mode ON shows dev tasks/queue
// only; OFF shows user tasks/queue only. Seeded with one of each so a leak
// in either direction fails by name.
const reply = (route: Route, body: unknown) =>
  route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify(body) });

const receipt = (kind: string, source_id: string, title: string) => ({
  kind, source_id, title, mission_id: null, raw_state: 'queued', bucket: 'queued',
  progress_pct: null, error: null, attempts: null, retry_safe: false,
  auto_retry: false, next_retry_at: null, result_ref: null, created_at: null,
  started_at: null, updated_at: '2026-12-27T00:00:00Z', completed_at: null, detail_url: null,
});

async function mockApi(page: Page, developer: boolean) {
  await page.route('**/api/**', async route => {
    const path = new URL(route.request().url()).pathname;
    if (!path.startsWith('/api/')) return route.continue();
    if (path === '/api/user/preferences') return reply(route, { preferences: { themeMode: 'light', advancedView: developer } });
    if (path === '/api/binder/list') return reply(route, {
      binders: [
        { id: 'fst', title: 'Fitzroy St Theatre', kind: 'mission', has_mission: true },
        { id: 'wizard', title: 'Wizard', kind: 'collection' },
      ],
      trashed_ids: [],
    });
    if (path === '/api/workflow/missions') return reply(route, { missions: [] });
    if (path === '/api/workflow/tasks') return reply(route, { tasks: [
      { id: 'user-1', title: 'Book venue for Baby Shark', status: 'todo', priority: 'medium', board: 'inbox', binder: 'fst', tags: [] },
      { id: 'dev-1', title: 'Fix MarkSmith queue filter', status: 'todo', priority: 'medium', board: 'inbox', binder: 'wizard', tags: [] },
    ] });
    if (path === '/api/workflow/lists') return reply(route, { boards: [] });
    if (path === '/api/queue') return reply(route, { jobs: [
      receipt('research', 'job-user', 'https://example.com/user-research'),
      receipt('sync', 'vault_sync', 'vault_sync'),
    ], count: 2 });
    if (path === '/api/workflows/runs') return reply(route, { runs: [
      { run_id: 'run-user', workflow_id: 'archive', workflow_name: 'User Archive Run', status: 'queued', started_at: '', finished_at: '', steps: [] },
      { run_id: 'run-dev', workflow_id: 'marksmith-nightly', workflow_name: 'MarkSmith Nightly Run', status: 'queued', started_at: '', finished_at: '', steps: [] },
    ], count: 2 });
    if (path === '/api/workflows') return reply(route, { workflows: [
      { id: 'archive', name: 'Archive', description: '', schedule: '', steps: [] },
      { id: 'marksmith-nightly', name: 'MarkSmith Nightly', description: '', schedule: '', steps: [] },
    ] });
    if (path === '/api/host/schedules') return reply(route, { schedules: [
      { schedule_id: 'sched-user', workflow_id: 'archive', kind: 'calendar', revision: 1, timezone: 'UTC', local_time: '20:00', delay_seconds: 0, enabled: true, planned: true, occurrences: [] },
      { schedule_id: 'sched-dev', workflow_id: 'marksmith-nightly', kind: 'calendar', revision: 1, timezone: 'UTC', local_time: '21:00', delay_seconds: 0, enabled: true, planned: true, occurrences: [] },
    ], count: 2 });
    if (path === '/api/connections') return reply(route, { setup: { completed: true }, connections: [], collections: {} });
    if (path.startsWith('/api/capabilities/')) return reply(route, { capability: 'workflow.run', ready: true, repair: [] });
    return reply(route, {});
  });
}

test('Developer Mode ON: queue and tasks show developer work only', async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 900 });
  await mockApi(page, true);
  await page.goto('/workflow?tab=queue&binder=wizard');
  await expect(page.getByText('Developer Queue')).toBeVisible({ timeout: 20000 });
  await expect(page.getByText('User Workflow')).toHaveCount(0);
  await expect(page.getByText('vault_sync').first()).toBeVisible();
  await expect(page.getByText('MarkSmith Nightly Run')).toBeVisible();
  await expect(page.getByText('sched-dev')).toBeVisible();
  await expect(page.getByText('Fix MarkSmith queue filter')).toBeVisible();
  // No User Workflow queue/tasks leak in.
  await expect(page.getByText('https://example.com/user-research')).toHaveCount(0);
  await expect(page.getByText('User Archive Run')).toHaveCount(0);
  await expect(page.getByText('sched-user')).toHaveCount(0);
  await expect(page.getByText('Book venue for Baby Shark')).toHaveCount(0);
  if (process.env.PROOF_DIR) await page.screenshot({ path: `${process.env.PROOF_DIR}/dev-mode-on-queue.png`, fullPage: true });

  await page.goto('/workflow?tab=kanban');
  await expect(page.getByText('Fix MarkSmith queue filter')).toBeVisible({ timeout: 20000 });
  await expect(page.getByText('Book venue for Baby Shark')).toHaveCount(0);
  if (process.env.PROOF_DIR) await page.screenshot({ path: `${process.env.PROOF_DIR}/dev-mode-on-tasks.png`, fullPage: true });
});

test('Developer Mode OFF: queue and tasks show user work only', async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 900 });
  await mockApi(page, false);
  await page.goto('/workflow?tab=queue&binder=fst');
  await expect(page.getByText('Workflow Queue')).toBeVisible({ timeout: 20000 });
  await expect(page.getByText('https://example.com/user-research')).toBeVisible();
  await expect(page.getByText('User Archive Run')).toBeVisible();
  await expect(page.getByText('sched-user')).toBeVisible();
  await expect(page.getByText('Book venue for Baby Shark')).toBeVisible();
  // No developer queue/tasks leak in.
  await expect(page.getByText('vault_sync')).toHaveCount(0);
  await expect(page.getByText('MarkSmith Nightly Run')).toHaveCount(0);
  await expect(page.getByText('sched-dev')).toHaveCount(0);
  await expect(page.getByText('Fix MarkSmith queue filter')).toHaveCount(0);
  if (process.env.PROOF_DIR) await page.screenshot({ path: `${process.env.PROOF_DIR}/dev-mode-off-queue.png`, fullPage: true });

  await page.goto('/workflow?tab=kanban');
  await expect(page.getByText('Book venue for Baby Shark')).toBeVisible({ timeout: 20000 });
  await expect(page.getByText('Fix MarkSmith queue filter')).toHaveCount(0);
  if (process.env.PROOF_DIR) await page.screenshot({ path: `${process.env.PROOF_DIR}/dev-mode-off-tasks.png`, fullPage: true });
});
