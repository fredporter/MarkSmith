// @vitest-environment jsdom
import { mount, flushPromises } from '@vue/test-utils'
import { afterEach, expect, it, vi } from 'vitest'
import ModulesPanel from './ModulesPanel.vue'

const cards = [
  { id: 'marksmith', name: 'MarkSmith', repo: 'fredporter/MarkSmith', role: 'vault/binder companion', path: '/Code/MarkSmith', branch: 'main', head: 'abc1234', kind: 'core', enabled: true, toggleable: false, status: 'running', warning: 'Core: cannot be turned off from inside MarkSmith.' },
  { id: 'wp-operations', name: 'wp-operations', repo: 'fredporter/wp-operations', role: 'manual-only WordPress dev engine/dashboard', path: '/Code/wp-operations', branch: 'main', head: 'def5678', kind: 'optional', enabled: true, toggleable: true, status: 'installed', warning: '' },
]

afterEach(() => vi.unstubAllGlobals())

it('card per installed repo, core toggle disabled, optional toggles off/on', async () => {
  let wpEnabled = true
  const fetchMock = vi.fn(async (url: string, init?: RequestInit) => {
    if (init?.method === 'PATCH') {
      wpEnabled = JSON.parse(String(init.body)).enabled
      return { ok: true, json: async () => ({ ok: true, module: { ...cards[1], enabled: wpEnabled, status: wpEnabled ? 'installed' : 'disabled' } }) }
    }
    if (String(url).endsWith('/api/depot/items')) {
      return { ok: true, json: async () => ({ device: 'MacBook.local', device_id: 'macbook', items: [] }) }
    }
    return { ok: true, json: async () => ({ modules: cards, count: 2, device: 'macbook', devices: [{ id: 'macbook', name: 'MacBook', platform: 'macos' }] }) }
  })
  vi.stubGlobal('fetch', fetchMock)
  const wrapper = mount(ModulesPanel)
  await flushPromises()
  expect(wrapper.text()).toContain('Module Config')
  // First load asks the backend for this device, never a hardcoded host.
  expect(fetchMock.mock.calls.map(([url]) => String(url))).toContain('/api/modules')
  expect(fetchMock.mock.calls.map(([url]) => String(url)).join(' ')).not.toContain('dell-mint')
  // Depot appears under the Modules cards, specific to this device.
  expect(wrapper.find('.modules__depot .depot').exists()).toBe(true)
  expect(wrapper.text()).toContain('Installed on this device via Depot (MacBook.local)')
  expect(wrapper.text().indexOf('wp-operations')).toBeLessThan(wrapper.text().indexOf('Depot'))
  // Device switcher rides one column wide in the header row, chevron-box picker.
  expect(wrapper.find('.modules__header .modules__device select[aria-label="Device"]').exists()).toBe(true)
  expect(wrapper.find('.modules__device .u-select-chevron').exists()).toBe(true)
  // Depot view switch is the shared icon toggle, not a Cards/List text pill.
  const depotToggle = wrapper.find('.depot .list-card-toggle')
  expect(depotToggle.exists()).toBe(true)
  expect(wrapper.find('.depot__pill').exists()).toBe(false)
  const cardBtn = depotToggle.find('button[aria-label="Card view"]')
  const listBtn = depotToggle.find('button[aria-label="List view"]')
  expect(cardBtn.attributes('aria-pressed')).toBe('true')
  await listBtn.trigger('click')
  expect(listBtn.attributes('aria-pressed')).toBe('true')
  expect(cardBtn.attributes('aria-pressed')).toBe('false')
  await cardBtn.trigger('click')
  expect(cardBtn.attributes('aria-pressed')).toBe('true')
  expect(wrapper.findAll('.modules__card')).toHaveLength(2)
  expect(wrapper.text()).toContain('cannot be turned off')
  const boxes = wrapper.findAll('button[role="switch"]')
  expect((boxes[0].element as HTMLButtonElement).disabled).toBe(true)
  await boxes[1].trigger('click')
  await flushPromises()
  expect(fetchMock.mock.calls.some(([url, init]) =>
    String(url).endsWith('/api/modules/wp-operations') && init?.method === 'PATCH')).toBe(true)
  expect(wrapper.text()).toContain('wp-operations off')
  expect(wrapper.text()).toContain('Module off')
  await wrapper.findAll('button[role="switch"]')[1].trigger('click')
  await flushPromises()
  expect(wrapper.text()).toContain('wp-operations on')
  wrapper.unmount()
})
