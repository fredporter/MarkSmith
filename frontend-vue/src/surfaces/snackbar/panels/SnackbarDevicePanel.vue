<template>
  <section class="device-panel" aria-label="Device">
    <div class="device-panel__switch" role="group" aria-label="Device sections">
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
      </button>
    </div>

    <div class="device-panel__body">
      <p class="device-panel__intro" v-if="counts">Consolidated Apple records: {{ counts.tasks }} reminders/tasks, {{ counts.contacts }} contacts, {{ counts.notes }} notes, {{ counts.calendar }} calendar, {{ counts.mail }} mail.</p>
      <template v-if="active === 'lists'">
        <p class="device-panel__intro">Apple Reminders synced into your User Vault. Binder lists appear in Workflow.</p>
        <RouterLink class="usx-btn" to="/workflow?tab=tasks">Open binder tasks</RouterLink>
      </template>
      <SnackbarContactsPanel v-else-if="active === 'contacts'" />
      <p v-else-if="active === 'notes'" class="device-panel__intro">Apple Notes synced into your User Vault live here.</p>
      <p v-else-if="active === 'mail'" class="device-panel__intro">Apple Mail records synced into your User Vault live here.</p>
      <p v-else-if="active === 'calendar'" class="device-panel__intro">Apple Calendar records synced into your User Vault live here.</p>
      <SnackbarAppsPanel v-else-if="active === 'apps'" :mission-id="missionId" />
      <SnackbarInstall v-else-if="active === 'install'" />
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
  { id: 'apps', label: 'Applications', icon: 'apps' },
  { id: 'install', label: 'Install', icon: 'install_desktop' },
] as const;

export type DeviceSectionId = (typeof DEVICE_SECTIONS)[number]['id'];
</script>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import UIcon from '../../../skills/atoms/UIcon.vue';
import SnackbarAppsPanel from './SnackbarAppsPanel.vue';
import SnackbarContactsPanel from './SnackbarContactsPanel.vue';
import SnackbarInstall from './SnackbarInstall.vue';

const counts = ref<any>(null);
onMounted(async () => { try { const r = await fetch('/api/snackbar/sync'); const d = await r.json(); counts.value = d.counts; } catch {} });
const route = useRoute();
const router = useRouter();

const sections = DEVICE_SECTIONS;
const active = computed<DeviceSectionId>(() => {
  const section = String(route.query.section || '');
  return DEVICE_SECTIONS.some((entry) => entry.id === section)
    ? (section as DeviceSectionId)
    : 'lists';
});
const missionId = computed(() => {
  const mission = String(route.query.mission || '').trim();
  return mission || undefined;
});

function select(id: DeviceSectionId) {
  void router.replace({ query: { ...route.query, tab: 'device', section: id } });
}
</script>

<style scoped>
/* Sections down the left, panel content beside them — one column of
   icon + label switch buttons, exactly the layout the user asked for. */
.device-panel {
  display: flex;
  align-items: flex-start;
  gap: var(--usx-spacing-md);
}
.device-panel__switch {
  position: sticky;
  top: var(--usx-spacing-md);
  flex: 0 0 10rem;
  text-align: left;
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
.device-panel__body {
  flex: 1;
  min-width: 0;
  max-width: 56rem;
  margin-inline: auto;
  width: 100%;
}
.device-panel__intro {
  color: var(--usx-color-on-surface-muted);
}
/* Narrow shells: the column becomes a compact icon rail. */
@media (max-width: 40rem) {
  .device-panel__switch {
    flex-basis: 3.5rem;
  }
  .device-panel__btn {
    justify-content: center;
    padding-inline: var(--usx-spacing-sm);
  }
  .device-panel__label {
    display: none;
  }
}
</style>
