/**
 * @module stores/setupStories
 * @description Outstanding Setup Steps: toolbar badge + Setup Steps tab.
 * Counts are steps to complete, flattened across stories.
 * A story is outstanding while its required Snackbar namespaces are absent.
 * Presence is metadata only; secret values never reach the frontend.
 */
import { defineStore } from 'pinia'
import { computed, ref } from 'vue'
import { UCORE_BASE } from '../api/base'

export interface SetupStep {
  id: string
  label: string
  kind: string
  namespace: string
  storyId: string
  storyTitle: string
  workspace: string
  detail?: string
  link?: string
  linkLabel?: string
}

export interface SetupStory {
  id: string
  title: string
  workspace: string
  missingSteps: string[]
  steps?: Array<{ label: string; kind: string; namespace: string; detail?: string; link?: string; linkLabel?: string }>
}

// Step titles renumber as steps complete; strip any baked-in
// "Step N:" prefix so the wizard's live position is the only number.
export function stepTitle(label: string): string {
  const stripped = label.replace(/^Step \d+:\s*/i, '')
  return stripped.charAt(0).toUpperCase() + stripped.slice(1)
}

export const useSetupStoriesStore = defineStore('setupStories', () => {
  const outstanding = ref<SetupStory[]>([])
  const loaded = ref(false)
  const count = computed(() => outstanding.value.length)
  const steps = computed<SetupStep[]>(() =>
    outstanding.value.flatMap(story =>
      (story.steps?.length
        ? story.steps
        : story.missingSteps.map(label => ({ label, kind: 'secret', namespace: '', detail: undefined, link: undefined, linkLabel: undefined }))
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
        detail: step.detail,
        link: step.link,
        linkLabel: step.linkLabel,
      })),
    ),
  )
  const totalSteps = computed(() => steps.value.length)
  const hasOutstanding = computed(() => totalSteps.value > 0)

  async function refresh() {
    try {
      const res = await fetch(`${UCORE_BASE}/api/setup-stories`)
      if (!res.ok) return
      const data = await res.json()
      outstanding.value = Array.isArray(data.outstanding)
        ? data.outstanding
        : []
      loaded.value = true
    } catch {
      // Backend offline: keep last known count, badge simply stays.
    }
  }

  return { outstanding, loaded, count, steps, totalSteps, hasOutstanding, refresh }
})
