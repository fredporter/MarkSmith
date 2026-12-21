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
    return { ok: true, json: async () => ({ modules: cards, count: 2 }) }
  })
  vi.stubGlobal('fetch', fetchMock)
  const wrapper = mount(ModulesPanel)
  await flushPromises()
  expect(wrapper.text()).toContain('Modules')
  expect(wrapper.findAll('.modules__card')).toHaveLength(2)
  expect(wrapper.text()).toContain('cannot be turned off')
  const boxes = wrapper.findAll('input[type="checkbox"]')
  expect((boxes[0].element as HTMLInputElement).disabled).toBe(true)
  await boxes[1].setValue(false)
  await flushPromises()
  expect(fetchMock.mock.calls.some(([url, init]) =>
    String(url).endsWith('/api/modules/wp-operations') && init?.method === 'PATCH')).toBe(true)
  expect(wrapper.text()).toContain('wp-operations off')
  expect(wrapper.text()).toContain('Module off')
  await wrapper.findAll('input[type="checkbox"]')[1].setValue(true)
  await flushPromises()
  expect(wrapper.text()).toContain('wp-operations on')
  wrapper.unmount()
})
