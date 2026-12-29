<template>
  <div>
    <div class="usx-flex-between usx-mb-md">
      <div>
        <h3 class="surface__panel-title">Snacks</h3>
        <p class="server-muted-text-sm">
          {{ snacks.length }} snack{{ snacks.length !== 1 ? "s" : "" }} — SnackMachine skills for this device. Catalogue and install live in SnackMachine.
        </p>
      </div>
      <div class="snacks-tools">
        <div class="matrix-views" role="group" aria-label="View">
          <button type="button" class="usx-btn" :class="{ 'usx-btn--primary': viewMode === 'cards' }"
            :aria-pressed="viewMode === 'cards'" aria-label="Cards view" title="Cards view" @click="viewMode = 'cards'">
            <UIcon name="grid_view" aria-hidden="true" /></button>
          <button type="button" class="usx-btn" :class="{ 'usx-btn--primary': viewMode === 'list' }"
            :aria-pressed="viewMode === 'list'" aria-label="List view" title="List view" @click="viewMode = 'list'">
            <UIcon name="view_list" aria-hidden="true" /></button>
        </div>
        <UButton
          variant="secondary"
          size="sm"
          icon="refresh"
          @click="srv.fetchExecutables"
        >
          Refresh
        </UButton>
      </div>
    </div>

    <div v-if="snacks.length === 0" class="server-muted-text">
      No snacks registered or installed.
    </div>
    <div v-else-if="viewMode === 'cards'" class="snacks-cards">
      <article v-for="exe in snacks" :key="exe.id" class="snack-card">
        <div class="snack-card__top">
          <span class="snack-card__name">
            <UIcon name="restaurant_menu" />
            <span>{{ exe.name }}</span>
          </span>
          <UBadge type="warning" size="sm">{{ exe.category }}</UBadge>
        </div>
        <p class="snack-card__desc">{{ exe.description }}</p>
        <span v-if="exe.status" class="server-muted-text-sm">{{ exe.status }}</span>
        <div class="snack-card__footer">
          <label v-if="exe.executable && exe.requires_confirmation" class="exe-confirm">
            <input
              type="checkbox"
              :checked="confirmedExes.has(exe.id)"
              :disabled="!!runLoading"
              @change="toggleConfirm(exe.id, $event)"
            />
            Confirm run
          </label>
          <UButton
            variant="secondary"
            size="sm"
            icon="schedule"
            :disabled="!!runLoading || (exe.requires_confirmation && !confirmedExes.has(exe.id))"
            v-if="exe.executable"
            @click="runExe(exe)"
          >
            {{ runLoading === exe.id ? "Triggering..." : "Trigger Now" }}
          </UButton>
        </div>
      </article>
    </div>
    <div v-else class="server-table-wrap">
      <table class="server-table">
        <thead>
          <tr>
            <th>Snack</th>
            <th>Category</th>
            <th>Description</th>
            <th>Actions</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="exe in snacks" :key="exe.id">
            <td>
              <span class="server-service-name-cell">
                <UIcon name="restaurant_menu" />
                <span>{{ exe.name }}</span>
              </span>
            </td>
            <td>
              <UBadge type="warning" size="sm">{{ exe.category }}</UBadge>
            </td>
            <td class="server-muted-text-sm">{{ exe.description }}</td>
            <td>
              <label v-if="exe.executable && exe.requires_confirmation" class="exe-confirm">
                <input
                  type="checkbox"
                  :checked="confirmedExes.has(exe.id)"
                  :disabled="!!runLoading"
                  @change="toggleConfirm(exe.id, $event)"
                />
                Confirm run
              </label>
              <UButton
                variant="secondary"
                size="sm"
                icon="schedule"
                :disabled="!!runLoading || (exe.requires_confirmation && !confirmedExes.has(exe.id))"
            v-if="exe.executable"
                @click="runExe(exe)"
              >
                {{ runLoading === exe.id ? "Triggering..." : "Trigger Now" }}
              </UButton>
            </td>
          </tr>
        </tbody>
      </table>
    </div>



    <!-- Run result -->
    <div v-if="runResult !== null" class="skills-result-panel usx-mt-md">
      <div class="usx-flex-between usx-mb-sm">
        <h4 class="surface__panel-title">Result: {{ runSnackId }}</h4>
        <UButton variant="ghost" size="sm" @click="runResult = null"
          >Close</UButton
        >
      </div>
      <pre class="skills-result-code">{{ formattedResult }}</pre>
    </div>

    <!-- Error -->
    <div v-if="runError" class="skills-error usx-mt-md" role="alert">
      <UIcon name="error" /> {{ runError }}
    </div>
  </div>
</template>

<script setup lang="ts">
import { reactive, ref, computed, onMounted, watch } from "vue";
import { useSnackbarOpsStore } from "../../../stores/snackbarOps";
import UIcon from "../../../skills/atoms/UIcon.vue";
import UBadge from "../../../skills/atoms/UBadge.vue";
import UButton from "../../../skills/atoms/UButton.vue";
import { UCORE_BASE } from "../../../api/base";

const srv = useSnackbarOpsStore();
const viewMode = ref<"cards" | "list">(
  localStorage.getItem("snacks-view") === "list" ? "list" : "cards",
);
watch(viewMode, (mode) => localStorage.setItem("snacks-view", mode));
const runLoading = ref<string | null>(null);
const runResult = ref<unknown>(null);
const runSnackId = ref("");
const runError = ref<string | null>(null);
// In-panel confirmation replaces the blocking `window.confirm` dialog (the
// reported "tick box not working" surface): like Routines, the tick gates
// the run button and the header is sent only when it is set. Cleared after
// every run so no stale approval can be replayed.
const confirmedExes = reactive(new Set<string>());

function toggleConfirm(exeId: string, event: Event) {
  const checked = (event.target as HTMLInputElement).checked;
  if (checked) confirmedExes.add(exeId);
  else confirmedExes.delete(exeId);
}


// One Snacks list: registered Device Skills (Apple sync points, Apple
// Intelligence hooks, device services) plus installed snack executables,
// deduped by id. Scheduled work lives in Routines, not here.
interface RegistrySnack { id: string; title: string; kind: string; detail: string; status: string }
const registrySnacks = ref<RegistrySnack[]>([]);
const KIND_LABELS: Record<string, string> = {
  "apple-sync": "Apple sync", "apple-intelligence": "Apple Intelligence", device: "Device service",
};
const snacks = computed(() => {
  const installed = srv.executables.filter((s) => s.kind === "snack").map((s) => ({
    id: s.id, name: s.name, category: s.category, description: s.description,
    status: "", executable: true, requires_confirmation: s.requires_confirmation,
  }));
  const seen = new Set(installed.map((s) => s.id));
  const registered = registrySnacks.value.filter((s) => !seen.has(s.id)).map((s) => ({
    id: s.id, name: s.title, category: KIND_LABELS[s.kind] || s.kind, description: s.detail,
    status: s.status, executable: false, requires_confirmation: false,
  }));
  return [...registered, ...installed];
});
async function loadRegistrySnacks() {
  try {
    const r = await fetch(`${UCORE_BASE}/api/registry`, { signal: AbortSignal.timeout(8000) });
    if (!r.ok) return;
    const data = await r.json();
    registrySnacks.value = Array.isArray(data?.snacks) ? data.snacks : (data?.skills?.device ?? []);
  } catch { registrySnacks.value = []; }
}

const formattedResult = computed(() => {
  if (runResult.value === null) return "";
  try {
    return JSON.stringify(runResult.value, null, 2);
  } catch {
    return String(runResult.value);
  }
});

async function runExe(exe: {
  id: string;
  name: string;
  requires_confirmation: boolean;
}) {
  if (runLoading.value) return;
  if (exe.requires_confirmation && !confirmedExes.has(exe.id)) return;
  runLoading.value = exe.id;
  runError.value = null;
  runSnackId.value = exe.name;
  try {
    const res = await fetch(`/api/executables/${exe.id}/run`, {
      method: "POST",
      headers: { "Content-Type": "application/json", ...(exe.requires_confirmation ? { "x-ucore-confirm": "true" } : {}) },
      body: JSON.stringify({}),
    });
    if (!res.ok) {
      const text = await res.text().catch(() => "");
      throw new Error(
        `HTTP ${res.status}${text ? `: ${text.slice(0, 160)}` : ""}`,
      );
    }
    const data = await res.json();
    if (data.success === false) throw new Error(data.error || "Action failed");
    runResult.value = data;
  } catch (e: any) {
    runError.value = e?.message || String(e);
    runResult.value = null;
  } finally {
    confirmedExes.delete(exe.id);
    runLoading.value = null;
  }
}

onMounted(() => {
  if (srv.executables.length === 0) srv.fetchExecutables();
  void loadRegistrySnacks();
});
</script>

<style scoped>
.server-muted-text {
  color: var(--usx-color-on-surface-muted);
  font-size: var(--usx-font-size-sm);
  padding: var(--usx-spacing-md);
}
.server-muted-text-sm {
  color: var(--usx-color-on-surface-muted);
  font-size: var(--usx-font-size-sm);
}
.server-table-wrap {
  overflow-x: auto;
}
.server-table {
  width: 100%;
  border-collapse: collapse;
  font-size: var(--usx-font-size-sm);
}
.server-table th {
  text-align: left;
  font-weight: var(--usx-font-weight-semibold);
  color: var(--usx-color-on-surface-muted);
  padding: var(--usx-spacing-sm);
  border-bottom: var(--usx-border-width) solid var(--usx-color-border);
  white-space: nowrap;
}
.server-table td {
  padding: var(--usx-spacing-sm);
  border-bottom: var(--usx-border-width) solid var(--usx-color-border);
  vertical-align: middle;
}
.server-service-name-cell {
  display: inline-flex;
  align-items: center;
  gap: var(--usx-spacing-sm);
  font-weight: var(--usx-font-weight-semibold);
  min-width: 0;
  overflow-wrap: anywhere;
}
.skills-result-panel {
  border: var(--usx-border-width) solid var(--usx-color-border);
  border-radius: var(--usx-radius-md);
  padding: var(--usx-spacing-md);
  background: var(--usx-color-surface);
}
.skills-result-code {
  margin: 0;
  font-size: var(--usx-font-size-sm);
  font-family: var(--usx-font-family-mono);
  white-space: pre-wrap;
  max-height: 300px;
  overflow-y: auto;
}
.skills-error {
  color: var(--usx-color-danger);
  font-size: var(--usx-font-size-sm);
}
.exe-confirm {
  display: flex;
  align-items: center;
  gap: var(--usx-spacing-xs);
  color: var(--usx-color-on-surface-muted);
  font-size: var(--usx-font-size-sm);
  margin-bottom: var(--usx-spacing-xs);
}
</style>

.snacks-tools {
  display: flex;
  align-items: center;
  gap: var(--usx-spacing-sm);
}
.matrix-views {
  display: flex;
  gap: var(--usx-spacing-xs);
}
.snacks-cards {
  display: grid;
  gap: var(--usx-spacing-sm);
  align-items: start;
  grid-template-columns: repeat(auto-fill, minmax(min(100%, 15rem), 1fr));
}
.snack-card {
  display: grid;
  gap: var(--usx-spacing-xs);
  align-content: start;
  height: 100%;
  box-sizing: border-box;
  min-width: 0;
  padding: var(--usx-spacing-sm);
  border-radius: var(--usx-radius-md);
  background: var(--usx-color-surface);
  border: var(--usx-border-width) solid var(--usx-color-border);
}
.snack-card__top {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: var(--usx-spacing-sm);
}
.snack-card__name {
  display: flex;
  align-items: center;
  gap: var(--usx-spacing-xs);
  font-size: var(--usx-font-size-sm);
  font-weight: var(--usx-font-weight-semibold);
  overflow-wrap: anywhere;
}
.snack-card__desc {
  margin: 0;
  font-size: var(--usx-font-size-sm);
  line-height: var(--usx-line-height-normal);
  color: var(--usx-color-on-surface-muted);
  overflow-wrap: anywhere;
}
.snack-card__footer {
  margin-top: auto;
  padding-top: var(--usx-spacing-sm);
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--usx-spacing-xs);
}
.snack-card__footer .exe-confirm {
  margin-bottom: 0;
}
.snack-card__footer :deep(.usx-btn) {
  width: 100%;
  justify-content: center;
}

<style scoped>
.roundtable-snack { display: grid; gap: var(--usx-spacing-sm); margin-block: var(--usx-spacing-sm); }
.roundtable-snack__actions { display: flex; flex-wrap: wrap; gap: var(--usx-spacing-sm); }
</style>
