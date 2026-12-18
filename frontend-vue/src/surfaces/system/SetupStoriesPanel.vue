<template>
  <section class="system-panel settings-card" aria-labelledby="setup-stories-heading">
    <div class="settings-heading">
      <h2 id="setup-stories-heading" class="surface__panel-title">Setup Story</h2>
      <button type="button" class="usx-btn" @click="store.refresh()">
        <UIcon name="refresh" />Re-check
      </button>
    </div>
    <p>Outstanding setup stories. Each runs in the browser, one step at a
      time, secrets straight to the Snackbar Secret Store.</p>
    <article v-for="story in store.outstanding" :key="story.id">
      <h3>{{ story.title }}</h3>
      <ul>
        <li v-for="step in story.missingSteps" :key="step">{{ step }}</li>
      </ul>
      <p>Start (the only terminal step): <code>{{ story.start }}</code></p>
      <a class="usx-btn" :href="story.url" target="_blank" rel="noopener">
        <UIcon name="open_in_new" />Open story
      </a>
    </article>
    <p v-if="store.loaded && !store.hasOutstanding" role="status">
      All setup stories complete.
    </p>
  </section>
</template>

<script setup lang="ts">
/**
 * @component SetupStoriesPanel
 * @description Settings > Setup tab. Rendered only while setup stories
 * are outstanding; the tab itself is conditional in SystemSurface.
 * @category surfaces/system
 */
import { onMounted } from 'vue'
import UIcon from '../../skills/atoms/UIcon.vue'
import { useSetupStoriesStore } from '../../stores/setupStories'

const store = useSetupStoriesStore()
onMounted(() => store.refresh())
</script>
