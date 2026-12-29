<template>
  <div class="snackbar-status">
    <article v-for="card in cards" :key="card.id" class="snackbar-status__card">
      <header>
        <span class="snackbar-status__icon" aria-hidden="true"><UIcon :name="card.icon" /></span>
        <h3>{{ card.title }}</h3>
        <span class="snackbar-status__badge" :data-status="card.status">{{ card.status }}</span>
      </header>
      <p>{{ card.detail }}</p>
      <RouterLink class="usx-btn" :to="card.to">{{ card.action }}</RouterLink>
    </article>
    <p v-if="error" class="snackbar-status__error" role="alert">{{ error }}</p>
  </div>
</template>
<script setup lang="ts">
import { computed, onMounted, ref } from 'vue';
import { RouterLink } from 'vue-router';
import UIcon from '../../../skills/atoms/UIcon.vue';

// Dashboard status cards: live registry + device sync-points only.
// No invented health — planned/setup states are shown as they are.
type Snack = { id: string; status: string };
type SyncPoint = { label: string; count: number; last_sync: string | null; status: string };
const snacks = ref<Snack[]>([]);
const schedules = ref<unknown[]>([]);
const secretStatus = ref('');
const syncPoints = ref<SyncPoint[]>([]);
const collectionsEnabled = ref(0);
const collectionsTotal = ref(0);
const error = ref('');

async function getJson(path: string) {
  const response = await fetch(path);
  if (!response.ok) throw new Error(`${path} ${response.status}`);
  return response.json();
}
onMounted(async () => {
  try {
    const [registry, points] = await Promise.all([
      getJson('/api/registry'),
      getJson('/api/snackbar/device-sync-points'),
    ]);
    snacks.value = registry.snacks ?? registry.skills?.device ?? [];
    schedules.value = registry.schedules ?? [];
    secretStatus.value = registry.secretStore?.status ?? '';
    syncPoints.value = points.sync_points ?? [];
    collectionsTotal.value = (points.collections ?? []).length;
    collectionsEnabled.value = (points.collections ?? []).filter((c: { enabled: boolean }) => c.enabled).length;
  } catch (e) {
    error.value = `Could not load Snackbar status: ${e instanceof Error ? e.message : e}`;
  }
});
const snackStatus = (id: string) => snacks.value.find(s => s.id === id)?.status ?? 'setup';
const liveSync = computed(() => syncPoints.value.filter(p => p.status === 'live'));
const lastSync = computed(() => liveSync.value.map(p => p.last_sync).filter(Boolean).sort().at(-1) ?? null);
const cards = computed(() => [
  {
    id: 'sync', icon: 'sync', title: 'Sync',
    status: liveSync.value.length ? 'live' : 'setup',
    detail: syncPoints.value.length
      ? `${liveSync.value.map(p => `${p.label} ${p.count.toLocaleString()}`).join(' · ') || 'No live sync points'}${lastSync.value ? ` — last sync ${new Date(lastSync.value).toLocaleString()}` : ''}. Collections ${collectionsEnabled.value}/${collectionsTotal.value} enabled.`
      : 'Apple sync points per workspace and binder.',
    to: { path: '/snackbar', query: { tab: 'device' } }, action: 'Open Device',
  },
  {
    id: 'popcorn', icon: 'theaters', title: 'SnackShack menu',
    status: snackStatus('snackbar-popcorn-menu'),
    detail: 'Menu-bar launcher for surfaces and routines.',
    to: { path: '/snackbar', query: { tab: 'snacks' } }, action: 'Open Snacks',
  },
  {
    id: 'secret-store', icon: 'key', title: 'Secret Store',
    status: snackStatus('snackbar-secret-store'),
    detail: secretStatus.value || 'Keychain-backed secrets broker, metadata only to agents.',
    to: { path: '/snackbar', query: { tab: 'snacks' } }, action: 'Open Snacks',
  },
  {
    id: 'routines', icon: 'auto_mode', title: 'Routines',
    status: schedules.value.length ? 'live' : 'setup',
    detail: schedules.value.length
      ? `${schedules.value.length} scheduled Snacks and Skills on Cronova.`
      : 'Cronova scheduler for Snacks and Skills.',
    to: { path: '/snackbar', query: { tab: 'automation' } }, action: 'Open Routines',
  },
]);
</script>
<style scoped>
.snackbar-status { display:grid; gap:var(--usx-spacing-md); grid-template-columns:repeat(auto-fill,minmax(min(100%,20rem),1fr)); align-items:start; }
.snackbar-status__card {
  box-sizing:border-box; min-width:0; padding:var(--usx-card-padding);
  background:var(--usx-color-surface-variant);
  border:var(--usx-border-width) solid var(--usx-color-border);
  border-radius:var(--usx-radius-lg);
  display:flex; flex-direction:column; gap:var(--usx-spacing-sm); align-items:flex-start;
}
.snackbar-status__card header { display:flex; align-items:center; gap:var(--usx-spacing-sm); min-width:0; }
.snackbar-status__card h3 { font-size:var(--usx-font-size-lg); margin:0; }
.snackbar-status__card p { margin:0; color:var(--usx-color-on-surface-muted); font-size:var(--usx-font-size-sm); overflow-wrap:anywhere; }
.snackbar-status__icon {
  flex:0 0 auto; width:2.25rem; height:2.25rem; border-radius:var(--usx-radius-md);
  display:flex; align-items:center; justify-content:center;
  background:var(--usx-color-surface); color:var(--usx-color-primary);
  border:var(--usx-border-width) solid var(--usx-color-border);
}
.snackbar-status__badge {
  font-size:var(--usx-font-size-xs); font-weight:var(--usx-font-weight-semibold);
  padding:var(--usx-spacing-xs) var(--usx-spacing-sm); border-radius:var(--usx-radius-full);
  background:var(--usx-color-surface); color:var(--usx-color-on-surface-muted);
  border:var(--usx-border-width) solid var(--usx-color-border); text-transform:capitalize;
}
.snackbar-status__error { color:var(--usx-color-error); margin:0; }
@media (max-width:480px) { .snackbar-status { grid-template-columns:minmax(0,1fr); } }
</style>
