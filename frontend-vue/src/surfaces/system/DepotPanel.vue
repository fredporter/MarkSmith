<template>
  <section class="depot" aria-labelledby="depot-heading">
    <div class="depot__head">
      <h2 id="depot-heading" class="depot__title">Depot</h2>
      <div class="depot__view" role="group" aria-label="Depot view">
        <button type="button" class="depot__pill" :class="{ 'depot__pill--on': view === 'cards' }"
          :aria-pressed="view === 'cards'" @click="view = 'cards'">Cards</button>
        <button type="button" class="depot__pill" :class="{ 'depot__pill--on': view === 'list' }"
          :aria-pressed="view === 'list'" @click="view = 'list'">List</button>
      </div>
    </div>
    <p class="depot__intro">
      Installed on this device via Depot<span v-if="device"> ({{ device }})</span>:
      pinned artifacts, versions and live status. Read-only — nothing is
      downloaded or changed from here.
    </p>
    <p v-if="deviceMismatch" class="depot__mismatch" role="status">
      Modules above are for {{ selectedDeviceName || selectedDevice }}; Depot is
      specific to this device<span v-if="device"> ({{ device }})</span> — open
      MarkSmith on {{ selectedDeviceName || selectedDevice }} to see its Depot.
    </p>
    <p v-if="loading" role="status">Loading Depot…</p>
    <p v-else-if="error" role="alert">{{ error }}</p>
    <p v-else-if="!items.length" role="status">No Depot items found on this device.</p>
    <ul v-else :class="view === 'cards' ? 'depot__grid' : 'depot__list'">
      <li v-for="item in items" :key="item.id" class="depot__card">
        <header class="depot__card-head">
          <strong>{{ item.name }}</strong>
          <UBadge :type="item.status === 'missing' ? 'warning' : 'info'" size="sm">{{ item.status }}</UBadge>
        </header>
        <dl class="depot__meta">
          <dt>Kind</dt><dd>{{ item.kind }}</dd>
          <template v-if="item.version"><dt>Version</dt><dd>{{ item.version }}</dd></template>
          <dt>Depot</dt><dd>{{ formatBytes(item.bytes) }}</dd>
          <template v-if="item.detail"><dt>Status</dt><dd>{{ item.detail }}</dd></template>
          <template v-if="item.sha256"><dt>SHA-256</dt><dd>{{ item.sha256.slice(0, 16) }}…</dd></template>
          <dt>Path</dt><dd>{{ item.path }}</dd>
        </dl>
      </li>
    </ul>
  </section>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue';
import UBadge from '../../skills/atoms/UBadge.vue';

export interface DepotItem {
  id: string; name: string; kind: string; status: string; detail: string;
  path: string; bytes: number; version: string | null; sha256: string | null;
  source: string | null; files: { name: string; bytes: number }[];
}
const props = defineProps<{ selectedDevice?: string; selectedDeviceName?: string }>();
const items = ref<DepotItem[]>([]);
const device = ref('');
const deviceId = ref('');
const deviceMismatch = computed(() => Boolean(props.selectedDevice && deviceId.value && props.selectedDevice !== deviceId.value));
const view = ref<'cards' | 'list'>('cards');
const loading = ref(true);
const error = ref('');

function formatBytes(n: number): string {
  if (n < 1024) return `${n} B`;
  const units = ['KB', 'MB', 'GB'];
  let v = n / 1024;
  for (const u of units) { if (v < 1024) return `${v.toFixed(1)} ${u}`; v /= 1024; }
  return `${v.toFixed(1)} TB`;
}

async function load() {
  loading.value = true;
  error.value = '';
  try {
    const r = await fetch('/api/depot/items');
    if (!r.ok) throw new Error(`Depot unavailable (HTTP ${r.status})`);
    const body = await r.json();
    items.value = body.items ?? [];
    device.value = body.device ?? '';
    deviceId.value = body.device_id ?? '';
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'Depot unavailable';
  } finally {
    loading.value = false;
  }
}

onMounted(load);
</script>

<style scoped>
.depot { display: grid; gap: var(--usx-spacing-sm); }
.depot__head { display: flex; justify-content: space-between; align-items: center; gap: var(--usx-spacing-sm); flex-wrap: wrap; }
.depot__title { margin: 0; font-size: var(--usx-font-size-lg); }
.depot__intro, .depot__mismatch { margin: 0; color: var(--usx-color-on-surface-muted); font-size: var(--usx-font-size-sm); }
.depot__view { display: inline-flex; gap: var(--usx-spacing-xs); padding: var(--usx-spacing-xs); background: var(--usx-color-surface-variant); border: var(--usx-border-width) solid var(--usx-color-border); border-radius: var(--usx-radius-full); }
.depot__pill { min-height: 2.5rem; padding: var(--usx-spacing-xs) var(--usx-spacing-md, var(--usx-spacing-sm)); border: 0; border-radius: var(--usx-radius-full); background: transparent; color: var(--usx-color-on-surface-muted); font: inherit; font-size: var(--usx-font-size-sm); font-weight: var(--usx-font-weight-semibold); cursor: pointer; }
.depot__pill--on { background: var(--usx-color-primary); color: var(--usx-color-on-primary); }
.depot__pill:focus-visible { outline: var(--usx-focus-ring-width, 2px) solid var(--usx-color-primary); outline-offset: 2px; }
.depot__grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(min(100%, 16rem), 1fr)); gap: var(--usx-spacing-sm); margin: 0; padding: 0; list-style: none; }
.depot__list { display: grid; gap: var(--usx-spacing-xs); margin: 0; padding: 0; list-style: none; }
.depot__card { display: grid; gap: var(--usx-spacing-sm); align-content: start; min-width: 0; padding: var(--usx-card-padding); background: var(--usx-color-surface-variant); border: var(--usx-border-width) solid var(--usx-color-border); border-radius: var(--usx-radius-lg); }
.depot__card-head { display: flex; justify-content: space-between; align-items: center; gap: var(--usx-spacing-sm); }
.depot__meta { display: grid; grid-template-columns: minmax(0, 4.5rem) minmax(0, 1fr); gap: var(--usx-spacing-xs) var(--usx-spacing-sm); margin: 0; font-size: var(--usx-font-size-sm); }
.depot__meta dt { color: var(--usx-color-on-surface-muted); }
.depot__meta dd { margin: 0; overflow-wrap: anywhere; }
</style>
