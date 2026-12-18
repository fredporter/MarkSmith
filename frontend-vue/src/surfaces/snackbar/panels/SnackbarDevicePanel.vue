<template>
  <section class="device-panel" aria-label="Device">
    <nav class="device-panel__switch" aria-label="Device sections">
      <button
        v-for="section in sections"
        :key="section.id"
        type="button"
        class="usx-btn device-panel__btn"
        :class="{ 'device-panel__btn--active': active === section.id }"
        :aria-pressed="active === section.id"
        :title="section.label"
        @click="select(section.id)"
      >
        <UIcon :name="section.icon" aria-hidden="true" />
        <span class="device-panel__label">{{ section.label }}</span>
        <span v-if="countFor(section.id) !== null" class="device-panel__count">{{ countFor(section.id) }}</span>
      </button>
    </nav>

    <div class="device-panel__body">
      <header class="device-panel__header">
        <h2>{{ activeSection.label }}</h2>
        <div class="device-panel__views" role="group" aria-label="View">
          <button type="button" class="usx-btn" :class="{ 'usx-btn--primary': view === 'cards' }"
            :aria-pressed="view === 'cards'" aria-label="Cards view" title="Cards view" @click="view = 'cards'">
            <UIcon name="grid_view" aria-hidden="true" /></button>
          <button type="button" class="usx-btn" :class="{ 'usx-btn--primary': view === 'list' }"
            :aria-pressed="view === 'list'" aria-label="List view" title="List view" @click="view = 'list'">
            <UIcon name="view_list" aria-hidden="true" /></button>
        </div>
      </header>

      <SnackbarContactsPanel v-if="active === 'contacts'" />
      <SnackbarAppsPanel v-else-if="active === 'apps'" :mission-id="missionId" />
      <SnackbarInstall v-else-if="active === 'install'" />
      <template v-else>
        <p class="device-panel__intro">{{ intro }}</p>
        <p v-if="syncMeta" class="device-panel__intro">{{ syncMeta }}</p>
        <ul class="device-panel__records" :class="`device-panel__records--${view}`">
          <li v-for="record in records" :key="record.id" class="device-panel__record">
            <span class="device-panel__record-icon" aria-hidden="true"><UIcon :name="activeSection.icon" /></span>
            <strong>{{ record.title }}</strong>
            <span class="device-panel__record-meta">{{ record.meta }}</span>
            <p v-if="record.updated">{{ record.updated }}</p>
          </li>
          <li v-if="!records.length" class="device-panel__record">
            <strong>No records yet</strong>
            <p>Enable a collection below, then sync from Snackbar.</p>
          </li>
        </ul>
        <SnackbarCollectionsPanel :collections="collections" @saved="loadSyncPoints" />
        <RouterLink v-if="active === 'lists'" class="usx-btn" to="/workflow?tab=tasks">Open binder tasks</RouterLink>
      </template>
    </div>
  </section>
</template>

<script lang="ts">
export const DEVICE_SECTIONS = [
  { id: 'lists', label: 'Reminders', icon: 'list_alt' },
  { id: 'contacts', label: 'Contacts', icon: 'contacts' },
  { id: 'notes', label: 'Notes', icon: 'note' },
  { id: 'mail', label: 'Mail', icon: 'mail' },
  { id: 'calendar', label: 'Calendar', icon: 'calendar_month' },
  { id: 'files', label: 'Files', icon: 'folder' },
  { id: 'apps', label: 'Applications', icon: 'apps' },
  { id: 'install', label: 'Install', icon: 'install_desktop' },
] as const;

export type DeviceSectionId = (typeof DEVICE_SECTIONS)[number]['id'];
</script>

<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import UIcon from '../../../skills/atoms/UIcon.vue';
import SnackbarAppsPanel from './SnackbarAppsPanel.vue';
import SnackbarContactsPanel from './SnackbarContactsPanel.vue';
import SnackbarInstall from './SnackbarInstall.vue';
import SnackbarCollectionsPanel, { type CollectionRow } from './SnackbarCollectionsPanel.vue';

const COUNT_KEYS: Partial<Record<DeviceSectionId, string>> = {
  lists: 'tasks', contacts: 'contacts', notes: 'notes', mail: 'mail', calendar: 'calendar', files: 'files',
};
const INTROS: Partial<Record<DeviceSectionId, string>> = {
  lists: 'Apple Reminders synced into your User Vault. Binder lists appear in Workflow.',
  notes: 'Apple Notes synced into your User Vault live here.',
  mail: 'Apple Mail records synced into your User Vault live here.',
  calendar: 'Apple Calendar records synced into your User Vault live here.',
  files: 'Binder mirror files on this device.',
};

const counts = ref<Record<string, number> | null>(null);
const collections = ref<CollectionRow[]>([]);
const lastSync = ref<string | null>(null);
const records = ref<{ id: string; title: string; meta: string; updated: string }[]>([]);
const view = ref<'cards' | 'list'>('cards');
async function loadSyncPoints() {
  try {
    const r = await fetch('/api/snackbar/device-sync-points'); const d = await r.json();
    counts.value = Object.fromEntries((d.sync_points || []).map((p: any) => [p.kind, p.count]));
    collections.value = d.collections || [];
    lastSync.value = (d.sync_points || []).find((p: any) => p.last_sync)?.last_sync ?? null;
  } catch {}
}
async function loadRecords() {
  const kind = COUNT_KEYS[active.value];
  if (!kind) { records.value = []; return; }
  try {
    const r = await fetch('/api/snackbar/device-records?kind=' + kind + '&limit=60');
    records.value = (await r.json()).records || [];
  } catch { records.value = []; }
}
onMounted(async () => { await loadSyncPoints(); await loadRecords(); });
const route = useRoute();
const router = useRouter();

const sections = DEVICE_SECTIONS;
const active = computed<DeviceSectionId>(() => {
  const section = String(route.query.section || '');
  return DEVICE_SECTIONS.some((entry) => entry.id === section)
    ? (section as DeviceSectionId)
    : 'lists';
});
const activeSection = computed(() => DEVICE_SECTIONS.find((s) => s.id === active.value)!);
const intro = computed(() => INTROS[active.value] ?? '');
const missionId = computed(() => {
  const mission = String(route.query.mission || '').trim();
  return mission || undefined;
});

function countFor(id: DeviceSectionId): string | null {
  const key = COUNT_KEYS[id];
  if (!key || !counts.value || typeof counts.value[key] !== 'number') return null;
  return counts.value[key].toLocaleString();
}


const syncMeta = computed(() => {
  const count = countFor(active.value);
  const parts = [count === null ? null : count + ' records',
    lastSync.value ? 'last sync ' + lastSync.value : null].filter(Boolean);
  return parts.join(' · ');
});
watch(active, loadRecords);

function select(id: DeviceSectionId) {
  void router.replace({ query: { ...route.query, tab: 'device', section: id } });
}
</script>

<style scoped>
/* Outlook layout: sections down the left column, content in the main area. */
.device-panel {
  display: grid;
  grid-template-columns: 12rem minmax(0, 1fr);
  align-items: start;
  gap: var(--usx-spacing-md);
  min-inline-size: 0;
}
.device-panel__switch {
  position: sticky;
  top: var(--usx-spacing-md);
  display: flex;
  flex-direction: column;
  border: var(--usx-border-width) solid var(--usx-color-border);
  border-radius: var(--usx-radius-md);
  overflow: hidden;
  background: var(--usx-color-surface-variant);
}
.device-panel__btn {
  min-height: var(--usx-touch-min);
  margin: 0;
  border: 0;
  border-radius: 0;
  box-shadow: none;
  justify-content: flex-start;
  gap: var(--usx-spacing-sm);
  padding-inline: var(--usx-spacing-md);
  font-size: var(--usx-font-size-sm);
  white-space: nowrap;
  background: transparent;
  color: var(--usx-color-on-surface-muted);
}
.device-panel__btn:hover,
.device-panel__btn--active {
  background: var(--usx-color-primary);
  color: var(--usx-color-on-primary);
}
.device-panel__btn:focus-visible {
  outline: 2px solid var(--usx-color-primary);
  outline-offset: -3px;
}
.device-panel__count {
  margin-inline-start: auto;
  font-size: var(--usx-font-size-sm);
  opacity: 0.8;
}
.device-panel__body {
  display: grid;
  gap: var(--usx-spacing-md);
  min-inline-size: 0;
  justify-items: start;
}
.device-panel__body > * { inline-size: 100%; min-inline-size: 0; }
.device-panel__header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--usx-spacing-md);
}
.device-panel__header h2 { margin: 0; font-size: var(--usx-font-size-xl); }
.device-panel__views { display: flex; gap: var(--usx-spacing-xs); flex: 0 0 auto; }
.device-panel__intro { margin: 0; color: var(--usx-color-on-surface-muted); overflow-wrap: anywhere; }
.device-panel__records { display: grid; gap: var(--usx-spacing-sm); margin: 0; padding: 0; list-style: none; }
.device-panel__records--cards { grid-template-columns: repeat(auto-fill, minmax(min(100%, 16rem), 1fr)); }
.device-panel__records--list { grid-template-columns: minmax(0, 1fr); }
.device-panel__record {
  display: grid;
  gap: var(--usx-spacing-xs);
  align-content: start;
  padding: var(--usx-card-padding);
  background: var(--usx-color-surface-variant);
  border: var(--usx-border-width) solid var(--usx-color-border);
  border-radius: var(--usx-radius-lg);
  min-inline-size: 0;
}
.device-panel__records--list .device-panel__record {
  grid-template-columns: auto minmax(0, 1fr) auto;
  align-items: center;
}
.device-panel__records--list .device-panel__record p { grid-column: 2 / -1; }
.device-panel__record-icon { display: flex; color: var(--usx-color-primary); }
.device-panel__record strong, .device-panel__record p { overflow-wrap: anywhere; }
.device-panel__record p { margin: 0; color: var(--usx-color-on-surface-muted); font-size: var(--usx-font-size-sm); }
.device-panel__record-meta { color: var(--usx-color-on-surface-muted); font-size: var(--usx-font-size-sm); }
/* Narrow shells: the left column becomes a compact icon rail. */
@media (max-width: 40rem) {
  .device-panel { grid-template-columns: 3.5rem minmax(0, 1fr); }
  .device-panel__btn { justify-content: center; padding-inline: var(--usx-spacing-sm); }
  .device-panel__label, .device-panel__count { display: none; }
}
</style>
