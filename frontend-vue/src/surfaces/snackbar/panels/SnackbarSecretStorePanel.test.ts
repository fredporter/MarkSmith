// @vitest-environment jsdom
import { flushPromises, mount } from '@vue/test-utils';
import { afterEach, expect, it, vi } from 'vitest';
import SnackbarSecretStorePanel from './SnackbarSecretStorePanel.vue';

const payload = {
  broker: { owner: 'SnackMachine', broker: 'snackbar.secrets', client: 'marksmith', status: 'ok', registry_count: 46, migration_pending: false, legacy_present: false, values_exposed: false },
  counts: { total: 4, present: 3, missing: 1, unknown: 0, clients: 2, products: 2 },
  by_product: [
    { product: 'feedmachine', total: 2, present: 1, missing: 1, unknown: 0 },
    { product: 'marksmith', total: 2, present: 2, missing: 0, unknown: 0 },
  ],
  namespaces: [
    { namespace: 'snackbar/feedmachine/fredporter/api-token', client: 'feedmachine', product: 'feedmachine', present: true, sources: ['registry'] },
    { namespace: 'snackbar/feedmachine/fredporter/auth-secret', client: 'feedmachine', product: 'feedmachine', present: false, sources: ['registry'] },
    { namespace: 'snackbar/marksmith/github/token', client: 'marksmith', product: 'marksmith', present: true, sources: ['registry', 'marksmith-index'] },
    { namespace: 'snackbar/marksmith/env/openai-api-key', client: 'marksmith', product: 'marksmith', present: true, sources: ['marksmith-index'] },
  ],
  audit: [{ ts: 1766000000, action: 'use', namespace: 'snackbar/marksmith/github/token', client: 'marksmith' }],
  audit_total: 699,
  audit_last_ts: 1766000000,
};

afterEach(() => vi.unstubAllGlobals());

it('shows namespaces, counts, broker health and audit tail — never values', async () => {
  const fetchMock = vi.fn(async () => ({ ok: true, json: async () => payload }));
  vi.stubGlobal('fetch', fetchMock);
  const wrapper = mount(SnackbarSecretStorePanel);
  await flushPromises();
  expect(fetchMock).toHaveBeenCalledWith(expect.stringContaining('/api/snackbar/secret-store'), expect.anything());
  const text = wrapper.text();
  expect(text).toContain('Secret Store');
  expect(text).toContain('metadata only');
  expect(text).toContain('Healthy');
  expect(text).toContain('3 / 4');
  expect(text).toContain('snackbar/marksmith/github/token');
  expect(text).toContain('Missing');
  expect(text).toContain('Audit tail');
  expect(text).toContain('699');
  expect(text).not.toContain('masked');
  wrapper.unmount();
});

it('shows an honest error when metadata is unavailable', async () => {
  vi.stubGlobal('fetch', vi.fn(async () => ({ ok: false, json: async () => ({}) })));
  const wrapper = mount(SnackbarSecretStorePanel);
  await flushPromises();
  expect(wrapper.text()).toContain('Secret Store metadata unavailable');
  wrapper.unmount();
});

it('links to Setup Steps for secret entry while keeping this panel metadata-only', async () => {
  vi.stubGlobal('fetch', vi.fn(async () => ({ ok: true, json: async () => payload })));
  const wrapper = mount(SnackbarSecretStorePanel);
  await flushPromises();
  expect(wrapper.text()).toContain('metadata only');
  expect(wrapper.find('a[href="/system?tab=setup"]').text()).toContain('Open Setup Steps');
  expect(wrapper.find('input[type="password"]').exists()).toBe(false);
  wrapper.unmount();
});
