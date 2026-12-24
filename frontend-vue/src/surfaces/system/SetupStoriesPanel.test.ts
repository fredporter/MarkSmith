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
    'Migrate encryption key to Snackbar',
    'CogSend API key into Snackbar',
  ],
  steps: [
    { label: 'Migrate encryption key to Snackbar', kind: 'migrate-encryption-key', namespace: 'snackbar/feedmachine/fitzroysttheatre/app-encryption-key' },
    { label: 'CogSend API key into Snackbar', kind: 'cogsend-api-key', namespace: 'snackbar/feedmachine/fitzroysttheatre/api-token' },
  ],
}

afterEach(() => vi.unstubAllGlobals())

it('shows Setup Steps total, one step at a time, native in-page CogSend setup', async () => {
  let migrated = false
  const fetchMock = vi.fn(async (url: string, _init?: RequestInit) => {
    if (String(url).endsWith('/migrate-encryption-key')) migrated = true
    const remaining = migrated
      ? { ...story, missingSteps: story.missingSteps.slice(1), steps: story.steps.slice(1) }
      : story
    return {
      ok: true,
      json: async () => url.endsWith('/api/setup-stories')
        ? { outstanding: [remaining], count: 1, stepCount: remaining.steps.length }
        : { ok: true },
    }
  })
  vi.stubGlobal('fetch', fetchMock)
  const wrapper = mount(SetupStoriesPanel, {
    global: { plugins: [createPinia()] },
  })
  await flushPromises()
  expect(wrapper.get('#setup-steps-heading').text()).toBe('Setup Steps')
  expect(wrapper.text()).toContain('2 steps to complete')
  expect(wrapper.text()).toContain('Migrate encryption key to Snackbar')
  expect(wrapper.text()).not.toContain('CogSend API key into Snackbar')
  expect(wrapper.text()).not.toMatch(/Step \d+:/)
  expect(wrapper.find('a[target="_blank"]').exists()).toBe(false)
  expect(wrapper.find('iframe').exists()).toBe(false)
  expect(wrapper.text()).not.toContain('setup_story.py')
  expect(wrapper.text()).not.toContain('8489')

  // Navigation must not stick on the last step: Next, Previous, Next.
  const button = (label: string) =>
    wrapper.findAll('button').find(b => b.text().includes(label))!
  await button('Next').trigger('click')
  await flushPromises()
  expect(wrapper.text()).toContain('CogSend API key into Snackbar')
  expect(wrapper.text()).toContain('Step 2 of 2 to complete')
  await button('Previous').trigger('click')
  await flushPromises()
  expect(wrapper.text()).toContain('Migrate encryption key to Snackbar')
  expect(wrapper.text()).toContain('Step 1 of 2 to complete')
  await button('Next').trigger('click')
  await flushPromises()
  expect(wrapper.text()).toContain('CogSend API key into Snackbar')
  await button('Previous').trigger('click')
  await flushPromises()

  const migrate = button('Migrate to Snackbar')
  await migrate.trigger('click')
  await flushPromises()
  expect(fetchMock.mock.calls.some(([url]) =>
    String(url).endsWith('/migrate-encryption-key'))).toBe(true)
  expect(wrapper.text()).toContain('migrated to Snackbar and verified')
  // Completed step drops out and the rest renumber: the CogSend step
  // is now step 1 of 1, shown immediately, title carries no number.
  expect(wrapper.text()).toContain('CogSend API key into Snackbar')
  expect(wrapper.text()).toContain('1 step to complete')
  expect(wrapper.text()).toContain('Step 1 of 1 to complete')
  expect(wrapper.text()).not.toMatch(/Step \d+:/)
  expect(wrapper.findAll('button').some(b => b.text().includes('Migrate to Snackbar'))).toBe(false)
  await wrapper.get('input[type="password"]').setValue('cog_test')
  const save = wrapper.findAll('button').find(b => b.text().includes('Save to Snackbar'))!
  await save.trigger('click')
  await flushPromises()
  const call = fetchMock.mock.calls.find(([url]) =>
    String(url).endsWith('/cogsend-api-key'))!
  expect(JSON.parse((call[1] as any).body)).toEqual({ value: 'cog_test' })
  wrapper.unmount()
})


it('collections story: disposable FST steps verify in-page, then enable', async () => {
  const kinds = ['collections-reminders', 'collections-contacts', 'collections-notes', 'collections-enable']
  const labels = ['Create the FST Reminders list', 'Create the FST Contacts group', 'Create the FST Notes folder', 'Enable the FST collection']
  let enabled = false
  const fetchMock = vi.fn(async (url: string, init?: RequestInit) => {
    const path = String(url)
    if (path.endsWith('/collections-fst/enable')) enabled = true
    if (path.endsWith('/api/setup-stories')) {
      return { ok: true, json: async () => enabled
        ? { outstanding: [], count: 0, stepCount: 0 }
        : { outstanding: [{ id: 'collections-fst', title: 'Collections — FST disposable pilot', workspace: 'fitzroysttheatre', missingSteps: labels, steps: kinds.map((kind, i) => ({ label: labels[i], kind, namespace: '' })) }], count: 1, stepCount: 4 } }
    }
    if (path.endsWith('/collections-fst/verify')) {
      const kind = JSON.parse((init as any).body).kind
      return { ok: true, json: async () => ({ ok: true, kind, verified: true, detail: 'FST found, 1 pilot' }) }
    }
    return { ok: true, json: async () => ({ ok: true }) }
  })
  vi.stubGlobal('fetch', fetchMock)
  const wrapper = mount(SetupStoriesPanel, { global: { plugins: [createPinia()] } })
  await flushPromises()
  expect(wrapper.text()).toContain('4 steps to complete')
  expect(wrapper.text()).toContain('Create the FST Reminders list')
  expect(wrapper.text()).toContain('K04 pilot test — delete me')
  const button = (label: string) => wrapper.findAll('button').find(b => b.text().includes(label))!
  await button('Verify').trigger('click')
  await flushPromises()
  expect(wrapper.text()).toContain('Create the FST Contacts group')
  await button('Verify').trigger('click')
  await flushPromises()
  expect(wrapper.text()).toContain('Create the FST Notes folder')
  await button('Verify').trigger('click')
  await flushPromises()
  expect(wrapper.text()).toContain('Enable the FST collection')
  expect(wrapper.text()).toContain('Baby Shark and Barrel Well stay off')
  await button('Verify all and enable FST').trigger('click')
  await flushPromises()
  expect(fetchMock.mock.calls.some(([url]) => String(url).endsWith('/collections-fst/enable'))).toBe(true)
  expect(wrapper.text()).toContain('All setup steps complete')
  wrapper.unmount()
})

it('groups stories by category with badges; total unchanged', async () => {
  const stories = [
    { id: 'exposed-keys-rotation', title: 'Exposed keys', workspace: 'wizard', category: 'system', missingSteps: ['Rotate key'], steps: [{ label: 'Rotate key', kind: 'secret', namespace: 'snackbar/x' }] },
    { id: 'photos-takeout', title: 'Google Photos — Takeout reclaim', workspace: 'wizard', category: 'maintenance', missingSteps: ['Create export'], steps: [{ label: 'Create export', kind: 'secret', namespace: 'snackbar/y' }] },
    { id: 'collections-fst', title: 'Collections — FST', workspace: 'fitzroysttheatre', category: 'vault', missingSteps: ['Create list'], steps: [{ label: 'Create list', kind: 'collections-reminders', namespace: '' }] },
  ]
  vi.stubGlobal('fetch', vi.fn(async () => ({
    ok: true,
    json: async () => ({ outstanding: stories, count: 3, stepCount: 3 }),
  })))
  const wrapper = mount(SetupStoriesPanel, { global: { plugins: [createPinia()] } })
  await flushPromises()
  expect(wrapper.text()).toContain('3 steps to complete')
  for (const label of ['System', 'Vault', 'Maintenance', 'User', 'All'])
    expect(wrapper.text()).toContain(label)
  expect(wrapper.text()).toContain('Developer-leaning')
  expect(wrapper.text()).toContain('Google Photos — Takeout reclaim')
  // Filtering to Maintenance shows only its step in the wizard.
  const maintenance = wrapper.findAll('button')
    .find(b => b.text().startsWith('Maintenance'))!
  await maintenance.trigger('click')
  await flushPromises()
  expect(wrapper.text()).toContain('Step 1 of 1 to complete')
  expect(wrapper.text()).toContain('3 steps to complete')
  wrapper.unmount()
})
