// @vitest-environment jsdom
import { flushPromises, mount } from '@vue/test-utils';
import { afterEach, expect, it, vi } from 'vitest';
import BinderDashboardPanel from './BinderDashboardPanel.vue';

const payload = {
  dashboard: {
    title: 'FST dashboard',
    enabled: true,
    bundled: true,
    widgets: ['shows', 'tasks', 'forecast', 'documents', 'contacts', 'imports'],
    shows: [{ name: 'Grindr The Opera', detail: 'Melbourne from 22 Jan' }],
    tasks: { open: 2, done: 1, next: ['First task'] },
    contacts: { count: 4 },
    documents: { count: 297, recent: [{ title: 'Forecast', filename: 'f.md' }] },
    forecast: { latest: { title: 'Seven-Day Forecast', filename: 'f.md' } },
    imports: { count: 3, latest: 'sales.csv' },
  },
};

afterEach(() => vi.unstubAllGlobals());

it('renders the dashboard bundled in the binder', async () => {
  vi.stubGlobal('fetch', vi.fn(async () => new Response(JSON.stringify(payload))));
  const wrapper = mount(BinderDashboardPanel, { props: { binder: 'fst' } });
  await flushPromises();
  expect(wrapper.text()).toContain('FST dashboard');
  expect(wrapper.text()).toContain('Bundled in this binder');
  expect(wrapper.text()).toContain('Grindr The Opera');
  expect(wrapper.text()).toContain('2 open · 1 done');
  expect(wrapper.text()).toContain('Seven-Day Forecast');
  wrapper.unmount();
});

it('stays hidden when the binder opts out', async () => {
  vi.stubGlobal('fetch', vi.fn(async () =>
    new Response(JSON.stringify({ dashboard: { ...payload.dashboard, enabled: false } }))));
  const wrapper = mount(BinderDashboardPanel, { props: { binder: 'fst' } });
  await flushPromises();
  expect(wrapper.find('.binder-dashboard').exists()).toBe(false);
  wrapper.unmount();
});
