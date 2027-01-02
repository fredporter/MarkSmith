<template>
  <section class="snacks" aria-labelledby="snacks-heading">
    <header class="snacks__header">
      <h2 id="snacks-heading">Snacks</h2>
      <p>SnackMachine skills for this device — Apple app sync points, Apple Intelligence hooks and device services. Registered as Device Skills in both User and Developer Mode.</p>
    </header>
    <p v-if="loading" role="status">Loading Snacks…</p>
    <p v-else-if="error" role="alert">{{ error }}</p>
    <template v-else>
      <section v-for="group in groups" :key="group.kind" class="snacks__group" :aria-labelledby="`snacks-${group.kind}`">
        <h3 :id="`snacks-${group.kind}`">{{ group.title }}</h3>
        <ul class="snacks__grid">
          <li v-for="snack in group.items" :key="snack.id" class="snacks__card">
            <span class="snacks__icon" aria-hidden="true"><UIcon :name="group.icon" /></span>
            <strong>{{ snack.title }}</strong>
            <span class="snacks__status">{{ snack.status }}</span>
            <p>{{ snack.detail }}</p>
          </li>
        </ul>
      </section>
    </template>
  </section>
</template>
<script setup lang="ts">
import { computed, onMounted, ref } from "vue";
import UIcon from "../../../skills/atoms/UIcon.vue";
import { UCORE_BASE } from "../../../api/base";
interface Snack { id: string; title: string; kind: string; detail: string; status: string }
const GROUP_DEFS = [
  { kind: "apple-sync", title: "Apple App Sync Points", icon: "sync" },
  { kind: "apple-intelligence", title: "Apple Intelligence Hooks", icon: "auto_awesome" },
  { kind: "device", title: "Device Services", icon: "devices" },
];
const snacks = ref<Snack[]>([]);
const loading = ref(true);
const error = ref("");
const groups = computed(() => GROUP_DEFS
  .map(g => ({ ...g, items: snacks.value.filter(s => s.kind === g.kind) }))
  .filter(g => g.items.length));
onMounted(async () => {
  try {
    const r = await fetch(`${UCORE_BASE}/api/registry`, { signal: AbortSignal.timeout(8000) });
    if (!r.ok) throw new Error("registry unavailable");
    const data = await r.json();
    snacks.value = Array.isArray(data?.snacks) ? data.snacks : (data?.skills?.device ?? []);
    if (!snacks.value.length) error.value = "No Snacks are registered yet.";
  } catch { error.value = "Snacks registry unavailable. Reload to try again."; }
  finally { loading.value = false; }
});
</script>
<style scoped>
.snacks { display: grid; gap: var(--usx-spacing-md); min-inline-size: 0; }
.snacks__header h2 { margin: 0; font-size: var(--usx-font-size-xl); }
.snacks__header p { margin: var(--usx-spacing-xs) 0 0; color: var(--usx-color-on-surface-muted); font-size: var(--usx-font-size-sm); overflow-wrap: anywhere; }
.snacks__group { display: grid; gap: var(--usx-spacing-sm); min-inline-size: 0; }
.snacks__group h3 { margin: 0; font-size: var(--usx-font-size-lg); }
.snacks__grid { display: grid; gap: var(--usx-spacing-sm); margin: 0; padding: 0; list-style: none; grid-template-columns: repeat(auto-fill, minmax(min(100%, 16rem), 1fr)); }
.snacks__card { display: grid; gap: var(--usx-spacing-xs); align-content: start; padding: var(--usx-card-padding); background: var(--usx-color-surface-variant); border: var(--usx-border-width) solid var(--usx-color-border); border-radius: var(--usx-radius-lg); min-inline-size: 0; }
.snacks__icon { display: flex; color: var(--usx-color-primary); }
.snacks__card strong { overflow-wrap: anywhere; }
.snacks__status { color: var(--usx-color-on-surface-muted); font-size: var(--usx-font-size-sm); text-transform: capitalize; }
.snacks__card p { margin: 0; color: var(--usx-color-on-surface-muted); font-size: var(--usx-font-size-sm); overflow-wrap: anywhere; }
</style>
