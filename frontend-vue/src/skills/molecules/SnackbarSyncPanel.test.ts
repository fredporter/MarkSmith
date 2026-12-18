// @vitest-environment jsdom
import { mount, flushPromises } from '@vue/test-utils';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import SnackbarSyncPanel from './SnackbarSyncPanel.vue';

const routeQuery: { query: Record<string, string> } = { query: {} };

vi.mock('vue-router', () => ({
  useRouter: () => ({ push: vi.fn() }),
  useRoute: () => routeQuery,
}));

const MISSION = 'b03bbc72-3588-413c-a398-4d2da1efaa2c';

const STATUS = {
  coordinator: 'snackbar',
  browser_mode: 'manual-file-exchange',
  connections: [
    {
      id: 'apple-1', provider: 'apple',
      config: { enabled: true, interval: 600, collections: { tasks: { lists: ['list-1'], direction: 'both' } } },
      health: { state: 'connected', account: '', last_success: '2026-12-10T09:00:00Z', pulled: 3, updated: 1, pushed: 2, conflicts: 1 },
    },
    {
      id: 'google-1', provider: 'google',
      config: { enabled: true, collections: { tasks: { lists: ['list-9'], direction: 'pull' } } },
      health: { state: 'setup_required', account: 'fixture@example.invalid' },
    },
  ],
  plans: {
    'apple-1': {
      tasks: { direction: 'both', lists: ['list-1'], selection: 'all', records_selected: 0, linked: 1, outbound: 2 },
      contacts: { direction: 'pull', lists: ['group-1'], selection: 'all', records_selected: 0, linked: 0, outbound: 0 },
    },
    'google-1': {
      tasks: { direction: 'pull', lists: ['list-9'], selection: 'all', records_selected: 0, linked: 0, outbound: 0 },
    },
  },
  capabilities: {
    apple: {
      qualified: false, mode: 'local-apps',
      collections: { tasks: { limitations: 'Native field round-trip qualification pending.' } },
    },
    google: {
      qualified: false, mode: 'direct-cloud',
      collections: { tasks: { limitations: 'Native field round-trip qualification pending.' } },
    },
  },
  counts: { tasks: 5, contacts: 2, notes: 0, calendar: 0, mail: 0 },
  conflicts: 1,
  pending_exports: [{ connection: 'apple-1', record: 'rec-1', kind: 'tasks', started: '2026-12-10T08:00:00Z' }],
};

beforeEach(() => { vi.unstubAllGlobals(); routeQuery.query = {}; });

describe('SnackbarSyncPanel', () => {
  it('shows plan, cadence, last-sync, conflict and qualification truthfully', async () => {
    const fetchMock = vi.fn(async () => ({ ok: true, json: async () => STATUS }));
    vi.stubGlobal('fetch', fetchMock);
    const wrapper = mount(SnackbarSyncPanel);
    await flushPromises();
    const text = wrapper.text();
    expect(text).toContain('Scheduled local intake · every 600s');
    expect(text).not.toContain('fixture@example.invalid'); // Google filtered: local Apple only
    expect(text).toContain('Plan — tasks: push and pull 1 list · all matching · 2 to write');
    expect(text).toContain('contacts: pull 1 list');
    expect(text).toContain('3 new · 1 updated · 2 pushed');
    expect(text).toContain('1 changes need review');
    expect(text).toContain('interrupted export(s) need review');
    expect(text).toContain('Native field round-trip qualification pending.');
    expect(text).toContain('Changes need review: 1');
    wrapper.unmount();
  });

  it('Sync now still POSTs {connection} to /api/snackbar/sync', async () => {
    const fetchMock = vi.fn(async (url: string, options?: any) => ({
      ok: true,
      json: async () => (options?.method === 'POST' ? { state: 'connected' } : STATUS),
    }));
    vi.stubGlobal('fetch', fetchMock);
    const wrapper = mount(SnackbarSyncPanel);
    await flushPromises();
    const buttons = wrapper.findAll('button');
    const syncButton = buttons.find(b => b.text().includes('Sync now'))!;
    await syncButton.trigger('click');
    await flushPromises();
    const post = fetchMock.mock.calls.find(([, o]: any) => o?.method === 'POST')!;
    expect(post).toBeTruthy();
    expect(JSON.parse(post[1].body)).toEqual({ connection: 'apple-1' });
    expect(wrapper.text()).toContain('Sync: connected');
    wrapper.unmount();
  });

  it('tags the run with mission_id only when the route names a mission (F10/A07)', async () => {
    routeQuery.query = { mission: MISSION };
    const fetchMock = vi.fn(async (url: string, options?: any) => ({
      ok: true,
      json: async () => (options?.method === 'POST' ? { state: 'connected' } : STATUS),
    }));
    vi.stubGlobal('fetch', fetchMock);
    const wrapper = mount(SnackbarSyncPanel);
    await flushPromises();
    const syncButton = wrapper.findAll('button').find(b => b.text().includes('Sync now'))!;
    await syncButton.trigger('click');
    await flushPromises();
    const post = fetchMock.mock.calls.find(([, o]: any) => o?.method === 'POST')!;
    expect(JSON.parse(post[1].body)).toEqual({ connection: 'apple-1', mission_id: MISSION });
    wrapper.unmount();
  });

  it('renders the empty state when no connections are configured', async () => {
    const fetchMock = vi.fn(async () => ({
      ok: true,
      json: async () => ({ coordinator: 'snackbar', connections: [], plans: {}, capabilities: {}, conflicts: 0, pending_exports: [] }),
    }));
    vi.stubGlobal('fetch', fetchMock);
    const wrapper = mount(SnackbarSyncPanel);
    await flushPromises();
    expect(wrapper.text()).toContain('No app connections configured');
    // 233d0 S5: destination copy must name the rendered Feeds tab.
    expect(wrapper.text()).toContain('Manage feeds');
    expect(wrapper.text()).not.toContain('Manage connections');
    wrapper.unmount();
  });
});
