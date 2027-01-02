// @vitest-environment jsdom
import { mount, flushPromises } from '@vue/test-utils'
import { createPinia } from 'pinia'
import { afterEach, expect, it, vi } from 'vitest'
import SetupStoriesPanel from './SetupStoriesPanel.vue'

const story = {
  id: 'feedmachine-fitzroysttheatre',
  title: 'FeedMaster / CogSend — Fitzroy St Theatre',
  workspace: 'fitzroysttheatre',
  missingSteps: [
    'Move the encryption key into SnackMachine',
    'Add the CogSend API key',
  ],
  steps: [
    { label: 'Move the encryption key into SnackMachine', kind: 'migrate-encryption-key', namespace: 'snackbar/feedmachine/fitzroysttheatre/app-encryption-key' },
    { label: 'Add the CogSend API key', kind: 'cogsend-api-key', namespace: 'snackbar/feedmachine/fitzroysttheatre/api-token' },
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
  // Story Mode: no heading/category rows above the panel; the
  // Setup Steps title and count live in the panel footer.
  expect(wrapper.find('#setup-steps-heading').exists()).toBe(false)
  expect(wrapper.find('.setup-steps__categories').exists()).toBe(false)
  expect(wrapper.text()).toContain('Step 1 of 2')
  expect(wrapper.text()).toContain('Exit')
  expect(wrapper.text()).toContain('Move the encryption key into SnackMachine')
  // Second step is in the jump menu, not on the slide yet.
  expect(wrapper.get('#setup-steps-jump').findAll('option').map(o => o.text()))
    .toEqual(['Move the encryption key into SnackMachine', 'Add the CogSend API key'])
  expect(wrapper.find('.story-wizard__title').text())
    .toBe('Move the encryption key into SnackMachine')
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
  expect(wrapper.text()).toContain('Add the CogSend API key')
  expect(wrapper.text()).toContain('Step 2 of 2')
  await button('Previous').trigger('click')
  await flushPromises()
  expect(wrapper.text()).toContain('Move the encryption key into SnackMachine')
  expect(wrapper.text()).toContain('Step 1 of 2')
  await button('Next').trigger('click')
  await flushPromises()
  expect(wrapper.text()).toContain('Add the CogSend API key')
  await button('Previous').trigger('click')
  await flushPromises()

  const migrate = button('Move key to SnackMachine')
  await migrate.trigger('click')
  await flushPromises()
  expect(fetchMock.mock.calls.some(([url]) =>
    String(url).endsWith('/migrate-encryption-key'))).toBe(true)
  expect(wrapper.text()).toContain('migrated to SnackMachine and verified')
  // Completed step drops out and the rest renumber: the CogSend step
  // is now step 1 of 1, shown immediately, title carries no number.
  expect(wrapper.text()).toContain('Add the CogSend API key')
  expect(wrapper.text()).toContain('Step 1 of 1')
  expect(wrapper.text()).not.toMatch(/Step \d+:/)
  expect(wrapper.findAll('button').some(b => b.text().includes('Move key to SnackMachine'))).toBe(false)
  await wrapper.get('input[type="password"]').setValue('cog_test')
  const save = wrapper.findAll('button').find(b => b.text().includes('Save to SnackMachine'))!
  await save.trigger('click')
  await flushPromises()
  const call = fetchMock.mock.calls.find(([url]) =>
    String(url).endsWith('/cogsend-api-key'))!
  expect(JSON.parse((call[1] as any).body)).toEqual({ value: 'cog_test' })
  wrapper.unmount()
})

it('saves the direct Gemini key through its Setup story', async () => {
  const secret = 'fixture-gemini-key'
  const story = {
    id: 'marksmith-direct-gemini',
    title: 'Copilot models — Direct Gemini',
    workspace: 'wizard',
    category: 'system',
    missingSteps: ['Add a direct Gemini API key for Copilot'],
    steps: [{
      label: 'Add a direct Gemini API key for Copilot',
      kind: 'secret',
      namespace: 'snackbar/marksmith/env/gemini-api-key',
      detail: 'Create an API key in Google AI Studio.',
      link: 'https://aistudio.google.com/app/apikey',
      linkLabel: 'Open Google AI Studio',
    }],
  }
  let saved = false
  const fetchMock = vi.fn(async (url: string, init?: RequestInit) => {
    if (String(url).endsWith('/api/setup-stories')) {
      return {
        ok: true,
        json: async () => ({
          outstanding: saved ? [] : [story],
          count: saved ? 0 : 1,
          stepCount: saved ? 0 : 1,
        }),
      }
    }
    if (String(url).endsWith('/secret')) {
      expect(JSON.parse((init as any).body)).toEqual({
        namespace: 'snackbar/marksmith/env/gemini-api-key',
        value: secret,
      })
      saved = true
      return { ok: true, json: async () => ({ ok: true }) }
    }
    throw new Error(`Unexpected setup request: ${url}`)
  })
  vi.stubGlobal('fetch', fetchMock)
  const wrapper = mount(SetupStoriesPanel, {
    global: { plugins: [createPinia()] },
  })
  await flushPromises()
  expect(wrapper.text()).toContain('Copilot models — Direct Gemini · System')
  await wrapper.get('input[type="password"]').setValue(secret)
  const save = wrapper.findAll('button').find(b => b.text().includes('Save to SnackMachine'))!
  await save.trigger('click')
  await flushPromises()
  expect(fetchMock.mock.calls.some(([url]) =>
    String(url).endsWith('/api/setup-stories/marksmith-direct-gemini/secret'))).toBe(true)
  expect(wrapper.text()).toContain('All setup steps complete')
  expect(wrapper.text()).not.toContain(secret)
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
  expect(wrapper.text()).toContain('Step 1 of 4')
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
  await button('Check all and turn on').trigger('click')
  await flushPromises()
  expect(fetchMock.mock.calls.some(([url]) => String(url).endsWith('/collections-fst/enable'))).toBe(true)
  expect(wrapper.text()).toContain('All setup steps complete')
  wrapper.unmount()
})

it('one-click step shows no Terminal command; jump menu lists every step', async () => {
  vi.stubGlobal('fetch', vi.fn(async () => ({
    ok: true,
    json: async () => ({
      device: 'everland',
      peers: [
        { device: 'wonderland', known: true, stories: 0, steps: 0, aligned: true },
        { device: 'agentdigital', known: true, stories: 4, steps: 5, aligned: false },
      ],
      parked: [{ id: 'exposed-keys-rotation', title: 'Exposed keys — replace them', category: 'system', parkedUntil: '2026-12-28', stepCount: 6 }],
      outstanding: [{
        id: 'home-ssh-mesh',
        title: 'Home SSH',
        workspace: 'wizard',
        category: 'system',
        missingSteps: ['Check every device can log in', 'Second step'],
        steps: [
          {
            label: 'Check every device can log in',
            kind: 'secret',
            namespace: 'snackbar/marksmith/ssh/home-mesh-verified',
            action: 'reconcile-home-ssh',
            actionLabel: 'Check home logins',
            mode: 'one-click',
            device: 'everland',
            detail: 'One click. everland proves login to each Mac.',
          },
          {
            label: 'Second step',
            kind: 'secret',
            namespace: 'snackbar/x',
            mode: 'paste',
            device: 'everland',
          },
        ],
      }],
      count: 1,
      stepCount: 2,
    }),
  })))
  const wrapper = mount(SetupStoriesPanel, { global: { plugins: [createPinia()] } })
  await flushPromises()
  expect(wrapper.text()).toContain('Check home logins')
  expect(wrapper.text()).toContain('One click — done here')
  expect(wrapper.text()).toContain('2 to do · everland')
  expect(wrapper.text()).toContain('Home SSH · System · On everland')
  expect(wrapper.text()).not.toContain('setup_step.py')
  expect(wrapper.text()).toContain('Parked, not counted: Exposed keys — replace them (6) until 2026-12-28')
  expect(wrapper.text()).toContain('Other devices — wonderland: done · agentdigital: 5 left · older setup list')
  expect(wrapper.find('input[type="password"]').exists()).toBe(false)
  const jump = wrapper.get('#setup-steps-jump')
  expect(jump.findAll('option').map(o => o.text())).toEqual([
    'Check every device can log in', 'Second step',
  ])
  await jump.setValue('1')
  await flushPromises()
  expect(wrapper.text()).toContain('Second step')
  expect(wrapper.text()).toContain('Paste a value')
  wrapper.unmount()
})

it('manual step shows its copyable Terminal command and Mark done', async () => {
  vi.stubGlobal('fetch', vi.fn(async () => ({
    ok: true,
    json: async () => ({
      device: 'everland',
      outstanding: [{
        id: 'homenook-samba-kodak',
        title: 'KODAK Share — set up access',
        workspace: 'wizard',
        category: 'system',
        missingSteps: ['Set the Share password on everland'],
        steps: [{
          label: 'Set the Share password on everland',
          kind: 'secret',
          namespace: 'snackbar/homenook/samba/wizard-password-set',
          detail: 'Copy the command into Terminal on everland.',
          copyText: 'sudo smbpasswd -a wizard',
          doneOnly: true,
          actionLabel: 'Mark done',
          mode: 'manual',
          device: 'everland',
        }],
      }],
      count: 1,
      stepCount: 1,
    }),
  })))
  const wrapper = mount(SetupStoriesPanel, { global: { plugins: [createPinia()] } })
  await flushPromises()
  expect(wrapper.text()).toContain('Manual — do it, then mark done')
  expect(wrapper.text()).toContain('sudo smbpasswd -a wizard')
  expect(wrapper.text()).toContain('Copy this into Terminal on everland')
  expect(wrapper.text()).toContain('Mark done')
  expect(wrapper.find('input[type="password"]').exists()).toBe(false)
  wrapper.unmount()
})

it('DONE marker steps offer Mark done instead of a password field', async () => {
  vi.stubGlobal('fetch', vi.fn(async (url: string, init?: RequestInit) => {
    if (String(url).endsWith('/secret')) {
      expect(JSON.parse((init as any).body)).toEqual({
        namespace: 'snackbar/marksmith/github/macbook-ssh-verified',
        value: 'DONE',
      })
      return { ok: true, json: async () => ({ ok: true }) }
    }
    return {
      ok: true,
      json: async () => ({
        outstanding: [{
          id: 'imac-github-ssh',
          title: 'GitHub SSH',
          workspace: 'wizard',
          category: 'system',
          missingSteps: ['Re-register the wonderland GitHub SSH key'],
          steps: [{
            label: 'Re-register the wonderland GitHub SSH key',
            kind: 'secret',
            namespace: 'snackbar/marksmith/github/macbook-ssh-verified',
            doneOnly: true,
            actionLabel: 'Mark done',
            mode: 'manual',
            device: 'wonderland',
          }],
        }],
        count: 1,
        stepCount: 1,
      }),
    }
  }))
  const wrapper = mount(SetupStoriesPanel, { global: { plugins: [createPinia()] } })
  await flushPromises()
  expect(wrapper.find('input[type="password"]').exists()).toBe(false)
  const done = wrapper.findAll('button').find(b => b.text().includes('Mark done'))!
  await done.trigger('click')
  await flushPromises()
  wrapper.unmount()
})

it('public-key copy is not labelled as a Terminal command', async () => {
  const pubkey = 'ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAII+y2RI/ku+eGru3jeiObWueh8FHl0kq/LzwGf2jPkyv macbook'
  vi.stubGlobal('fetch', vi.fn(async () => ({
    ok: true,
    json: async () => ({
      outstanding: [{
        id: 'imac-github-ssh',
        title: 'GitHub SSH keys',
        workspace: 'wizard',
        category: 'system',
        missingSteps: ['Re-register the agentdigital GitHub SSH key'],
        steps: [{
          label: 'Re-register the agentdigital GitHub SSH key',
          kind: 'secret',
          namespace: 'snackbar/marksmith/github/imac-ssh-verified',
          copyText: pubkey,
          action: 'imac-github-ssh',
          actionLabel: 'Verify agentdigital GitHub SSH',
        }],
      }],
      count: 1,
      stepCount: 1,
    }),
  })))
  const writeText = vi.fn(async () => undefined)
  vi.stubGlobal('navigator', { clipboard: { writeText } })
  const wrapper = mount(SetupStoriesPanel, { global: { plugins: [createPinia()] } })
  await flushPromises()
  expect(wrapper.text()).toContain('Public key — paste it only where a settings page asks for it, not in Terminal')
  expect(wrapper.find('.setup-steps__copy-btn').attributes('title')).toBe('Copy public key')
  await wrapper.find('.setup-steps__copy-btn').trigger('click')
  await flushPromises()
  expect(writeText).toHaveBeenCalledWith(pubkey)
  expect(wrapper.text()).toContain('Public key copied')
  expect(wrapper.text()).not.toContain('paste it in Terminal')
  wrapper.unmount()
})

it('story mode: no category nav above panel, category in slide subtitle', async () => {
  const stories = [
    { id: 'exposed-keys-rotation', title: 'Exposed keys', workspace: 'wizard', category: 'system', missingSteps: ['Rotate key'], steps: [{ label: 'Rotate key', kind: 'secret', namespace: 'snackbar/x' }] },
    { id: 'photos-takeout', title: 'Google Photos — Takeout reclaim', workspace: 'wizard', category: 'maintenance', missingSteps: ['Create export'], steps: [{ label: 'Create export', kind: 'secret', namespace: 'snackbar/y' }] },
  ]
  vi.stubGlobal('fetch', vi.fn(async () => ({
    ok: true,
    json: async () => ({ outstanding: stories, count: 2, stepCount: 2 }),
  })))
  const wrapper = mount(SetupStoriesPanel, { global: { plugins: [createPinia()] } })
  await flushPromises()
  expect(wrapper.find('.setup-steps__categories').exists()).toBe(false)
  expect(wrapper.find('.setup-steps__group').exists()).toBe(false)
  expect(wrapper.text()).toContain('Exposed keys · System')
  expect(wrapper.text()).toContain('Step 1 of 2')
  const button = (label: string) => wrapper.findAll('button').find(b => b.text().includes(label))!
  await button('Next').trigger('click')
  await flushPromises()
  expect(wrapper.text()).toContain('Google Photos — Takeout reclaim · Maintenance')
  wrapper.unmount()
})

it('decision and action steps clear in-slide; parked note inside panel', async () => {
  const stories = [{
    id: 'exposed-keys-rotation', title: 'Exposed keys', workspace: 'wizard',
    category: 'system', parkedUntil: '2026-12-28',
    parkedNote: 'Parked by Fred until Mon 28 Dec 2026',
    missingSteps: ['Check for a GitHub OAuth app', 'Confirm MacBook secret re-audit'],
    steps: [
      { label: 'Check for a GitHub OAuth app', kind: 'secret', namespace: 'snackbar/wp-operations/github-oauth/decision', detail: 'Look for callback https://agentdigital.co/callback', link: 'https://github.com/settings/developers', linkLabel: 'Open GitHub Developer settings', choices: [{ value: 'DELETED', label: 'Deleted the app' }, { value: 'NONE-FOUND', label: 'No such app — record confirm-none' }] },
      { label: 'Confirm MacBook secret re-audit', kind: 'secret', namespace: 'snackbar/marksmith/security/macbook-reaudit', detail: 'Run the re-audit from here', action: 'macbook-reaudit', actionLabel: 'Run MacBook secret re-audit' },
    ],
  }]
  let remaining = stories
  const fetchMock = vi.fn(async (url: string, init?: RequestInit) => {
    const path = String(url)
    if (path.endsWith('/secret')) {
      expect(JSON.parse((init as any).body).value).toBe('NONE-FOUND')
      remaining = [{ ...stories[0], missingSteps: stories[0].missingSteps.slice(1), steps: stories[0].steps.slice(1) }]
    }
    if (path.endsWith('/action')) {
      expect(JSON.parse((init as any).body)).toEqual({ action: 'macbook-reaudit' })
      remaining = []
      return { ok: true, json: async () => ({ ok: true, verified: true, detail: 'Scanned 10 tracked files: clean.' }) }
    }
    return { ok: true, json: async () => ({ outstanding: remaining, count: remaining.length, stepCount: remaining[0]?.steps.length ?? 0 }) }
  })
  vi.stubGlobal('fetch', fetchMock)
  const wrapper = mount(SetupStoriesPanel, { global: { plugins: [createPinia()] } })
  await flushPromises()
  expect(wrapper.find('.setup-steps__group').exists()).toBe(false)
  expect(wrapper.find('#setup-steps-heading').exists()).toBe(false)
  expect(wrapper.text()).toContain('Parked by Fred until Mon 28 Dec 2026')
  expect(wrapper.find('input[type="password"]').exists()).toBe(false)
  const button = (label: string) => wrapper.findAll('button').find(b => b.text().includes(label))!
  await button('No such app').trigger('click')
  await flushPromises()
  expect(wrapper.text()).toContain('Confirm MacBook secret re-audit')
  expect(wrapper.find('input[type="password"]').exists()).toBe(false)
  await button('Run MacBook secret re-audit').trigger('click')
  await flushPromises()
  expect(wrapper.text()).toContain('All setup steps complete')
  wrapper.unmount()
})
