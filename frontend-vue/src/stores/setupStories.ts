/**
 * @module stores/setupStories
 * @description Outstanding Setup Steps: toolbar badge + Setup Steps tab.
 * Counts are steps to complete, flattened across stories.
 * A story is outstanding while its required SnackMachine namespaces are absent.
 * Presence is metadata only; secret values never reach the frontend.
 */
import { defineStore } from 'pinia'
import { computed, ref } from 'vue'
import { UCORE_BASE } from '../api/base'

export type SetupCategory = 'system' | 'vault' | 'maintenance' | 'user'
export const SETUP_CATEGORIES: Array<{ id: SetupCategory; label: string }> = [
  { id: 'system', label: 'System' },
  { id: 'vault', label: 'Vault' },
  { id: 'maintenance', label: 'Maintenance' },
  { id: 'user', label: 'User' },
]
export function categoryLabel(category: SetupCategory): string {
  return SETUP_CATEGORIES.find(c => c.id === category)?.label ?? 'User'
}

export type SetupMode = 'one-click' | 'paste' | 'manual'

export interface SetupStep {
  id: string
  mode?: SetupMode
  device?: string
  devices?: string[]
  label: string
  kind: string
  namespace: string
  storyId: string
  storyTitle: string
  workspace: string
  category: SetupCategory
  detail?: string
  link?: string
  linkLabel?: string
  choices?: Array<{ value: string; label: string }>
  action?: string
  actionLabel?: string
  copyText?: string
  doneOnly?: boolean
  secretFallback?: boolean
  parkedUntil?: string
  parkedNote?: string
}

export interface PeerState {
  device: string
  known: boolean
  stories?: number
  steps?: number
  catalogue?: string
  aligned?: boolean
  syncedAt?: string
}

export interface ParkedStory {
  id: string
  title: string
  category?: SetupCategory
  parkedUntil?: string
  parkedNote?: string
  stepCount: number
}

export interface SetupStory {
  id: string
  title: string
  workspace: string
  category?: SetupCategory
  missingSteps: string[]
  parkedUntil?: string
  parkedNote?: string
  steps?: Array<{ label: string; kind: string; namespace: string; detail?: string; link?: string; linkLabel?: string; choices?: Array<{ value: string; label: string }>; action?: string; actionLabel?: string; copyText?: string; doneOnly?: boolean; secretFallback?: boolean; mode?: SetupMode; device?: string; devices?: string[] }>
}

// Step titles renumber as steps complete; strip any baked-in
// "Step N:" prefix so the wizard's live position is the only number.
export function stepTitle(label: string): string {
  const stripped = label.replace(/^Step \d+:\s*/i, '')
  return stripped.charAt(0).toUpperCase() + stripped.slice(1)
}

export const useSetupStoriesStore = defineStore('setupStories', () => {
  const outstanding = ref<SetupStory[]>([])
  const parked = ref<ParkedStory[]>([])
  const peers = ref<PeerState[]>([])
  const catalogue = ref('')
  const device = ref('')
  const loaded = ref(false)
  const count = computed(() => outstanding.value.length)
  const steps = computed<SetupStep[]>(() =>
    outstanding.value.flatMap(story =>
      (story.steps?.length
        ? story.steps
        : story.missingSteps.map(label => ({ label, kind: 'secret', namespace: '', detail: undefined, link: undefined, linkLabel: undefined, choices: undefined, action: undefined, actionLabel: undefined, copyText: undefined, doneOnly: undefined, secretFallback: undefined, mode: undefined, device: undefined, devices: undefined }))
      ).map(step => ({
        // Stable identity across renumbering: a remaining step keeps
        // its id when an earlier step completes and it moves up.
        id: `${story.id}:${step.namespace || step.kind}`,
        label: stepTitle(step.label),
        kind: step.kind,
        namespace: step.namespace,
        storyId: story.id,
        storyTitle: story.title,
        workspace: story.workspace,
        category: story.category ?? 'user',
        detail: step.detail,
        link: step.link,
        linkLabel: step.linkLabel,
        choices: step.choices,
        action: step.action,
        actionLabel: step.actionLabel,
        copyText: step.copyText,
        mode: step.mode,
        device: step.device ?? device.value,
        devices: step.devices,
        doneOnly: step.doneOnly,
        secretFallback: step.secretFallback,
        parkedUntil: story.parkedUntil,
        parkedNote: story.parkedNote,
      })),
    ),
  )
  const totalSteps = computed(() => steps.value.length)
  // Grouped by category for the Setup tab sections; the cog badge
  // total (totalSteps) is unchanged across all categories.
  const groups = computed(() => SETUP_CATEGORIES.map(({ id, label }) => {
    const stories = outstanding.value.filter(
      story => (story.category ?? 'user') === id)
    return { id, label, stories, storyCount: stories.length,
             stepCount: stories.reduce(
               (n, story) => n + story.missingSteps.length, 0) }
  }))
  const categoryCounts = computed(() => Object.fromEntries(
    groups.value.map(g => [g.id, g.stepCount])) as Record<SetupCategory, number>)
  const hasOutstanding = computed(() => totalSteps.value > 0)

  async function refresh() {
    try {
      const res = await fetch(`${UCORE_BASE}/api/setup-stories`)
      if (!res.ok) return
      const data = await res.json()
      outstanding.value = Array.isArray(data.outstanding)
        ? data.outstanding
        : []
      parked.value = Array.isArray(data.parked) ? data.parked : []
      peers.value = Array.isArray(data.peers) ? data.peers : []
      catalogue.value = typeof data.catalogue === 'string' ? data.catalogue : ''
      device.value = typeof data.device === 'string' ? data.device : ''
      loaded.value = true
    } catch {
      // Backend offline: keep last known count, badge simply stays.
    }
  }

  return { outstanding, parked, peers, catalogue, device, loaded, count, steps, totalSteps, groups, categoryCounts, hasOutstanding, refresh }
})
