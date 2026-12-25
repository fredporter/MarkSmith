<template>
  <section class="modules" aria-labelledby="modules-heading">
    <header class="modules__header">
      <div class="modules__heading">
        <h2 id="modules-heading" class="modules__title">Module Config</h2>
        <p class="modules__intro">
          One card for each installed repo. Turning a module off is a safe
          disable: nothing is deleted, no data or secrets are touched, and
          turning it back on restores it exactly. Use it to confirm how the
          ecosystem behaves with each module off.
        </p>
      </div>
      <label class="modules__device">Device
        <USelectChevron>
          <select v-model="device" @change="load" aria-label="Device">
            <option v-for="d in devices" :key="d.id" :value="d.id">{{ d.name }} ({{ d.platform }})</option>
          </select>
        </USelectChevron>
      </label>
    </header>
    <p v-if="loading" role="status">Loading modules…</p>
    <p v-else-if="error" role="alert">{{ error }}</p>
    <ul v-else class="modules__grid">
      <li v-for="mod in modules" :key="mod.id" class="modules__card">
        <header class="modules__head">
          <strong>{{ mod.name }}</strong>
          <UsxToggle
            :model-value="mod.enabled"
            :disabled="!mod.toggleable || busy === mod.id"
            :aria-label="`Enable ${mod.name} module`"
            @update:model-value="toggle(mod, $event)"
          />
        </header>
        <p class="modules__role">{{ mod.role }}</p>
        <dl class="modules__meta">
          <dt>Status</dt><dd>{{ mod.status }}</dd>
          <dt>Kind</dt><dd>{{ mod.kind }}</dd><dt>Platforms</dt><dd>{{ (mod.platforms ?? []).join(', ') }}</dd>
          <template v-if="mod.branch"><dt>Branch</dt><dd>{{ mod.branch }}<template v-if="mod.head"> · {{ mod.head }}</template></dd></template>
          <template v-if="mod.repo"><dt>Repo</dt><dd>{{ mod.repo }}</dd></template>
          <dt>Path</dt><dd>{{ mod.path }}</dd>
        </dl>
        <p v-if="mod.warning" class="modules__warning">{{ mod.warning }}</p>
        <p v-if="!mod.enabled" class="modules__off" role="status">
          Module off — dependent surfaces show a degraded state instead of erroring.
        </p>
      </li>
    </ul>
    <p v-if="saved" role="status">{{ saved }}</p>
    <div class="modules__depot">
      <DepotPanel :selected-device="device" :selected-device-name="selectedDeviceName" />
    </div>
  </section>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue';
import UsxToggle from '../../skills/molecules/UsxToggle.vue';
import USelectChevron from '../../skills/atoms/USelectChevron.vue';
import DepotPanel from './DepotPanel.vue';

export interface ModuleCard {
  id: string; name: string; repo: string; role: string; path: string;
  branch: string; head: string; kind: string; enabled: boolean;
  toggleable: boolean; status: string; warning: string; platforms?: string[]; capabilities?: string[]; device?: string;
}
const modules = ref<ModuleCard[]>([]);
const devices = ref<{id:string;name:string;platform:string}[]>([]);
const device = ref("");
const loading = ref(true);
const error = ref('');
const busy = ref('');
const saved = ref('');
const selectedDeviceName = computed(() => devices.value.find(d => d.id === device.value)?.name ?? device.value);

async function load() {
  loading.value = true;
  error.value = '';
  try {
    // No device param on first load: backend defaults to this device.
    const r = await fetch('/api/modules' + (device.value ? '?device=' + encodeURIComponent(device.value) : ''));
    if (!r.ok) throw new Error(`Modules unavailable (HTTP ${r.status})`);
    const body = await r.json(); modules.value = body.modules ?? []; devices.value = body.devices ?? []; device.value = body.device ?? device.value;
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'Modules unavailable';
  } finally {
    loading.value = false;
  }
}

async function toggle(mod: ModuleCard, enabled: boolean) {
  busy.value = mod.id;
  saved.value = '';
  error.value = '';
  try {
    const r = await fetch(`/api/modules/${encodeURIComponent(mod.id)}`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ enabled, device: device.value }),
    });
    const body = await r.json().catch(() => ({}));
    if (!r.ok) throw new Error(body.error || `Toggle failed (HTTP ${r.status})`);
    const i = modules.value.findIndex(m => m.id === mod.id);
    if (i >= 0) modules.value[i] = body.module;
    saved.value = `${mod.name} ${enabled ? 'on' : 'off'}.`;
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'Toggle failed';
    await load();
  } finally {
    busy.value = '';
  }
}

onMounted(load);
</script>

<style scoped>
.modules { display: grid; gap: var(--usx-spacing-sm); }
/* Header uses the exact same column sizing and gap as the card grid
   below, so the Device switcher is always exactly one card wide,
   whatever the viewport; heading takes the remaining columns and the
   pair stacks to one column when narrow. */
.modules__header { display: grid; grid-template-columns: repeat(auto-fill, minmax(min(100%, 16rem), 1fr)); gap: var(--usx-spacing-sm); align-items: start; }
.modules__heading { grid-column: 1 / -2; min-width: 0; display: grid; gap: var(--usx-spacing-sm); }
.modules__device { grid-column: -2 / -1; min-width: 0; display: grid; gap: var(--usx-spacing-xs); font-size: var(--usx-font-size-sm); color: var(--usx-color-on-surface-muted); }
.modules__title { margin: 0; font-size: var(--usx-font-size-lg); }
.modules__intro { margin: 0; color: var(--usx-color-on-surface-muted); font-size: var(--usx-font-size-sm); }
.modules__grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(min(100%, 16rem), 1fr)); gap: var(--usx-spacing-sm); margin: 0; padding: 0; list-style: none; }
.modules__card { display: grid; gap: var(--usx-spacing-sm); align-content: start; min-width: 0; padding: var(--usx-card-padding); background: var(--usx-color-surface-variant); border: var(--usx-border-width) solid var(--usx-color-border); border-radius: var(--usx-radius-lg); }
.modules__head { display: flex; justify-content: space-between; align-items: center; gap: var(--usx-spacing-sm); }
.modules__role, .modules__warning, .modules__off { margin: 0; font-size: var(--usx-font-size-sm); color: var(--usx-color-on-surface-muted); }
.modules__meta { display: grid; grid-template-columns: minmax(0, 4.5rem) minmax(0, 1fr); gap: var(--usx-spacing-xs) var(--usx-spacing-sm); margin: 0; font-size: var(--usx-font-size-sm); }
.modules__meta dt { color: var(--usx-color-on-surface-muted); }
.modules__meta dd { margin: 0; overflow-wrap: anywhere; }
.modules__depot { margin-top: var(--usx-spacing-md, var(--usx-spacing-sm)); }
</style>
