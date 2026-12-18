// @vitest-environment jsdom
import { flushPromises, mount } from '@vue/test-utils';
import { afterEach, expect, it, vi } from 'vitest';
import SnackbarDeviceSkillsPanel from './SnackbarDeviceSkillsPanel.vue';

afterEach(() => vi.unstubAllGlobals());

it('groups registered Snacks by sync points, Apple Intelligence and device', async () => {
  vi.stubGlobal('fetch', vi.fn(async () => ({
    ok: true,
    json: async () => ({ snacks: [
      { id: 'apple-contacts-sync', title: 'Apple Contacts sync', kind: 'apple-sync', detail: 'Contacts.', status: 'live' },
      { id: 'apple-intelligence-shortcuts', title: 'Apple Intelligence Shortcuts', kind: 'apple-intelligence', detail: 'Shortcuts.', status: 'setup' },
      { id: 'snackbar-secret-store', title: 'Secret Store', kind: 'device', detail: 'Secrets.', status: 'live' },
    ] }),
  })));
  const wrapper = mount(SnackbarDeviceSkillsPanel, { global: { stubs: { UIcon: true } } });
  await flushPromises();
  expect(wrapper.text()).toContain('Apple App Sync Points');
  expect(wrapper.text()).toContain('Apple Intelligence Hooks');
  expect(wrapper.text()).toContain('Apple Contacts sync');
  expect(wrapper.text()).toContain('Secret Store');
  wrapper.unmount();
});
