// @vitest-environment jsdom
import { shallowMount, flushPromises } from '@vue/test-utils';
import { createPinia, setActivePinia } from 'pinia';
import { createRouter, createMemoryHistory } from 'vue-router';
import { beforeEach, expect, it } from 'vitest';
import SnackbarSurface from './SnackbarSurface.vue';
beforeEach(() => { localStorage.clear(); setActivePinia(createPinia()); });
it.each(['tasks', 'notes'])('redirects legacy %s links to Vault with record/account context', async kind => {
  const router = createRouter({ history: createMemoryHistory(), routes: [
    { path: '/snackbar', component: SnackbarSurface }, { path: '/vault', component: { template: '<div />' } },
  ] });
  await router.push({ path: '/snackbar', query: { tab: kind, record: 'record-7', account: 'account-2' } });
  await router.isReady();
  const wrapper = shallowMount(SnackbarSurface, { global: { plugins: [router] } });
  await flushPromises();
  expect(router.currentRoute.value.path).toBe('/vault');
  expect(router.currentRoute.value.query).toEqual({ collection: kind, record: 'record-7', account: 'account-2' });
  wrapper.unmount();
});

it.each(['lists', 'contacts', 'clipboard', 'apps', 'install', 'inbox'])('redirects legacy %s links to the Device section', async kind => {
  const router = createRouter({ history: createMemoryHistory(), routes: [
    { path: '/snackbar', component: SnackbarSurface }, { path: '/vault', component: { template: '<div />' } },
  ] });
  await router.push({ path: '/snackbar', query: { tab: kind, record: 'record-7' } });
  await router.isReady();
  const wrapper = shallowMount(SnackbarSurface, { global: { plugins: [router] } });
  await flushPromises();
  expect(router.currentRoute.value.path).toBe('/snackbar');
  expect(router.currentRoute.value.query).toEqual({ record: 'record-7', tab: 'device', section: kind });
  wrapper.unmount();
});

it('dashboard has no duplicate section nav buttons or Inbox widget', async () => {
  const router = createRouter({ history: createMemoryHistory(), routes: [
    { path: '/snackbar', component: SnackbarSurface },
  ] });
  await router.push({ path: '/snackbar' });
  await router.isReady();
  const wrapper = shallowMount(SnackbarSurface, { global: { plugins: [router] } });
  await flushPromises();
  expect(wrapper.find('.snackbar-dashboard__nav').exists()).toBe(false);
  expect(wrapper.findAll('.snackbar-nav-card')).toHaveLength(0);
  expect(wrapper.html()).not.toContain('snackbar-inbox-panel');
  wrapper.unmount();
});
