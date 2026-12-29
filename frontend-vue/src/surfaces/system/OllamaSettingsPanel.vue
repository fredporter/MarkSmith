<template>
  <section class="ollama-settings" aria-labelledby="ollama-settings-heading">
    <header class="ollama-settings__head">
      <h2 id="ollama-settings-heading" class="ollama-settings__title">Ollama</h2>
      <button type="button" class="usx-btn" :disabled="loading" @click="load">
        <UIcon name="refresh" aria-hidden="true" /> Refresh
      </button>
    </header>
    <p v-if="loading" role="status">Checking this Mac…</p>
    <p v-else-if="!status" role="alert">Ollama status unavailable from the backend.</p>
    <template v-else-if="!status.eligible">
      <p role="status">{{ status.reason }}</p>
      <p class="ollama-settings__muted">This device: {{ status.platform }}<template v-if="status.chip"> · {{ status.chip }}</template>. The Ollama card and settings tab stay hidden here.</p>
    </template>
    <template v-else>
      <dl class="ollama-settings__meta">
        <dt>Device</dt><dd>{{ status.chip }} · M4+ Mac</dd>
        <dt>Status</dt><dd>{{ status.online ? 'Running' : status.installed ? 'Installed, not running' : 'Not installed' }}</dd>
        <dt>Bridge</dt><dd>{{ status.bridge.route }} · {{ status.bridge.endpoint }}</dd>
        <dt>Module</dt><dd><RouterLink to="/system?tab=modules">OllamaAddon in Modules</RouterLink></dd>
      </dl>
      <label class="ollama-settings__field">Default model
        <USelectChevron>
          <select v-model="defaultModel" :disabled="!status.models.length" @change="saveDefault">
            <option v-if="!status.models.length" value="">No models installed</option>
            <option v-for="model in status.models" :key="model.name" :value="model.name">
              {{ model.name }}<template v-if="model.size_gb"> · {{ model.size_gb }} GB</template>{{ model.running ? ' · loaded' : '' }}
            </option>
          </select>
        </USelectChevron>
      </label>
      <p class="ollama-settings__muted">Saved on this device. Apple Intelligence stays first; Ollama is the one general local model lane via the SnackMachine bridge. No download or inference happens from this tab.</p>
      <p v-if="saved" role="status">{{ saved }}</p>
      <h3 class="ollama-settings__subtitle">Installed models · {{ status.models.length }}</h3>
      <ul v-if="status.models.length" class="ollama-settings__models">
        <li v-for="model in status.models" :key="model.name" class="ollama-settings__model">
          <strong>{{ model.name }}</strong>
          <span>{{ model.running ? 'Loaded' : 'Installed' }}<template v-if="model.size_gb"> · {{ model.size_gb }} GB</template></span>
        </li>
      </ul>
      <p v-else class="ollama-settings__muted">No models installed yet. The planned general model is qwen3.5:9b.</p>
    </template>
  </section>
</template>

<script setup lang="ts">
import { onMounted, ref } from "vue";
import { fetchOllamaStatus, type OllamaStatus } from "../../api/ollama";
import UIcon from "../../skills/atoms/UIcon.vue";
import USelectChevron from "../../skills/atoms/USelectChevron.vue";

const status = ref<OllamaStatus | null>(null);
const loading = ref(true);
const defaultModel = ref("");
const saved = ref("");
async function load() {
  loading.value = true;
  status.value = await fetchOllamaStatus();
  const stored = localStorage.getItem("marksmith.ollama.defaultModel") || "";
  defaultModel.value = status.value?.models.some(m => m.name === stored)
    ? stored : (status.value?.default_model || status.value?.models[0]?.name || "");
  loading.value = false;
}
function saveDefault() {
  localStorage.setItem("marksmith.ollama.defaultModel", defaultModel.value);
  saved.value = `Default model ${defaultModel.value} saved on this device.`;
}
onMounted(load);
</script>

<style scoped>
.ollama-settings { display: grid; gap: var(--usx-spacing-sm); }
.ollama-settings__head { display: flex; justify-content: space-between; align-items: center; gap: var(--usx-spacing-sm); }
.ollama-settings__title { margin: 0; font-size: var(--usx-font-size-lg); }
.ollama-settings__subtitle { margin: 0; font-size: var(--usx-font-size-md); }
.ollama-settings__muted { margin: 0; color: var(--usx-color-on-surface-muted); font-size: var(--usx-font-size-sm); }
.ollama-settings__meta { display: grid; grid-template-columns: minmax(0, 6rem) minmax(0, 1fr); gap: var(--usx-spacing-xs) var(--usx-spacing-sm); margin: 0; font-size: var(--usx-font-size-sm); }
.ollama-settings__meta dt { color: var(--usx-color-on-surface-muted); }
.ollama-settings__meta dd { margin: 0; overflow-wrap: anywhere; }
.ollama-settings__field { display: grid; gap: var(--usx-spacing-xs); font-size: var(--usx-font-size-sm); }
.ollama-settings__models { display: grid; gap: var(--usx-spacing-xs); margin: 0; padding: 0; list-style: none; }
.ollama-settings__model { display: flex; justify-content: space-between; gap: var(--usx-spacing-sm); padding: var(--usx-card-padding); background: var(--usx-color-surface-variant); border: var(--usx-border-width) solid var(--usx-color-border); border-radius: var(--usx-radius-lg); font-size: var(--usx-font-size-sm); }
</style>
