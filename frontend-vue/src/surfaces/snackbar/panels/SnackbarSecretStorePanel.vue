<template>
  <section class="secrets" aria-labelledby="secrets-heading">
    <header class="secrets__header">
      <div>
        <h2 id="secrets-heading">Secret Store</h2>
        <p>SnackMachine owns secrets in the macOS Keychain. This panel is metadata only — namespaces, counts, broker health and audit. Values are never shown.</p>
      </div>
      <button type="button" class="usx-btn" :disabled="loading" @click="load">Refresh</button>
    </header>
    <a class="usx-btn" href="/system?tab=setup">
      <UIcon name="checklist" aria-hidden="true" />
      Open Setup Steps
    </a>
    <p v-if="loading" role="status">Loading Secret Store metadata…</p>
    <p v-else-if="error" role="alert">{{ error }}</p>
    <template v-else-if="data">
      <ul class="secrets__stats">
        <li class="secrets__stat">
          <span class="secrets__stat-label">Broker</span>
          <strong>{{ data.broker.broker }}</strong>
          <UBadge :type="data.broker.status === 'ok' ? 'success' : 'warning'" size="sm">
            {{ data.broker.status === 'ok' ? 'Healthy' : 'Degraded' }}
          </UBadge>
          <span class="secrets__stat-note">Owner {{ data.broker.owner }} · client {{ data.broker.client }}</span>
        </li>
        <li class="secrets__stat">
          <span class="secrets__stat-label">Namespaces present</span>
          <strong>{{ data.counts.present }} / {{ data.counts.total }}</strong>
          <span class="secrets__stat-note">{{ data.counts.missing }} missing<span v-if="data.counts.unknown"> · {{ data.counts.unknown }} unknown</span></span>
        </li>
        <li class="secrets__stat">
          <span class="secrets__stat-label">Products / clients</span>
          <strong>{{ data.counts.products }} / {{ data.counts.clients }}</strong>
          <span class="secrets__stat-note">{{ data.broker.registry_count }} in the SnackMachine registry</span>
        </li>
        <li class="secrets__stat">
          <span class="secrets__stat-label">Audit events</span>
          <strong>{{ data.audit_total }}</strong>
          <span class="secrets__stat-note">Last {{ formatTs(data.audit_last_ts) }}</span>
        </li>
      </ul>
      <p v-if="data.broker.migration_pending" role="alert">Legacy secret migration is pending — run it from a GUI session to finish moving secrets into SnackMachine.</p>

      <section v-for="group in groups" :key="group.product" class="secrets__group" :aria-labelledby="`secrets-${group.product}`">
        <h3 :id="`secrets-${group.product}`">{{ group.product }} <span class="secrets__group-count">{{ group.present }} / {{ group.total }} present</span></h3>
        <ul class="secrets__rows">
          <li v-for="row in group.rows" :key="row.namespace" class="secrets__row">
            <code>{{ row.namespace }}</code>
            <span class="secrets__client">{{ row.client }}</span>
            <UBadge :type="row.present === true ? 'success' : row.present === false ? 'warning' : 'neutral'" size="sm">
              {{ row.present === true ? 'Present' : row.present === false ? 'Missing' : 'Unknown' }}
            </UBadge>
          </li>
        </ul>
      </section>

      <section class="secrets__group" aria-labelledby="secrets-audit">
        <h3 id="secrets-audit">Audit tail</h3>
        <p v-if="!data.audit.length" class="secrets__empty">No audit events recorded yet.</p>
        <ul v-else class="secrets__rows">
          <li v-for="(event, i) in data.audit" :key="i" class="secrets__row">
            <span class="secrets__client">{{ formatTs(event.ts) }}</span>
            <UBadge type="info" size="sm">{{ event.action }}</UBadge>
            <code>{{ event.namespace }}</code>
            <span class="secrets__client">{{ event.client }}</span>
          </li>
        </ul>
      </section>
    </template>
  </section>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue';
import UIcon from '../../../skills/atoms/UIcon.vue';
import UBadge from '../../../skills/atoms/UBadge.vue';
import { UCORE_BASE } from '../../../api/base';

interface NamespaceRow { namespace: string; client: string; product: string; present: boolean | null; sources: string[] }
interface ProductCount { product: string; total: number; present: number; missing: number; unknown: number }
interface AuditEvent { ts: number | null; action: string | null; namespace: string | null; client: string | null }
interface SecretStoreMetadata {
  broker: { owner: string; broker: string; client: string; status: string; registry_count: number; migration_pending: boolean; legacy_present: boolean; values_exposed: boolean };
  counts: { total: number; present: number; missing: number; unknown: number; clients: number; products: number };
  by_product: ProductCount[];
  namespaces: NamespaceRow[];
  audit: AuditEvent[];
  audit_total: number;
  audit_last_ts: number | null;
}

const data = ref<SecretStoreMetadata | null>(null);
const loading = ref(true);
const error = ref('');
const groups = computed(() => (data.value?.by_product ?? []).map((g) => ({
  ...g,
  rows: (data.value?.namespaces ?? []).filter((r) => r.product === g.product),
})));

function formatTs(ts: number | null): string {
  return ts ? new Date(ts * 1000).toLocaleString() : 'never';
}

async function load() {
  loading.value = true;
  error.value = '';
  try {
    const r = await fetch(`${UCORE_BASE}/api/snackbar/secret-store?limit=20`, { signal: AbortSignal.timeout(15000) });
    if (!r.ok) throw new Error('secret store metadata unavailable');
    data.value = await r.json();
  } catch {
    error.value = 'Secret Store metadata unavailable. Reload to try again.';
  } finally {
    loading.value = false;
  }
}

onMounted(load);
</script>

<style scoped>
.secrets { display: grid; gap: var(--usx-spacing-md); min-inline-size: 0; }
.secrets__header { display: flex; justify-content: space-between; align-items: start; gap: var(--usx-spacing-md); flex-wrap: wrap; }
.secrets__header h2 { margin: 0; font-size: var(--usx-font-size-xl); }
.secrets__header p { margin: var(--usx-spacing-xs) 0 0; color: var(--usx-color-on-surface-muted); font-size: var(--usx-font-size-sm); overflow-wrap: anywhere; }
.secrets__stats { display: grid; gap: var(--usx-spacing-sm); margin: 0; padding: 0; list-style: none; grid-template-columns: repeat(auto-fill, minmax(min(100%, 14rem), 1fr)); }
.secrets__stat { display: grid; gap: var(--usx-spacing-xs); align-content: start; padding: var(--usx-card-padding); background: var(--usx-color-surface-variant); border: var(--usx-border-width) solid var(--usx-color-border); border-radius: var(--usx-radius-lg); min-inline-size: 0; }
.secrets__stat strong { font-size: var(--usx-font-size-lg); overflow-wrap: anywhere; }
.secrets__stat-label, .secrets__stat-note, .secrets__client, .secrets__empty { color: var(--usx-color-on-surface-muted); font-size: var(--usx-font-size-sm); }
.secrets__group { display: grid; gap: var(--usx-spacing-sm); min-inline-size: 0; }
.secrets__group h3 { margin: 0; font-size: var(--usx-font-size-lg); text-transform: capitalize; }
.secrets__group-count { color: var(--usx-color-on-surface-muted); font-size: var(--usx-font-size-sm); font-weight: var(--usx-font-weight-regular); text-transform: none; }
.secrets__rows { display: grid; gap: var(--usx-spacing-xs); margin: 0; padding: 0; list-style: none; }
.secrets__row { display: flex; align-items: center; gap: var(--usx-spacing-sm); flex-wrap: wrap; padding: var(--usx-spacing-sm); background: var(--usx-color-surface-variant); border: var(--usx-border-width) solid var(--usx-color-border); border-radius: var(--usx-radius-md); min-inline-size: 0; }
.secrets__row code { overflow-wrap: anywhere; min-inline-size: 0; }
.secrets__empty { margin: 0; }
</style>
