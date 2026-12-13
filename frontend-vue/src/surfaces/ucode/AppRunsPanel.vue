<template>
  <section class="app-runs" aria-label="App runs">
    <header class="app-runs__head">
      <h3><UIcon name="play_circle" aria-hidden="true" /> App runs</h3>
      <button type="button" class="usx-btn usx-btn--sm" :disabled="loading" @click="refresh">
        <UIcon name="refresh" aria-hidden="true" />{{ loading ? "Refreshing…" : "Refresh" }}
      </button>
    </header>
    <p class="app-runs__note">
      Read-only view of isolated app runs (server-owned executor). Runs are
      started from Snackbar; uCode only observes — no Docker required here.
    </p>

    <p v-if="loadError" role="alert" class="app-runs__error">{{ loadError }}</p>
    <p v-else-if="loading && !runs.length" role="status">Reading app runs…</p>
    <p v-else-if="!runs.length" role="status">No app runs have been recorded yet.</p>

    <ul v-else class="app-runs__list">
      <li v-for="run in runs" :key="run.id" class="app-run" :class="`app-run--${run.state}`">
        <button
          type="button"
          class="app-run__toggle"
          :aria-expanded="expandedId === run.id"
          :aria-label="`${run.title} run details`"
          @click="toggle(run)"
        >
          <strong>{{ run.title }}</strong>
          <span class="app-run__state">{{ describeRun(run) }}</span>
        </button>
        <p class="app-run__meta">
          {{ run.appId }} · attempt {{ run.attempts }}
          <template v-if="run.created"> · {{ run.created }}</template>
          <template v-if="run.missionId"> · mission {{ run.missionId }}</template>
        </p>
        <template v-if="expandedId === run.id">
          <p v-if="logError" role="alert" class="app-runs__error">{{ logError }}</p>
          <ul v-if="run.outputs.length" class="app-run__outputs">
            <li v-for="output in run.outputs" :key="output.path">
              <small>output</small> {{ output.path }} ({{ formatBytes(output.bytes) }})
            </li>
          </ul>
          <pre v-if="logLines.length" class="app-run__logs" aria-label="Run log">{{ logText }}</pre>
          <p v-else-if="streaming" role="status">Waiting for log output…</p>
        </template>
      </li>
    </ul>
  </section>
</template>

<script setup lang="ts">
/**
 * @component AppRunsPanel
 * @description Read-only uCode client for the isolated app executor (A02/C05
 * step 3). Lists recent runs from the catalogue run API, and when a run is
 * expanded streams its (already secret-scrubbed) logs via the server's
 * offset+wait follow contract. Deliberately offers no Run/Stop/Retry: the
 * executor is server-owned, Snackbar is the initiating client, and uCode
 * must keep working with Docker absent. Polling stops on unmount and when
 * the followed run turns terminal.
 */
import { computed, onBeforeUnmount, onMounted, ref } from "vue";
import UIcon from "../../skills/atoms/UIcon.vue";
import {
  describeRun,
  fetchAppRun,
  fetchAppRuns,
  followAppRunLogs,
  isTerminalRun,
  type AppRunSummary,
} from "./appRuns";

const MAX_RECENT_RUNS = 20;
/** Catalogue ids to observe; the first data-bearing one wins (see refresh). */
const props = withDefaults(defineProps<{ appIds?: string[] }>(), {
  appIds: () => ["demo-app"],
});

const runs = ref<AppRunSummary[]>([]);
const loading = ref(false);
const loadError = ref("");
const expandedId = ref("");
const logLines = ref<string[]>([]);
const logError = ref("");
const streaming = ref(false);
let followGeneration = 0;
let activeAppId = "";

const logText = computed(() => logLines.value.join("\n"));

function formatBytes(bytes: number): string {
  if (!Number.isFinite(bytes) || bytes <= 0) return "size not declared";
  if (bytes < 1024) return `${bytes} B`;
  const units = ["KB", "MB", "GB", "TB"];
  let value = bytes / 1024;
  let index = 0;
  while (value >= 1024 && index < units.length - 1) {
    value /= 1024;
    index += 1;
  }
  return `${value.toFixed(value < 10 ? 1 : 0)} ${units[index]}`;
}

async function refresh(): Promise<void> {
  loading.value = true;
  loadError.value = "";
  try {
    for (const appId of props.appIds) {
      try {
        const fetched = await fetchAppRuns(appId);
        if (fetched.length) {
          runs.value = fetched.slice(0, MAX_RECENT_RUNS);
          activeAppId = appId;
          return;
        }
        if (!activeAppId) activeAppId = appId;
      } catch {
        /* try the next candidate id */
      }
    }
    if (!runs.value.length) loadError.value = "Could not reach uCore to read app runs.";
  } finally {
    loading.value = false;
  }
}

async function follow(run: AppRunSummary, generation: number): Promise<void> {
  const appId = run.appId || activeAppId;
  let offset = 0;
  streaming.value = true;
  while (generation === followGeneration) {
    try {
      const page = await followAppRunLogs(appId, run.id, offset, 10);
      if (generation !== followGeneration) return;
      if (page.lines.length) logLines.value = [...logLines.value, ...page.lines];
      offset = page.nextOffset;
      logError.value = "";
      if (isTerminalRun({ state: page.state })) break;
      if (page.state && page.state !== run.state) {
        try {
          const fresh = await fetchAppRun(appId, run.id);
          if (fresh) runs.value = runs.value.map((row) => (row.id === run.id ? fresh : row));
        } catch {
          /* next follow tick will surface real failures */
        }
      }
    } catch {
      if (generation !== followGeneration) return;
      logError.value = "Lost the run log stream; will retry.";
      await new Promise((resolve) => setTimeout(resolve, 2000));
    }
  }
  streaming.value = false;
}

function toggle(run: AppRunSummary): void {
  followGeneration += 1;
  if (expandedId.value === run.id) {
    expandedId.value = "";
    logLines.value = [];
    logError.value = "";
    streaming.value = false;
    return;
  }
  expandedId.value = run.id;
  logLines.value = [];
  logError.value = "";
  void follow(run, followGeneration);
}

onMounted(() => {
  void refresh();
});

onBeforeUnmount(() => {
  followGeneration += 1;
  streaming.value = false;
});
</script>

<style scoped>
.app-runs { display: grid; gap: var(--usx-spacing-sm); min-width: 0; }
.app-runs__head { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: var(--usx-spacing-sm); }
.app-runs__head h3 { display: inline-flex; align-items: center; gap: var(--usx-spacing-xs); margin: 0; font-size: var(--usx-font-size-sm); }
.app-runs__note, .app-run__meta { color: var(--usx-color-on-surface-muted); font-size: var(--usx-font-size-xs); }
.app-runs__error { color: var(--usx-color-danger); font-size: var(--usx-font-size-xs); overflow-wrap: anywhere; }
.app-runs__list { display: grid; gap: 4px; list-style: none; margin: 0; padding: 0; }
.app-run { display: grid; gap: 2px; padding: var(--usx-spacing-sm) 0; border-bottom: 1px solid var(--usx-color-border); min-width: 0; }
.app-run__toggle { display: flex; flex-wrap: wrap; align-items: baseline; justify-content: space-between; gap: var(--usx-spacing-sm); text-align: left; }
.app-run__toggle strong { font-size: var(--usx-font-size-sm); overflow-wrap: anywhere; }
.app-run__state { font-size: var(--usx-font-size-xs); }
.app-run--completed .app-run__state { color: var(--usx-color-success); }
.app-run--failed .app-run__state, .app-run--timed_out .app-run__state { color: var(--usx-color-warning); }
.app-run--cancelled .app-run__state { color: var(--usx-color-danger); }
.app-run__outputs { display: grid; gap: 2px; list-style: none; margin: 0; padding: 0; font-size: var(--usx-font-size-xs); }
.app-run__outputs small { color: var(--usx-color-on-surface-muted); }
.app-run__logs { margin: 0; padding: var(--usx-spacing-sm); background: var(--usx-color-surface-raised, transparent); border: 1px solid var(--usx-color-border); font-size: var(--usx-font-size-xs); overflow-x: auto; white-space: pre-wrap; overflow-wrap: anywhere; }
</style>

