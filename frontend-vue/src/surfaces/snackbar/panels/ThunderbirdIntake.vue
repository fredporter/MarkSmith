<template>
  <section v-if="available" class="surface__panel panel-card">
    <h3 class="panel-card__title"><UIcon name="mail" aria-hidden="true" /> Thunderbird mail intake</h3>
    <form @submit.prevent="importMessage">
      <label>Saved email <input type="file" accept=".eml,message/rfc822" @change="selectFile" /></label>
      <button class="usx-btn" type="submit" :disabled="!file || busy">
        <UIcon name="upload_file" /> Archive message
      </button>
    </form>
    <p v-if="error" role="alert">{{ error }}</p>
    <p v-if="path" role="status">
      Message archived.
      <RouterLink :to="{ path: '/workflow', query: { tab: 'editor', file: path } }">Open in Vault</RouterLink>
      <RouterLink to="/snackbar?tab=feeds&amp;source=mail">Review in Feeds</RouterLink>
    </p>
  </section>
</template>

<script setup lang="ts">
import { ref, watch } from "vue";
import { UCORE_BASE } from "../../../api/base";
import { useIdentityStore } from "../../../stores/identity";
import UIcon from "../../../skills/atoms/UIcon.vue";

const identity = useIdentityStore();
const available = ref(false);
const busy = ref(false);
const file = ref<File | null>(null);
const path = ref("");
const error = ref("");

watch(() => identity.activeProfileId, async (_, __, onCleanup) => {
  const request = new AbortController();
  onCleanup(() => request.abort());
  available.value = false;
  file.value = null;
  path.value = "";
  error.value = "";
  try {
    const response = await fetch(`${UCORE_BASE}/api/apps`, { signal: request.signal });
    if (response.ok) {
      const inventory = await response.json();
      if (!request.signal.aborted) available.value = inventory.platform === "linux";
    }
  } catch {}
}, { immediate: true });

function selectFile(event: Event) {
  file.value = (event.target as HTMLInputElement).files?.[0] || null;
  path.value = "";
  error.value = "";
}

async function importMessage() {
  if (!file.value || busy.value) return;
  const owner = identity.activeProfileId;
  busy.value = true;
  path.value = "";
  error.value = "";
  try {
    const response = await fetch(`${UCORE_BASE}/api/snackbar/sync/thunderbird/import`, {
      method: "POST",
      headers: { "Content-Type": "message/rfc822" },
      body: file.value,
    });
    const result = await response.json();
    if (!response.ok) throw new Error(result.error || "Mail intake failed");
    if (identity.activeProfileId === owner) path.value = result.path;
  } catch (reason) {
    if (identity.activeProfileId === owner) error.value = reason instanceof Error ? reason.message : "Mail intake failed";
  } finally {
    busy.value = false;
  }
}
</script>

<style scoped>
.panel-card__title { display: inline-flex; align-items: center; gap: var(--usx-spacing-xs); }
.panel-card form { display: grid; gap: var(--usx-spacing-sm); }
.panel-card label { display: grid; gap: var(--usx-spacing-xs); font-size: var(--usx-font-size-sm); }
.panel-card input { width: 100%; box-sizing: border-box; max-width: 100%; }
</style>
