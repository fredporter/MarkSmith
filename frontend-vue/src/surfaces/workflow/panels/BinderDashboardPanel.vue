<template>
  <section v-if="dashboard?.enabled" class="binder-dashboard" :aria-label="dashboard.title">
    <div class="binder-dashboard__header">
      <h3><UIcon name="dashboard" aria-hidden="true" /> {{ dashboard.title }}</h3>
      <span v-if="dashboard.bundled" class="binder-dashboard__bundled">Bundled in this binder</span>
    </div>
    <div class="binder-dashboard__grid">
      <article v-if="show('shows') && dashboard.shows.length" class="binder-dashboard__card">
        <h4>Shows</h4>
        <ul>
          <li v-for="showItem in dashboard.shows" :key="showItem.name">
            <strong>{{ showItem.name }}</strong>
            <span v-if="showItem.detail">{{ showItem.detail }}</span>
          </li>
        </ul>
      </article>
      <article v-if="show('tasks')" class="binder-dashboard__card">
        <h4>Tasks</h4>
        <p class="binder-dashboard__stat">{{ dashboard.tasks.open }} open · {{ dashboard.tasks.done }} done</p>
        <ul>
          <li v-for="task in dashboard.tasks.next" :key="task">{{ task }}</li>
        </ul>
        <p v-if="!dashboard.tasks.next.length">No open tasks in TASKS.md.</p>
      </article>
      <article v-if="show('forecast')" class="binder-dashboard__card">
        <h4>Forecast</h4>
        <template v-if="dashboard.forecast.latest">
          <p class="binder-dashboard__stat">{{ dashboard.forecast.latest.title }}</p>
          <span>{{ dashboard.forecast.latest.filename }}</span>
        </template>
        <p v-else>No forecast filed yet.</p>
      </article>
      <article v-if="show('documents')" class="binder-dashboard__card">
        <h4>Documents</h4>
        <p class="binder-dashboard__stat">{{ dashboard.documents.count }} records</p>
        <ul>
          <li v-for="doc in dashboard.documents.recent" :key="doc.filename">{{ doc.title }}</li>
        </ul>
      </article>
      <article v-if="show('contacts')" class="binder-dashboard__card">
        <h4>Contacts</h4>
        <p class="binder-dashboard__stat">{{ dashboard.contacts.count }}</p>
        <span>in CONTACTS.md</span>
      </article>
      <article v-if="show('imports')" class="binder-dashboard__card">
        <h4>Imports</h4>
        <p class="binder-dashboard__stat">{{ dashboard.imports.count }}</p>
        <span v-if="dashboard.imports.latest">Latest: {{ dashboard.imports.latest }}</span>
        <span v-else>Nothing in _imports yet.</span>
      </article>
    </div>
  </section>
</template>

<script setup lang="ts">
import { ref, watch } from "vue";
import UIcon from "@/skills/atoms/UIcon.vue";

interface Dashboard {
  title: string;
  enabled: boolean;
  bundled: boolean;
  widgets: string[];
  shows: { name: string; detail: string }[];
  tasks: { open: number; done: number; next: string[] };
  contacts: { count: number };
  documents: { count: number; recent: { title: string; filename: string }[] };
  forecast: { latest: { title: string; filename: string } | null };
  imports: { count: number; latest: string | null };
}

const props = defineProps<{ binder: string }>();
const dashboard = ref<Dashboard | null>(null);
const show = (widget: string) => dashboard.value?.widgets.includes(widget) ?? false;

watch(
  () => props.binder,
  async (binder, _previous, onCleanup) => {
    let current = true;
    onCleanup(() => { current = false; });
    dashboard.value = null;
    if (!binder) return;
    try {
      const res = await fetch(`/api/binder/${encodeURIComponent(binder)}/dashboard`);
      if (!res.ok) return;
      const data = await res.json();
      if (current) dashboard.value = data.dashboard ?? null;
    } catch {
      if (current) dashboard.value = null;
    }
  },
  { immediate: true },
);
</script>

<style scoped>
.binder-dashboard {
  display: grid;
  gap: var(--usx-spacing-sm);
  min-width: 0;
  padding: var(--usx-spacing-md);
  border: var(--usx-border-width) solid var(--usx-color-border);
  border-radius: var(--usx-radius-md);
  background: var(--usx-color-surface);
}
.binder-dashboard__header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: var(--usx-spacing-sm);
}
.binder-dashboard__header h3 { margin: 0; font-size: var(--usx-font-size-lg); }
.binder-dashboard__bundled { color: var(--usx-color-on-surface-muted); font-size: var(--usx-font-size-sm); }
.binder-dashboard__grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 14rem), 1fr));
  gap: var(--usx-spacing-sm);
  min-width: 0;
}
.binder-dashboard__card {
  display: grid;
  align-content: start;
  gap: var(--usx-spacing-xs);
  min-width: 0;
  padding: var(--usx-spacing-md);
  border: var(--usx-border-width) solid var(--usx-color-border);
  border-radius: var(--usx-radius-md);
}
.binder-dashboard__card h4, .binder-dashboard__card p { margin: 0; }
.binder-dashboard__card ul {
  display: grid;
  gap: var(--usx-spacing-xs);
  margin: 0;
  padding: 0;
  list-style: none;
}
.binder-dashboard__card li { display: grid; gap: var(--usx-spacing-xs); overflow-wrap: anywhere; }
.binder-dashboard__card span { color: var(--usx-color-on-surface-muted); overflow-wrap: anywhere; }
.binder-dashboard__stat { font-size: var(--usx-font-size-lg); font-weight: var(--usx-font-weight-semibold); }
</style>
