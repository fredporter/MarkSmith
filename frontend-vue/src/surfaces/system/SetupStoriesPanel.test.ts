// @vitest-environment jsdom
import { mount, flushPromises } from '@vue/test-utils'
import { createPinia } from 'pinia'
import { afterEach, expect, it, vi } from 'vitest'
import SetupStoriesPanel from './SetupStoriesPanel.vue'

const story = {
  id: 'feedmachine-fitzroysttheatre',
  title: 'Feedmachine / CogSend — Fitzroy St Theatre',
  workspace: 'fitzroysttheatre',
  missingSteps: [
    'Step 1: migrate encryption key to Snackbar',
    'Step 7: CogSend API key into Snackbar',
  ],
  steps: [
    { label: 'Step 1: migrate encryption key to Snackbar', kind: 'migrate-encryption-key', namespace: 'snackbar/feedmachine/fitzroysttheatre/app-encryption-key' },
    { label: 'Step 7: CogSend API key into Snackbar', kind: 'cogsend-api-key', namespace: 'snackbar/feedmachine/fitzroysttheatre/api-token' },
  ],
}

afterEach(() => vi.unstubAllGlobals())

it('shows Setup Steps total, one step at a time, native in-page CogSend setup', async () => {
  const fetchMock = vi.fn(async (url: string) => ({
    ok: true,
    json: async () => url.endsWith('/api/setup-stories')
      ? { outstanding: [story], count: 1, stepCount: 2 }
      : { ok: true },
  }))
  vi.stubGlobal('fetch', fetchMock)
  const wrapper = mount(SetupStoriesPanel, {
    global: { plugins: [createPinia()] },
  })
  await flushPromises()
  expect(wrapper.get('#setup-steps-heading').text()).toBe('Setup Steps')
  expect(wrapper.text()).toContain('2 steps to complete')
  expect(wrapper.text()).toContain('Step 1: migrate encryption key')
  expect(wrapper.text()).not.toContain('Step 7: CogSend API key')
  expect(wrapper.find('a[target="_blank"]').exists()).toBe(false)
  expect(wrapper.find('iframe').exists()).toBe(false)
  expect(wrapper.text()).not.toContain('setup_story.py')
  expect(wrapper.text()).not.toContain('8489')

  const migrate = wrapper.findAll('button').find(b => b.text().includes('Migrate to Snackbar'))!
  await migrate.trigger('click')
  await flushPromises()
  expect(fetchMock.mock.calls.some(([url]) =>
    String(url).endsWith('/migrate-encryption-key'))).toBe(true)
  expect(wrapper.text()).toContain('migrated to Snackbar and verified')

  const next = wrapper.findAll('button').find(b => b.text().includes('Next'))!
  await next.trigger('click')
  await flushPromises()
  expect(wrapper.text()).toContain('Step 7: CogSend API key')
  expect(wrapper.text()).toContain('Step 2 of 2 to complete')
  await wrapper.get('input[type="password"]').setValue('cog_test')
  const save = wrapper.findAll('button').find(b => b.text().includes('Save to Snackbar'))!
  await save.trigger('click')
  await flushPromises()
  const call = fetchMock.mock.calls.find(([url]) =>
    String(url).endsWith('/cogsend-api-key'))!
  expect(JSON.parse((call[1] as any).body)).toEqual({ value: 'cog_test' })
  wrapper.unmount()
})
