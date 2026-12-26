import { expect, test, type Page, type Route } from '@playwright/test';

// Intercept API requests so browser tests use only the test fixtures.
// Re-pointed after the Workflow surface evolved: Mission Story opens from
// New Mission on Mission Control, Binder rename lives in the Missions tab,
// the task list is WorkflowTaskList, opening a task hides the workspace
// tree, and Feeds live on the Feedmachine route.

const layouts = [1280, 548, 390].flatMap(width => (['light', 'dark'] as const).map(theme => [width, theme] as const));

const promotedActivity = { id: 42, title: 'Choose seeds', type: 'signal', source: 'fixture', content: 'Compare the seed varieties.', timestamp: '2026-11-15T00:00:00Z' };

const reply = (route: Route, status: number, body: unknown) =>
  route.fulfill({ status, contentType: 'application/json', body: JSON.stringify(body) });

type FixtureState = {
  binders: Array<{ id: string; title: string; has_mission?: boolean }>;
  binderTitle: string;
  missions: any[];
  tasks: any[];
  lists: Array<{ name: string; count: number }>;
  runs: any[];
  promoted: boolean;
  failRename: boolean;
  failTasks: boolean;
  hold: boolean;
  gate: Promise<void>;
  release: () => void;
};

function fixtureState(): FixtureState {
  let release: () => void = () => {};
  const gate = new Promise<void>(resolve => { release = resolve; });
  return {
    binders: [], binderTitle: 'Garden', missions: [], tasks: [],
    lists: [], runs: [], promoted: false,
    failRename: false, failTasks: false, hold: false, gate, release,
  };
}

async function mockApi(page: Page, theme: string, state: FixtureState) {
  await page.route('**/api/**', async route => {
    const request = route.request();
    const path = new URL(request.url()).pathname;
    if (!path.startsWith('/api/')) return route.continue();
    // The theme read must answer so the layout can settle; everything else
    // stays in flight until the busy state has been observed.
    if (state.hold && path !== '/api/user/preferences') await state.gate;
    if (path === '/api/user/preferences') return reply(route, 200, { preferences: { themeMode: theme } });
    if (path === '/api/binder/list') return reply(route, 200, { binders: state.binders, trashed_ids: [] });
    if (path === '/api/binder/create' && request.method() === 'POST') {
      const body = request.postDataJSON();
      state.binders.push({ id: body.id, title: body.title });
      return reply(route, 200, { success: true, binder: { id: body.id, title: body.title } });
    }
    if (path === '/api/binder/garden/title' && request.method() === 'PATCH') {
      if (state.failRename) {
        state.failRename = false;
        return reply(route, 503, { error: 'Fixture save unavailable' });
      }
      state.binderTitle = request.postDataJSON().title;
      const binder = state.binders.find(item => item.id === 'garden');
      if (binder) binder.title = state.binderTitle;
      return reply(route, 200, { success: true, binder: { id: 'garden', title: state.binderTitle } });
    }
    if (/^\/api\/binder\/[^/]+$/.test(path) && request.method() === 'GET') {
      const id = path.split('/').pop()!;
      const binder = state.binders.find(item => item.id === id);
      return reply(route, 200, {
        binder: {
          id, title: binder?.title || state.binderTitle,
          metadata: { state: 'draft_brief' }, draft: 'Fixture draft',
          draft_sha256: 'fixture-hash', documents: [], requirements: [], sources: [],
          brief: 'Fixture brief', created_at: '2026-11-15T00:00:00Z',
        },
      });
    }
    if (path === '/api/workflow/missions') {
      if (request.method() === 'POST') {
        const body = request.postDataJSON();
        const mission = { id: 'mission-fixture', title: body.title, status: 'active', binder: body.binder || '' };
        state.missions.push(mission);
        return reply(route, 200, { mission });
      }
      return reply(route, 200, { missions: state.missions });
    }
    if (path === '/api/workflow/tasks') {
      if (request.method() === 'POST') {
        const body = request.postDataJSON();
        const task = { ...body, id: 'task-fixture', status: 'todo', priority: 'medium', tags: [], source: 'user' };
        state.tasks.push(task);
        return reply(route, 200, { updated: task });
      }
      if (state.failTasks) return reply(route, 503, { error: 'Fixture tasks unavailable' });
      if (state.promoted) {
        return reply(route, 200, { tasks: [{ ...promotedActivity, id: 'feed-42', mission: 'mission-fixture', binder: 'garden', board: 'inbox', description: promotedActivity.content, status: 'todo', tags: [] }] });
      }
      return reply(route, 200, { tasks: state.tasks });
    }
    if (path === '/api/workflow/lists') return reply(route, 200, { boards: state.lists });
    if (path === '/api/workflows') return reply(route, 200, { workflows: [] });
    if (path === '/api/workflows/runs') return reply(route, 200, { runs: state.runs });
    if (path === '/api/feed/query') return reply(route, 200, { activities: state.promoted ? [] : [promotedActivity] });
    if (path === '/api/feed/promote') {
      expect(request.postDataJSON()).toEqual({ activity_id: 42, binder: 'garden', mission: 'mission-fixture' });
      state.promoted = true;
      return reply(route, 200, { task_id: 'feed-42', binder: 'garden' });
    }
    if (path === '/api/connections') return reply(route, 200, { setup: { completed: true }, connections: [], collections: {} });
    if (path.includes('/capabilities')) return reply(route, 200, { ready: true, repair: [] });
    if (path === '/api/queue') return reply(route, 200, { jobs: [] });
    if (path === '/api/host/schedules') return reply(route, 200, { schedules: [] });
    return reply(route, 200, {});
  });
}

const noOverflow = async (page: Page) =>
  expect(await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth)).toBe(false);
for (const [width, theme] of layouts) {
  test(`shared Binder navigation and Editor at ${width}px in ${theme}`, async ({ page }) => {
    await page.setViewportSize({ width, height: 844 });
    const state = fixtureState();
    state.binders = [{ id: 'garden', title: 'Garden' }];
    state.tasks = [{ id: 'fixture-task', title: 'Plan planting', board: 'apple-family', binder: 'garden', status: 'todo', priority: 'medium', tags: [], body: 'Keep source links', source: 'user' }];
    state.lists = [{ name: 'apple-family', count: 1 }];
    state.failRename = true;
    await mockApi(page, theme, state);
    await page.goto('/workflow?tab=binder&binder=garden');
    await expect(page.getByRole('heading', { name: 'Missions', exact: true })).toBeVisible({ timeout: 20000 });
    await expect(page.locator('html')).toHaveAttribute('data-theme', theme);
    await expect(page.getByLabel('Current mission')).toContainText('Garden');
    await page.getByRole('button', { name: /Rename Mission/ }).click();
    await page.getByLabel('Mission name').fill('Spring garden');
    await page.getByRole('button', { name: 'Save name' }).click();
    await expect(page.getByRole('alert')).toHaveText('Fixture save unavailable');
    await expect(page.getByLabel('Mission name')).toHaveValue('Spring garden');
    await page.getByRole('button', { name: 'Save name' }).click();
    await expect(page.getByLabel('Current mission')).toContainText('Spring garden');
    await expect(page).toHaveURL(/binder=garden/);
    await page.reload();
    await expect(page.getByLabel('Current mission')).toContainText('Spring garden', { timeout: 20000 });
    await expect(page.getByRole('button', { name: /^Plan planting/ })).toBeVisible();
    await page.getByRole('button', { name: /^Plan planting/ }).click();
    const reader = page.getByRole('dialog', { name: 'Task Prose Reader' });
    await expect(reader.getByRole('heading', { name: 'Plan planting', exact: true })).toBeVisible();
    await expect(page).toHaveURL(/tab=binder/);
    await reader.getByLabel('Edit task').click();
    await expect(reader.getByRole('textbox', { name: 'Task text' })).toBeVisible();
    await noOverflow(page);
  });
}
for (const [width, theme] of layouts) {
  test(`objective leads a task into Queue at ${width}px in ${theme}`, async ({ page }) => {
    await page.setViewportSize({ width, height: 844 });
    const state = fixtureState();
    await mockApi(page, theme, state);
    await page.goto('/workflow?tab=mission-control');
    await expect(page.locator('html')).toHaveAttribute('data-theme', theme);
    await expect(page.getByRole('heading', { name: 'Mission Control', exact: true })).toBeVisible();
    await page.locator('.mission-dashboard').getByRole('button', { name: 'New Mission', exact: true }).click();
    await page.getByLabel('Research question or objective').fill('Plan a garden');
    const next = page.locator('.story-wizard__nav-btn--primary');
    await next.click();
    await next.click();
    await next.click();
    await page.getByLabel('What should the mission deliver?').fill('A planting plan');
    await page.getByLabel('Tasks, one per line').fill('Choose seeds');
    await next.click();
    await page.getByRole('button', { name: 'Create mission' }).click();
    await expect(page.getByText('Mission created.')).toBeVisible({ timeout: 20000 });
    expect(state.tasks).toHaveLength(1);
    expect(state.tasks[0].mission).toBe('mission-fixture');
    await page.goto('/workflow?tab=queue&mission=mission-fixture');
    await expect(page.getByRole('region', { name: 'Mission task queue' })).toContainText('Choose seeds', { timeout: 20000 });
    await noOverflow(page);
  });
}
// Empty, busy, error and keyboard states across the shared Workflow vocabulary.
for (const [width, theme] of layouts) {
  test(`shared Workflow states at ${width}px in ${theme}`, async ({ page }) => {
    await page.setViewportSize({ width, height: 844 });
    const state = fixtureState();
    state.hold = true;
    await mockApi(page, theme, state);
    await page.goto('/workflow?tab=mission-control');
    await expect(page.locator('html')).toHaveAttribute('data-theme', theme);
    await expect(page.getByRole('heading', { name: 'Mission Control', exact: true })).toBeVisible();
    await page.locator('.mission-dashboard').getByRole('button', { name: 'New Mission', exact: true }).click();
    const question = page.getByLabel('Research question or objective');
    await question.focus();
    await expect(question).toBeFocused();
    state.hold = false;
    state.release();
    await question.fill('Plan a garden');
    await noOverflow(page);
    state.failTasks = true;
    await page.goto('/workflow?tab=tasks&binder=garden');
    await page.getByRole('button', { name: 'Kanban view' }).click();
    const error = page.locator('.wf-state--error').first();
    await expect(error).toBeVisible({ timeout: 15000 });
    await expect(error).toContainText('503');
    state.failTasks = false;
    await error.getByRole('button', { name: 'Retry' }).click();
    await expect(page.locator('.wf-state--error')).toHaveCount(0);
    await noOverflow(page);
    await page.goto('/workflow?tab=queue');
    await expect(page.getByRole('heading', { name: 'Workflow Queue', exact: true })).toBeVisible({ timeout: 20000 });
    await expect(page.getByText('No workflow runs yet.')).toBeVisible();
    await expect(page.getByText('No reviewed schedules.')).toBeVisible();
    const refresh = page.getByRole('button', { name: 'Refresh queue' });
    await refresh.focus();
    await expect(refresh).toBeFocused();
    await page.keyboard.press('Enter');
    await expect(page.getByRole('heading', { name: 'Workflow Queue', exact: true })).toBeVisible();
    await noOverflow(page);
    await page.goto('/workflow?tab=editor');
    await expect(page.locator('.workflow-panel--editor')).toBeVisible({ timeout: 20000 });
    await expect(page.locator('.workflow-workspace-tree')).toHaveCount(1);
    await noOverflow(page);
  });
}
test('a promoted feed opens in Editor and appears in its mission queue', async ({ page }) => {
  const state = fixtureState();
  state.binders = [{ id: 'garden', title: 'Garden' }];
  state.missions = [{ id: 'mission-fixture', title: 'Plan a garden', status: 'active', binder: 'garden' }];
  state.lists = [{ name: 'inbox', count: 0 }];
  state.runs = [{ run_id: 'run-fixture', workflow_name: 'Seed inventory', status: 'completed' }];
  await mockApi(page, 'light', state);
  await page.goto('/feeds?binder=garden&mission=mission-fixture');
  await expect(page.getByRole('heading', { name: 'Feeds', exact: true })).toBeVisible({ timeout: 10000 });
  await page.getByRole('button', { name: 'Add to tasks', exact: true }).click();
  await page.getByRole('link', { name: 'Open task', exact: true }).click();
  await expect(page).toHaveURL(/task=feed-42/);
  await expect(page).toHaveURL(/binder=garden/);
  await expect(page).toHaveURL(/mission=mission-fixture/);
  await expect(page.getByText(promotedActivity.content, { exact: true }).first()).toBeVisible();
  await page.goto('/workflow?tab=queue&binder=garden&mission=mission-fixture');
  await expect(page.getByRole('region', { name: 'Mission task queue' })).toContainText('Choose seeds', { timeout: 20000 });
  await expect(page.getByRole('region', { name: 'Workflow runs' })).toContainText('Seed inventory');
});

for (const theme of ['light', 'dark']) {
  test(`USX header and Inbox grid in ${theme}`, async ({ page }) => {
    const state = fixtureState();
    state.missions = [{ id: 'garden', title: 'Plan the community garden '.repeat(6) }];
    await mockApi(page, theme, state);
    for (const tab of ['mission-control', 'automation', 'tasks']) {
      await page.goto('/workflow?tab=' + tab);
      const row = page.locator('.usx-top-row').first();
      await expect(row).toBeVisible();
      await expect(page.locator('html')).toHaveAttribute('data-theme', theme);
      if (tab === 'mission-control') {
        await expect(row.getByRole('combobox', { name: 'Mission' })).toBeVisible();
        const inbox = page.locator('.snackbar-inbox');
        await expect(inbox.getByRole('heading')).toHaveCount(1);
        await expect(inbox.locator('header').getByRole('button', { name: /Refresh/ })).toBeVisible();
      }
      if (tab === 'automation') await expect(row.locator('.usx-top-row__description')).toHaveCount(0);
      for (const width of [360, 390, 647, 768, 1200, 1280]) {
        await page.setViewportSize({ width, height: 844 });
        if (tab === 'mission-control') {
          for (const pair of ['.usx-top-row select, .usx-top-row .list-card-toggle', '.snackbar-inbox header h3, .snackbar-inbox header button']) {
            const centers = await page.locator(pair).evaluateAll(nodes => nodes.map(node => {
              const box = node.getBoundingClientRect();
              return box.top + box.height / 2;
            }));
            expect(centers).toHaveLength(2);
            expect(Math.abs(centers[0] - centers[1]), pair + ' at ' + width).toBeLessThanOrEqual(1);
          }
        }
        const issues = await row.evaluate(header => {
          const controls = header.querySelectorAll('h2, select, .usx-top-row__actions, .list-card-toggle');
          return [...controls].filter(el => {
            const rect = el.getBoundingClientRect();
            return !rect.width || rect.right > innerWidth || el.scrollWidth > el.clientWidth + 1;
          }).map(el => el.className);
        });
        expect(issues, tab + ' at ' + width).toEqual([]);
      }
    }
  });
}

for (const width of [360, 1200]) {
  test(`Mission actions at ${width}px`, async ({ page }) => {
    await page.setViewportSize({ width, height: 844 });
    await mockApi(page, 'light', fixtureState());
    const url = '/workflow?tab=mission-control';
    await page.goto(url);
    const dashboard = page.locator('.mission-dashboard');
    const open = dashboard.getByRole('button', { name: 'Open Mission' });
    const start = dashboard.getByRole('button', { name: 'New Mission', exact: true });
    await expect(open).toBeVisible();
    await expect(start).toBeVisible();
    const box = (await open.boundingBox())!;
    const next = (await start.boundingBox())!;
    expect(next.y).toBeCloseTo(box.y);
    expect(next.x).toBeGreaterThan(box.x + box.width);
    expect(next.x + next.width).toBeLessThanOrEqual(width);
    for (const action of [open, start]) {
      expect(await action.evaluate(el => el.scrollWidth <= el.clientWidth)).toBe(true);
    }
    await open.click();
    await expect(page.locator('.filepicker-sidebar .binder-browser')).toBeVisible();
    await page.reload();
    await start.click();
    const objective = dashboard.getByPlaceholder('What do you want to know?');
    await expect(objective).toBeVisible();
    await objective.fill('Test objective');
    await page.getByTitle('New Mission', { exact: true }).click();
    await expect(objective).toHaveValue('');
  });
}

for (const width of [360, 647, 1200]) {
  test(`Grouped task Kanban at ${width}px`, async ({ page }) => {
    const state = fixtureState();
    state.binders = [{ id: 'garden', title: 'Garden' }, { id: 'other', title: 'Other' }];
    state.tasks = ['Plant seeds', 'Water plants', 'Plant elsewhere'].map((title, i) => ({
      id: 'task-' + i, title, board: 'inbox', binder: i === 2 ? 'other' : 'garden',
      status: i === 1 ? 'completed' : 'todo', priority: 'medium', tags: [], source: 'user',
    }));
    await page.setViewportSize({ width, height: 844 });
    await mockApi(page, 'light', state);
    await page.goto('/workflow?tab=tasks&binder=garden');
    const tasks = page.locator('.task-list-catalogue');
    await expect(tasks.locator('.catalogue--list li')).toHaveCount(2);
    const filter = tasks.getByRole('searchbox');
    await filter.fill('seeds');
    await tasks.getByTitle('Card view').click();
    await expect(tasks.locator('.catalogue--cards li')).toHaveCount(1);
    const kanban = tasks.getByTitle('Kanban view');
    await kanban.click();
    await expect(kanban).toHaveAttribute('aria-pressed', 'true');
    await expect(tasks.locator('.task-card')).toHaveCount(1);
    await expect(tasks.locator('.lane--pending')).toContainText('Plant seeds');
    await filter.clear();
    await expect(tasks.locator('.task-card')).toHaveCount(2);
    await expect(tasks.locator('.lane--completed')).toContainText('Water plants');
    await tasks.locator('.lane--pending .task-card').press('Enter');
    await expect(page.locator('.task-reader h3')).toHaveText('Plant seeds');
    await page.getByLabel('Close reader').click();
    await tasks.getByTitle('List view').click();
    await expect(tasks.locator('.catalogue--list li')).toHaveCount(2);
    await tasks.locator('.catalogue-card').filter({ hasText: 'Plant seeds' }).click();
    await expect(page.locator('.task-reader h3')).toHaveText('Plant seeds');
  });
}

for (const advancedView of [false, true]) {
  test(`Skill drawer with Show Advanced ${advancedView}`, async ({ page }) => {
    await mockApi(page, 'dark', fixtureState());
    await page.route('**/api/user/preferences', route => reply(route, 200, { preferences: { advancedView } }));
    const skill = { id: 'vault_discovery', name: 'Vault Discovery', description: 'Scan vaults', owner: 'Local' };
    await page.route('**/api/skills', route => reply(route, 200, { skills: [skill] }));
    let requests = 0;
    await page.route('**/api/skills/*/source', route => {
      requests++;
      return reply(route, 200, { skill_id: skill.id, language: 'python', source: 'class Discovery:\n    pass\n' });
    });
    await page.setViewportSize({ width: 647, height: 583 });
    await page.goto('/workflow?tab=skills');
    if (advancedView) {
      await expect(page.getByRole('heading', { name: 'Developer Skills' })).toBeVisible();
      await expect(page.getByText('Developer Mode replaces Workflow Skills with Developer Skills (Wizard workspace).')).toBeVisible();
      await expect(page.locator('.catalogue-card')).toHaveCount(0);
      expect(requests).toBe(0);
      return;
    }
    const card = page.locator('.catalogue-card').filter({ hasText: skill.name });
    await card.click();
    const drawer = page.getByRole('dialog', { name: skill.name });
    await expect(drawer).toContainText(skill.description);
    for (const width of [1200, 360, 647]) {
      await page.setViewportSize({ width, height: 583 });
      const bounds = (await drawer.boundingBox())!;
      expect(bounds.x + bounds.width).toBeCloseTo(width, 0);
      if (width >= 647) expect(bounds.x).toBeGreaterThan(0);
      expect(await drawer.evaluate(el => el.scrollWidth <= el.clientWidth)).toBe(true);
    }
    const edit = drawer.getByRole('button', { name: 'View and edit Python' });
    expect(requests).toBe(0);
    if (advancedView) {
      await edit.click();
      const code = drawer.locator('.cm-content');
      await expect(code).toContainText('Discovery');
      await code.press('Control+End');
      await page.keyboard.insertText('# draft');
      await drawer.getByRole('button', { name: 'Diff', exact: true }).click();
      const panes = drawer.locator('.cm-content');
      await expect(panes.first()).not.toContainText('# draft');
      await expect(panes.last()).toContainText('# draft');
      const download = page.waitForEvent('download');
      await drawer.getByText('Download .py').click();
      expect((await download).suggestedFilename()).toBe('vault_discovery.py');
      expect(requests).toBe(1);
    } else {
      await expect(edit).toHaveCount(0);
      await expect(drawer).not.toContainText('Python');
      expect(requests).toBe(0);
    }
    await page.keyboard.press('Escape');
    await expect(drawer).toHaveCount(0);
    await expect(card).toBeFocused();
  });
}

for (const width of [360, 647, 1200]) {
  test(`Binder task navigation at ${width}px`, async ({ page }) => {
    const state = fixtureState();
    state.binders = [
      { id: 'garden', title: 'Community garden planning', has_mission: true },
      { id: 'other', title: 'Other projects' },
    ];
    state.tasks = state.binders.map(({ id }, index) => ({
      id: 'task-' + index, title: 'Planning ' + id, board: 'shared-board', binder: id,
      status: 'todo', priority: 'medium', tags: [], source: 'user', body: 'Plant **seeds**',
    }));
    await page.setViewportSize({ width, height: 583 });
    await mockApi(page, 'light', state);
    await page.route('**/api/workflow/tasks/task-0', route => {
      const task = state.tasks[0];
      task.body = route.request().postDataJSON().body;
      return reply(route, 200, { updated: task });
    });
    await page.goto('/workflow?tab=tasks');
    const lists = page.locator('.workflow-lists');
    await expect(lists.locator('h3')).toHaveText(['Missions', 'Binders']);
    await expect(lists.getByRole('list', { name: 'Missions' })).toContainText('Community garden');
    await expect(lists.getByRole('list', { name: 'Binders' })).toContainText('Other projects');
    await lists.getByRole('searchbox').fill('garden');
    await expect(lists.locator('h3')).toHaveText(['Missions']);
    await expect(page.locator('.workflow-lists .list-card-toggle')).toHaveCount(0);
    await page.locator('.catalogue-card').filter({ hasText: 'Community garden' }).click();
    const nav = page.locator('.app-sidebar .binder-browser');
    await expect(nav.locator('h2')).toHaveText(['Missions', 'Binders']);
    await expect(nav.locator('[aria-current=page]')).toContainText('Community garden');
    const tasks = page.locator('.task-list-catalogue');
    await expect(tasks.locator('.catalogue-card')).toHaveCount(1);
    await expect(tasks).toContainText('Planning garden');
    await expect(tasks.locator('form')).toHaveCount(0);
    await page.getByRole('button', { name: 'New Task', exact: true }).click();
    await expect(page.getByLabel('Task name', { exact: true })).toBeFocused();
    await page.locator('.workflow-create-form').getByText('Cancel').click();
    for (const el of [nav, nav.locator('[aria-current=page]'), page.locator('.sidebar-mode'), tasks.locator('.usx-top-row')]) {
      expect(await el.evaluate(node => node.scrollWidth <= node.clientWidth + 1 && node.scrollHeight <= node.clientHeight + 1)).toBe(true);
    }
    await nav.getByText('Other projects').click();
    await expect(tasks).toContainText('Planning other');
    await nav.getByText('Community garden planning').click();
    const finder = page.locator('.global-toolbar [title="Finder"]');
    await finder.click();
    await expect(nav).toBeHidden();
    await finder.click();
    await expect(nav.locator('[aria-current=page]')).toContainText('Community garden');
    await tasks.getByTitle('Card view').click();
    await tasks.getByRole('searchbox').fill('garden');
    await tasks.locator('.catalogue-card').click();
    const reader = page.getByRole('dialog', { name: 'Task Prose Reader' });
    await expect(reader).toHaveCSS("box-shadow", "none");
    const checkNavigation = async () => {
      const sheet = (await reader.boundingBox())!;
      for (const control of [finder, page.locator('.surface-tab-nav__link').first()]) {
        const rect = (await control.boundingBox())!;
        expect(sheet.y).toBeGreaterThanOrEqual(rect.y + rect.height);
        await control.click({ trial: true });
      }
    };
    await checkNavigation();
    await expect(reader.locator('.usx-prose strong')).toHaveText('seeds');
    await reader.getByLabel('Edit task').click();
    const editor = reader.getByRole('textbox');
    await checkNavigation();
    await editor.fill('Plant flowers');
    await editor.evaluate((node: HTMLTextAreaElement) => node.setSelectionRange(6, 13));
    await reader.getByRole('button', { name: 'Bold', exact: true }).click();
    await expect(editor).toHaveValue('Plant **flowers**');
    const preview = reader.locator('.usx-prose strong');
    await expect(preview).toHaveText('flowers');
    if (width >= 647) {
      const box = (await editor.boundingBox())!;
      expect((await preview.boundingBox())!.x).toBeGreaterThan(box.x + box.width);
      const sheet = (await reader.boundingBox())!;
      expect(box.height).toBeGreaterThan(sheet.height * 0.4);
      expect(sheet.y + sheet.height - box.y - box.height).toBeLessThan(20);
      const prose = (await reader.locator('.document-renderer').boundingBox())!;
      expect(Math.abs(prose.y - box.y)).toBeLessThan(2);
      expect(Math.abs(prose.height - box.height)).toBeLessThan(2);
    }
    await reader.getByText('Save', { exact: true }).click();
    await expect(reader.getByRole('status')).toHaveText('Saved');
    await reader.getByLabel('Close reader').click();
    await expect(tasks.getByRole('searchbox')).toHaveValue('garden');
    await expect(tasks.locator('.catalogue--cards')).toContainText('flowers');
  });
}

for (const width of [360, 647, 1200]) {
  test(`Kanban tab follows the first or selected mission at ${width}px`, async ({ page }) => {
    const state = fixtureState();
    state.binders = [{ id: 'z', title: 'Zinnia' }, { id: 'a', title: 'Apple' }];
    state.missions = [{ id: 'linked', binder: 'z', title: 'Older name' }];
    state.tasks = [
      { id: 't1', title: 'Plan planting', binder: 'z' },
      { id: 't2', title: 'Buy seeds', mission: 'linked' },
      { id: 't3', title: 'Pick apples', binder: 'a' },
    ].map(task => ({ ...task, board: 'inbox', status: 'todo', tags: [], priority: 'medium', source: 'user' }));
    await page.setViewportSize({ width, height: 583 });
    await mockApi(page, 'light', state);
    await page.goto('/workflow?tab=tasks');
    const tabs = page.locator('.surface-tab-nav__link');
    await expect(tabs.nth(1)).toHaveAttribute('aria-label', 'Missions');
    await expect(tabs.nth(2)).toHaveAttribute('aria-label', 'Tasks');
    await expect(page.locator('.catalogue-card')).toHaveCount(2);
    await expect(page.locator('.catalogue-card').first()).toContainText('Zinnia');
    await tabs.nth(2).click();
    const choice = page.locator('.usx-top-row select[aria-label="Mission"]');
    await expect(choice).toHaveValue('binder:z');
    await expect(page.locator('.task-card')).toHaveCount(2);
    await expect(page).toHaveURL(/tab=kanban/);
    await choice.selectOption({ label: 'Apple' });
    await expect(page.locator('.task-card')).toHaveText(/Pick apples/);
    await expect(page).toHaveURL(/binder=a/);
    await page.reload();
    await expect(choice).toHaveValue('binder:a');
    await tabs.nth(1).click();
    await page.locator('.catalogue-card').filter({ hasText: 'Apple' }).click();
    const sidebar = page.locator('.app-sidebar');
    const selected = sidebar.locator('.binder-browser [aria-current=page]');
    await expect(selected).toContainText('Apple');
    await page.getByTitle('Kanban view', { exact: true }).click();
    await expect(tabs.nth(2)).toHaveAttribute('aria-current', 'page');
    await expect(page).toHaveURL(/tab=kanban/);
    await expect(selected).toContainText('Apple');
    await tabs.nth(1).click();
    await expect(selected).toContainText('Apple');
    await expect(page.locator('.workflow-lists')).toBeVisible();
    await tabs.nth(2).click();
    await expect(choice).toHaveValue('binder:a');
    await sidebar.getByLabel('Vault', { exact: true }).click();
    await page.getByRole('link', { name: 'Skills', exact: true }).click();
    await expect(sidebar.getByLabel('Vault', { exact: true })).toHaveAttribute('aria-pressed', 'true');
    await page.locator('.global-toolbar [title="Finder"]').click();
    await tabs.nth(2).click();
    await expect(sidebar).toBeHidden();
    await expect(choice).toHaveValue('binder:a');
    await expect(page.locator('.task-card')).toHaveCount(1);
    await page.goto('/workflow?tab=kanban');
    await expect(choice).toHaveValue('binder:z');
  });
}

test('Queue and renamed Workflow tabs keep their own routes', async ({ page }) => {
  await mockApi(page, 'light', fixtureState());
  await page.setViewportSize({ width: 647, height: 583 });
  await page.goto('/workflow?tab=queue');
  const tabs = page.locator('.surface-tab-nav__link');
  const titles = ['Mission Control', 'Task Lists', 'Board', '', 'Workflow Skills', 'Workflow Queue', 'Code Block Builder'];
  const names = ['Control', 'Missions', 'Tasks', 'Editor', 'Skills', 'Queue', 'Blocks'];
  await expect(tabs).toHaveCount(names.length);
  for (const [index, name] of names.entries()) {
    await expect(tabs.nth(index)).toHaveAttribute('aria-label', name);
  }
  await expect(tabs.nth(5)).toHaveAttribute('aria-current', 'page');
  for (const [index, key] of [[0, 'mission-control'], [1, 'tasks'], [2, 'kanban'], [3, 'editor'], [4, 'skills'], [6, 'automation'], [5, 'queue']] as const) {
    await tabs.nth(index).click();
    await expect(page).toHaveURL(new RegExp('tab=' + key));
    await expect(tabs.nth(index)).toHaveAttribute('aria-current', 'page');
    if (key === 'editor') await expect(page.locator('.workflow-panel--editor')).toBeVisible();
    else await expect(page.locator('.usx-top-row h2').first()).toHaveText(titles[index]);
  }
});

test('Code Block Builder keeps actions above pipeline rows', async ({ page }) => {
  await mockApi(page, 'dark', fixtureState());
  await page.route('**/api/workflows', route => reply(route, 200, { workflows: [
    { id: 'review', name: 'Daily Review Pipeline', description: 'Daily markdown review and planning loop.', steps: [{}] },
  ] }));
  await page.goto('/workflow?tab=automation');
  const recipe = page.getByLabel('uCode Block');
  const row = page.locator('.wf-card').first();
  await expect(row).toContainText('1 step · manual');
  await expect(recipe.locator('.cm-editor')).toBeVisible();
  for (const mode of ['List', 'Card']) {
    await page.getByTitle(mode + ' view', { exact: true }).click();
    for (const width of [360, 647, 1200]) {
      await page.setViewportSize({ width, height: 583 });
      const editor = (await recipe.locator('.cm-editor').boundingBox())!;
      const actions = (await recipe.locator('.recipe-actions').first().boundingBox())!;
      const card = (await row.boundingBox())!;
      const body = (await row.locator('.wf-card__body').boundingBox())!;
      expect(actions.y).toBeGreaterThan(editor.y + editor.height);
      expect(card.y).toBeGreaterThan(actions.y + actions.height);
      expect(body.y + body.height).toBeLessThanOrEqual(card.y + card.height);
      expect(card.x + card.width).toBeLessThanOrEqual(width);
    }
  }
});

test('Toolbar labels and first Workflow click at phone width', async ({ page }) => {
  await mockApi(page, 'light', fixtureState());
  await page.setViewportSize({ width: 380, height: 583 });
  await page.goto('/workflow?tab=tasks');
  await page.getByRole('button', { name: 'More navigation' }).click();
  const workflow = page.getByRole('menuitem', { name: 'Workflow' });
  await expect(workflow).toBeVisible();
  await workflow.click();
  await expect(page).toHaveURL(/tab=mission-control/);
  await expect(page.locator('.mission-dashboard')).toBeVisible();
  await page.locator('.surface-tab-nav__link').nth(1).hover();
  await expect(page.getByRole('tooltip')).toHaveText('Missions');
});

test('Workflow Queue switches between full rows and columns', async ({ page }) => {
  await mockApi(page, 'dark', fixtureState());
  await page.route('**/api/queue?*', route => reply(route, 200, { jobs:
    ['queued', 'executing', 'completed'].map(bucket => ({ bucket, source_id: bucket, title: bucket, kind: 'workflow' })) }));
  await page.setViewportSize({ width: 647, height: 583 });
  await page.goto('/workflow?tab=queue');
  const board = page.getByLabel('Background jobs').locator('.run-board');
  const columns = board.locator('.run-board__column');
  await expect(columns).toHaveCount(4);
  for (const mode of ['List', 'Card', 'List']) {
    await page.getByTitle(mode + ' view', { exact: true }).click();
    const a = (await columns.first().boundingBox())!;
    const b = (await columns.nth(1).boundingBox())!;
    if (mode === 'List') {
      expect(a.x).toBe(b.x);
      expect(b.y).toBeGreaterThan(a.y);
    } else expect(b.x).toBeGreaterThan(a.x);
  }
});

test('Chip Scheduler requires a build and manual run, in dependency order', async ({ page }) => {
  const state = fixtureState();
  await mockApi(page, 'dark', state);
  const ids = ['first', 'second'];
  const calls: string[] = [];
  await page.route('**/api/workflows', route => reply(route, 200, { workflows: ids.map(id => ({
    id, name: id, created_at: id, recipe_text: 'RECIPE "' + id + '"', recipe_version_hash: id, steps: [],
  })) }));
  await page.route('**/api/workflows/*/run', route => {
    const id = new URL(route.request().url()).pathname.split('/').at(-2)!;
    calls.push(id);
    state.runs.push({ run_id: id, workflow_id: id, workflow_name: id, status: 'completed' });
    return reply(route, 202, { run_id: id });
  });
  await page.setViewportSize({ width: 647, height: 583 });
  await page.goto('/workflow?tab=automation');
  const scheduler = page.getByRole('region', { name: 'Chip Scheduler' });
  const button = (name: string) => scheduler.getByRole('button', { name, exact: true });
  for (const id of ids) {
    await scheduler.getByLabel('Saved chips').selectOption(id);
    await button('Add').click();
  }
  const second = scheduler.getByRole('listitem').nth(1);
  await expect(second).toContainText(/#\d{8}/);
  await second.locator('summary').click();
  await second.getByRole('checkbox').check();
  await button('Move left').nth(1).click();
  await button('Build').click();
  await expect(scheduler.getByRole('alert')).toContainText('Place first before second');
  await button('Move right').first().click();
  await button('Build').click();
  await expect(button('Run')).toBeEnabled();
  expect(calls).toEqual([]);
  await button('Run').click();
  await expect(scheduler.getByRole('status')).toHaveText('Sequence completed.');
  expect(calls).toEqual(ids);
  await expect(button('Run')).toBeDisabled();
});

test('uCode Block saves a numbered chip without starting it', async ({ page }) => {
  await mockApi(page, 'light', fixtureState());
  const workflows: object[] = [];
  const name = 'Preview incoming document';
  await page.route('**/api/workflows/recipes/compile', route => reply(route, 200, {
    ok: true, version: '1', version_hash: 'abc', name, steps: [], inputs: { FILE: 'inbox.item' }, outputs: {},
  }));
  await page.route('**/api/workflows', route => {
    if (route.request().method() === 'POST') {
      const chip = { ...route.request().postDataJSON(), id: 'demo', recipe_version_hash: 'abc', created_at: 'now' };
      workflows.push(chip);
      return reply(route, 201, chip);
    }
    return reply(route, 200, { workflows });
  });
  await page.goto('/workflow?tab=automation');
  const block = page.getByLabel('uCode Block');
  await block.getByText('Validate', { exact: true }).last().click();
  await block.getByText('Save chip', { exact: true }).click();
  const scheduler = page.getByRole('region', { name: 'Chip Scheduler' });
  await expect(scheduler.getByRole('listitem')).toContainText(/#\d{8}.*Preview incoming document/);
  await scheduler.getByText('Build', { exact: true }).click();
  await expect(scheduler.getByRole('alert')).toContainText('$FILE');
  await expect(scheduler.getByRole('button', { name: 'Run', exact: true })).toBeDisabled();
});

test('Workflow keeps seven labels when they fit and restores them after resizing', async ({ page }) => {
  await mockApi(page, 'light', fixtureState());
  await page.goto('/workflow?tab=automation');
  const strip = page.locator('.surface-tab-nav__scroll');
  await expect(strip.locator('.surface-tab-nav__label')).toHaveCount(7);
  await page.evaluate(() => document.fonts.ready);
  for (const width of [1440, 1200, 1024, 647, 380, 1024]) {
    await page.setViewportSize({ width, height: 583 });
    await expect(strip.locator('.surface-tab-nav__label:visible')).toHaveCount(width >= 1024 ? 7 : 0);
    if (width >= 1024) expect(await strip.evaluate(el => el.scrollWidth <= el.clientWidth)).toBe(true);
    await expect(page.locator('.workflow-create-actions button')).toHaveCount(3);
    await expect(page.locator('.workflow-create-actions button > span:not(.u-icon)')).toHaveCount(0);
  }
});

test('Toolbar restores the last surface tab and independent panel layouts after reload', async ({ page }) => {
  await mockApi(page, 'light', fixtureState());
  await page.goto('/workflow?tab=queue');
  await page.getByTitle('Card view', { exact: true }).click();
  await expect(page.locator('.workflow-queue--cards')).toBeVisible();
  await page.locator('.global-toolbar [title="Dashboard"]').click();
  await expect(page).toHaveURL(/\/$/);
  await page.reload();
  await page.locator('.global-toolbar [title="Workflow"]').click();
  await expect(page).toHaveURL(/tab=queue/);
  await expect(page.locator('.workflow-queue--cards')).toBeVisible();
  await page.goto('/workflow?tab=skills');
  await page.getByTitle('List view', { exact: true }).click();
  await page.reload();
  await expect(page.getByTitle('List view', { exact: true })).toHaveAttribute('aria-pressed', 'true');
  await page.goto('/workflow?tab=queue');
  await expect(page.locator('.workflow-queue--cards')).toBeVisible();
});

test('Local theme and layout survive a reload with preference sync offline', async ({ page }) => {
  await mockApi(page, 'light', fixtureState());
  await page.route('**/api/user/preferences', route => route.request().method() === 'POST'
    ? reply(route, 503, {}) : reply(route, 200, { preferences: { themeMode: 'light' } }));
  await page.goto('/workflow?tab=queue');
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'light');
  await page.locator('.global-toolbar__theme-toggle').click();
  await page.getByTitle('Switch to vertical tab layout').click();
  await page.reload();
  await expect(page.getByTitle('Switch to horizontal tab layout')).toBeAttached();
  await expect(page.locator('.workflow-queue')).toBeVisible();
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'dark');
});
