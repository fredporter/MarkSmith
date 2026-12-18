/**
 * @module stores/setupStories
 * @description Outstanding Setup Stories: toolbar badge count + Setup tab.
 * A story is outstanding while its required Snackbar namespaces are absent.
 * Presence is metadata only; secret values never reach the frontend.
 */
import { defineStore } from 'pinia'
import { computed, ref } from 'vue'
import { UCORE_BASE } from '../api/base'

export interface SetupStory {
  id: string
  title: string
  workspace: string
  start: string
  url: string
  missingSteps: string[]
}

export const useSetupStoriesStore = defineStore('setupStories', () => {
  const outstanding = ref<SetupStory[]>([])
  const loaded = ref(false)
  const count = computed(() => outstanding.value.length)
  const hasOutstanding = computed(() => count.value > 0)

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

  return { outstanding, loaded, count, hasOutstanding, refresh }
})
