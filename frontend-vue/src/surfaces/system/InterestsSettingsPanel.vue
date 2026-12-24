<template>
  <section class="interests-settings" aria-labelledby="interests-heading">
    <h3 id="interests-heading">Interest digest</h3>
    <p class="system-muted-copy">
      One personal digest, on your terms: sources you add, a relevance
      threshold, budgets, and pause-all. Daily/weekly cadences run
      unattended on this host; manual runs when you press “Run digest
      now”. Nothing crawls in the background — a run only queues your
      opted-in sources into the research queue.
    </p>
    <p v-if="loading" role="status">Loading interest preferences…</p>
    <p v-else-if="error" role="alert">{{ error }}</p>
    <form v-else-if="prefs" class="interests-form" @submit.prevent="save">
      <label class="settings-row settings-row--checkbox">
        <UsxToggle :model-value="prefs.enabled" aria-label="Digest on" @update:model-value="prefs.enabled = $event" />
        <span>Digest on</span>
      </label>
      <label class="settings-row settings-row--checkbox">
        <UsxToggle :model-value="prefs.paused" :disabled="!prefs.enabled" aria-label="Pause all" @update:model-value="setPaused" />
        <span>Pause all <small>(stops every run until resumed)</small></span>
      </label>
      <label class="settings-row">
        <span>Cadence</span>
        <select v-model="prefs.cadence">
          <option value="manual">Manual — run when I press it</option>
          <option value="daily">Daily — runs unattended every 24h since the last run</option>
          <option value="weekly">Weekly — runs unattended every 7 days since the last run</option>
        </select>
        <small v-if="prefs.cadence !== 'manual'">Daily/weekly run unattended on this host; pause-all stops them. Last run: {{ prefs.last_run_at || "never" }}.</small>
      </label>
      <label class="settings-row">
        <span>Relevance threshold (0–100)</span>
        <input type="number" min="0" max="100" :value="prefs.relevance_threshold" @change="prefs.relevance_threshold = Number(($event.target as HTMLInputElement).value)" />
      </label>
      <label class="settings-row">
        <span>Keywords (comma-separated #tags)</span>
        <input type="text" :value="keywordText" placeholder="#garden, #radio" @input="keywordText = ($event.target as HTMLInputElement).value" />
      </label>
      <label class="settings-row">
        <span>Result Binder (blank = research default)</span>
        <input type="text" :value="prefs.binder" placeholder="garden" @input="prefs.binder = ($event.target as HTMLInputElement).value" />
      </label>
      <label class="settings-row">
        <span>Vault layer</span>
        <select v-model="prefs.vault_layer">
          <option value="user">Personal (Vault)</option>
          <option value="shared">Shared</option>
        </select>
        <small>Canonical Global Knowledge (Layer 0) is never written by a digest.</small>
      </label>
      <fieldset class="interests-budgets">
        <legend>Budgets per run (ceilings)</legend>
        <label class="settings-row"><span>Max items</span><input type="number" min="1" max="10" v-model.number="prefs.budgets.max_items_per_run" /></label>
        <label class="settings-row"><span>Max seconds (enqueue time, enforced)</span><input type="number" min="1" max="300" v-model.number="prefs.budgets.max_time_seconds_per_run" /></label>
        <label class="settings-row"><span>Max storage (bytes, estimated)</span><input type="number" min="1" max="10485760" v-model.number="prefs.budgets.max_storage_bytes" /></label>
        <label class="settings-row"><span>Max network (bytes, estimated)</span><input type="number" min="1" max="5242880" v-model.number="prefs.budgets.max_network_bytes_per_run" /></label>
        <small>Network/storage budgets are planning estimates (64 KiB per item); the research fetcher may read up to 2,000,000 bytes per item, so actuals can exceed the estimates. Max seconds bounds how long a run spends queueing items.</small>
      </fieldset>
      <fieldset class="interests-sources">
        <legend>Sources you opted in ({{ prefs.sources.length }}/{{ limits.max_sources }})</legend>
        <div v-for="(source, index) in prefs.sources" :key="source.url" class="interest-source">
          <label class="settings-row settings-row--checkbox">
            <UsxToggle :model-value="source.enabled" :disabled="!prefs.enabled" :aria-label="`Enable source ${source.label || source.url}`" @update:model-value="source.enabled = $event" />
            <span>{{ source.label || source.url }}</span>
          </label>
          <small>{{ source.url }} · relevance {{ relevanceOf(source) }}</small>
          <button type="button" class="usx-btn" @click="removeSource(index)">Remove</button>
        </div>
        <p v-if="!prefs.sources.length">No sources yet. Add one below — only URLs you type here can be fetched.</p>
        <div class="interest-source-add">
          <input type="url" v-model="newSourceUrl" placeholder="https://example.com/..." aria-label="New source URL" />
          <input type="text" v-model="newSourceLabel" placeholder="Label (optional)" aria-label="New source label" />
          <button type="button" class="usx-btn" :disabled="!newSourceUrl.trim()" @click="addSource">Add source</button>
        </div>
      </fieldset>
      <p v-if="plan" role="status">
        Next run: {{ planSummary }}
      </p>
      <p v-if="saveError" role="alert">{{ saveError }}</p>
      <p v-if="saved" role="status">Saved.</p>
      <div class="interests-actions">
        <button type="submit" class="usx-btn" :disabled="saving">{{ saving ? "Saving…" : "Save preferences" }}</button>
        <button type="button" class="usx-btn" :disabled="running || plan?.state !== 'ready'" @click="runDigest">
          {{ running ? "Queueing…" : "Run digest now" }}
        </button>
      </div>
      <p v-if="runError" role="alert">{{ runError }}</p>
      <p v-if="enqueued.length" role="status">Queued {{ enqueued.length }} research job(s) — watch them in the Workflow Queue.</p>
    </form>
  </section>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from "vue";
import UsxToggle from '../../skills/molecules/UsxToggle.vue';
import { UCORE_BASE } from "../../api/base";
import { feedmachineInterestsPath } from "../../api/feedmachine";

interface InterestSource { url: string; label: string; enabled: boolean; keywords: string[] }
interface InterestBudgets { max_items_per_run: number; max_time_seconds_per_run: number; max_storage_bytes: number; max_network_bytes_per_run: number }
interface InterestPrefs {
  enabled: boolean; paused: boolean; cadence: string; relevance_threshold: number;
  keywords: string[]; sources: InterestSource[]; binder: string; vault_layer: string;
  budgets: InterestBudgets; last_run_at: string | null; last_run_job_ids: string[];
}
interface InterestLimits { cadences: string[]; max_sources: number; max_keywords: number; budgets: InterestBudgets }
interface InterestPlan {
  state: string; reason: string;
  items: Array<{ url: string; label: string; relevance: number; tags: string[] }>;
  skipped: Array<{ url: string; reason: string; relevance?: number }>;
}

const prefs = ref<InterestPrefs | null>(null);
const limits = ref<InterestLimits>({ cadences: ["manual", "daily", "weekly"], max_sources: 25, max_keywords: 20, budgets: { max_items_per_run: 10, max_time_seconds_per_run: 300, max_storage_bytes: 10485760, max_network_bytes_per_run: 5242880 } });
const plan = ref<InterestPlan | null>(null);
const loading = ref(true);
const error = ref("");
const saving = ref(false);
const saveError = ref("");
const saved = ref(false);
const running = ref(false);
const runError = ref("");
const enqueued = ref<string[]>([]);
const keywordText = ref("");
const newSourceUrl = ref("");
const newSourceLabel = ref("");

const planSummary = computed(() => {
  if (!plan.value) return "";
  if (plan.value.state === "ready") return `${plan.value.items.length} item(s) ready within budgets (network/storage estimated).`;
  if (plan.value.state === "paused") return "paused (pause all)";
  if (plan.value.state === "disabled") return "off — turn the digest on and save.";
  return plan.value.reason || "nothing to fetch";
});

function relevanceOf(source: InterestSource): number {
  // Mirror of the Feedmachine planner relevance label.
  if (!prefs.value) return 50;
  const own = new Set(source.keywords.map(t => t.toLowerCase()));
  const digest = new Set(prefs.value.keywords.map(t => t.toLowerCase()));
  if (own.size) {
    let overlap = 0;
    own.forEach(t => { if (digest.has(t)) overlap++ });
    return Math.min(100, 40 + 20 * overlap + (digest.size ? 20 : 0));
  }
  return digest.size ? 60 : 50;
}

function addSource() {
  if (!prefs.value || !newSourceUrl.value.trim()) return;
  prefs.value.sources.push({ url: newSourceUrl.value.trim(), label: newSourceLabel.value.trim(), enabled: prefs.value.enabled && !prefs.value.paused, keywords: [] });
  newSourceUrl.value = "";
  newSourceLabel.value = "";
}

function removeSource(index: number) {
  prefs.value?.sources.splice(index, 1);
}

async function fetchJson(url: string, options?: RequestInit): Promise<any> {
  const response = await fetch(`${UCORE_BASE}${url}`, { headers: { "Content-Type": "application/json" }, ...options });
  const body = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(body.error || body.text || `Request failed (${response.status})`);
  return body;
}

function applyBody(body: any) {
  if (body.preferences) {
    prefs.value = body.preferences;
    keywordText.value = (body.preferences.keywords || []).join(", ");
  }
  if (body.plan) plan.value = body.plan;
  if (body.limits) limits.value = body.limits;
}

async function load() {
  try {
    applyBody(await fetchJson(feedmachineInterestsPath()));
  } catch (exc) {
    error.value = exc instanceof Error ? exc.message : "Could not load interest preferences";
  } finally {
    loading.value = false;
  }
}

function payload(): InterestPrefs | null {
  if (!prefs.value) return null;
  const keywords = keywordText.value.split(",").map(t => t.trim()).filter(Boolean);
  return { ...prefs.value, keywords, binder: prefs.value.binder.trim(), sources: prefs.value.sources.map(s => ({ ...s, url: s.url.trim(), label: s.label.trim() })) };
}

async function save() {
  const body = payload();
  if (!body) return;
  saving.value = true;
  saveError.value = "";
  saved.value = false;
  try {
    applyBody(await fetchJson(feedmachineInterestsPath(), { method: "PUT", body: JSON.stringify({ preferences: body }) }));
    saved.value = true;
  } catch (exc) {
    saveError.value = exc instanceof Error ? exc.message : "Could not save";
  } finally {
    saving.value = false;
  }
}

async function setPaused(value: boolean) {
  try {
    applyBody(await fetchJson(feedmachineInterestsPath("pause"), { method: "POST", body: JSON.stringify({ paused: value }) }));
    saveError.value = "";
  } catch (exc) {
    saveError.value = exc instanceof Error ? exc.message : "Could not change pause";
  }
}

async function runDigest() {
  running.value = true;
  runError.value = "";
  enqueued.value = [];
  try {
    const body = await fetchJson(feedmachineInterestsPath("run"), { method: "POST", body: JSON.stringify({}) });
    enqueued.value = body.enqueued || [];
    applyBody(body);
  } catch (exc) {
    runError.value = exc instanceof Error ? exc.message : "Could not run the digest";
  } finally {
    running.value = false;
  }
}

onMounted(load);
</script>

<style scoped>
.interests-form { display: grid; gap: var(--usx-spacing-sm, 8px); }
.interests-budgets, .interests-sources { display: grid; gap: var(--usx-spacing-xs, 4px); border: 1px solid var(--usx-color-border); border-radius: var(--usx-radius-sm); padding: var(--usx-spacing-sm, 8px); }
.interest-source { display: flex; flex-wrap: wrap; align-items: center; gap: var(--usx-spacing-xs, 4px); }
.interest-source-add { display: flex; flex-wrap: wrap; gap: var(--usx-spacing-xs, 4px); }
.interests-actions { display: flex; gap: var(--usx-spacing-sm, 8px); flex-wrap: wrap; }
</style>
