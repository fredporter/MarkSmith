// @vitest-environment jsdom
import { flushPromises, mount } from '@vue/test-utils';
import { createRouter, createMemoryHistory } from 'vue-router';
import { afterEach, expect, it, vi } from 'vitest';
import SnackbarStatusPanel from './SnackbarStatusPanel.vue';

afterEach(() => vi.restoreAllMocks());

it('shows Sync, Popcorn, Secret Store and Routines status cards from live APIs', async () => {
  vi.stubGlobal('fetch', vi.fn(async (url: string) => {
    const body = String(url).includes('/api/registry')
      ? { snacks: [
            { id: 'snackbar-popcorn-menu', status: 'live' },
            { id: 'snackbar-secret-store', status: 'live' },
          ],
          schedules: [{ id: 'clipboard_maintenance' }],
          secretStore: { status: 'broker verified' } }
      : { sync_points: [
            { label: 'Contacts', count: 1858, last_sync: '2026-12-18T10:38:54Z', status: 'live' },
            { label: 'Notes', count: 0, last_sync: null, status: 'planned' },
          ],
          collections: [{ slug: 'fst', enabled: false }] };
    return new Response(JSON.stringify(body), { status: 200, headers: { 'Content-Type': 'application/json' } });
  }));
  const router = createRouter({ history: createMemoryHistory(), routes: [{ path: '/snackbar', component: { template: '<div />' } }] });
  await router.push('/snackbar'); await router.isReady();
  const wrapper = mount(SnackbarStatusPanel, { global: { plugins: [router] } });
  await flushPromises();
  const text = wrapper.text();
  for (const title of ['Sync', 'SnackShack menu', 'Secret Store', 'Routines']) expect(text).toContain(title);
  expect(text).toContain('Contacts 1,858');
  expect(text).toContain('Collections 0/1 enabled');
  expect(text).toContain('broker verified');
  expect(text).toContain('1 scheduled Snacks and Skills');
  expect(wrapper.findAll('.snackbar-status__card')).toHaveLength(4);
  wrapper.unmount();
});
