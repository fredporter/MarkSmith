<template>
  <div class="services-panel-shell">
    <!-- Header -->
    <div class="recipe-header">
      <div class="header-left">
        <span class="material-symbols-outlined header-icon">dns</span>
        <div>
          <h2 class="recipe-title">Services</h2>
          <p class="recipe-desc">
            {{ visibleServices.length }} registered ({{ kindCount("service") }} services &middot; {{ kindCount("tool") }} tools &middot; {{ kindCount("mcp") }} MCP)
          </p>
        </div>
      </div>
      <div class="header-meta">
        <button class="usx-btn usx-btn--secondary m3-button" @click="handleRefresh">
          <UIcon name="refresh" />
          <span>Refresh</span>
        </button>
      </div>
    </div>

    <!-- Crash recovery banner via USX Callout Caution -->
    <div v-if="downServices.length > 0" class="usx-callout usx-callout-caution">
      <div class="usx-callout-header">
        <span class="material-symbols-outlined">bug_report</span>
        <span>{{ downServices.length }} Service{{ downServices.length > 1 ? "s" : "" }} Not Responding</span>
      </div>
      <div class="crash-banner-content">
        <span>Restart managed runtimes below or open diagnostics for recovery guidance.</span>
        <button class="usx-btn usx-btn--danger m3-button m3-button-danger" @click="$router.push('/system/s500')">
          <UIcon name="medical_services" />
          <span>Open Crash Recovery</span>
        </button>
      </div>
    </div>

    <!-- Unified Services Table in USX Container Card -->
    <div class="table-container-card">
      <div v-if="visibleServices.length === 0" class="server-empty-state">
        <span class="material-symbols-outlined empty-icon">dns</span>
        <p>No services registered or discovered.</p>
      </div>
      <div v-else class="server-table-wrap">
        <table class="usx-table">
          <thead>
            <tr>
              <th>Service</th>
              <th>Kind</th>
              <th>Description</th>
              <th>Detail</th>
              <th>Status</th>
              <th v-if="downServices.length > 0">Actions</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="svc in visibleServices" :key="svc.id">
              <td>
                <span class="server-service-name-cell">
                  <span class="service-table-icon">
                    <span class="material-symbols-outlined">{{ serviceIcon(svc) }}</span>
                  </span>
                  <span class="service-name-text">{{ svc.name }}</span>
                </span>
              </td>
              <td>
                <span class="kind-pill" :class="`kind-pill--${svc.kind}`">{{ svc.kind }}</span>
              </td>
              <td class="server-desc-cell">{{ svc.description }}</td>
              <td class="server-mono-cell">{{ serviceDetail(svc) }}</td>
              <td>
                <span
                  class="status-pill"
                  :class="`status-pill--${svc.status}`"
                >
                  {{ svc.status }}
                </span>
              </td>
              <td v-if="downServices.length > 0">
                <div v-if="svc.status !== 'up' && svc.actions.includes('restart')" class="crash-inline-actions">
                  <button
                    class="usx-btn usx-btn--ghost crash-btn"
                    title="Restart service"
                    :disabled="actionLoading === svc.name"
                    @click="doRestart(svc.name)"
                  >
                    <UIcon name="restart_alt" />
                  </button>
                </div>
                <span v-else class="server-mono-cell">{{ svc.status === 'up' ? '—' : 'Manual recovery' }}</span>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from "vue";
import { useSnackbarOpsStore } from "../../stores/snackbarOps";
import { useSnackbarStore } from "../../stores/snackbar";
import UIcon from "../../skills/atoms/UIcon.vue";
import { useSettingsStore } from "../../stores/settings";

const srv = useSnackbarOpsStore();
const preferences = useSettingsStore();
// Git / GitHub CLI show only in Developer Mode (Fred, 2026-12-18).
const visibleServices = computed(() => srv.unifiedServices.filter((s) => !s.meta?.developer_only || preferences.advancedView));
const toast = useSnackbarStore();

const actionLoading = ref<string | null>(null);

const downServices = computed(() =>
  visibleServices.value.filter((s) => s.status !== "up"),
);

async function doRestart(name: string) {
  actionLoading.value = name;
  const ok = await srv.restartService(name);
  toast.show(
    ok ? `Service "${name}" restarted` : `Failed to restart "${name}"`,
    ok ? "success" : "error",
    4000,
    "services",
  );
  actionLoading.value = null;
  srv.fetchUnifiedServices();
}

function kindCount(kind: string): number {
  return visibleServices.value.filter((s) => s.kind === kind).length;
}

function serviceIcon(svc: {
  kind: string;
  type: string;
  name: string;
}): string {
  if (svc.kind === "tool") {
    const map: Record<string, string> = {
      git: "code",
      docker: "deployed_code",
      node: "javascript",
      python: "terminal",
      gh: "code",
    };
    return map[svc.name.toLowerCase()] || "build";
  }
  if (svc.kind === "mcp") return "dns";
  return svc.type === "system" ? "settings" : "dns";
}

function serviceDetail(svc: {
  kind: string;
  port: number;
  meta: Record<string, any>;
}): string {
  if (svc.kind === "tool") {
    const ver = svc.meta?.version || "";
    const label = ver ? (/^\d/.test(ver) ? `v${ver}` : ver) : "";
    return svc.meta?.source ? `${label} · ${svc.meta.source}`.trim() : label;
  }
  if (svc.kind === "mcp") {
    return svc.meta?.endpoint || "";
  }
  return svc.port ? `:${svc.port}` : "";
}

onMounted(() => {
  if (srv.unifiedServices.length === 0) {
    srv.fetchUnifiedServices();
  }
});

function handleRefresh() {
  srv.fetchUnifiedServices();

}

</script>

<style scoped>

.services-panel-shell {
  display: flex;
  flex-direction: column;
  gap: 1.5rem;
  width: 100%;
}

/* ── Recipe Header ── */
.recipe-header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  padding-bottom: 0.85rem;
  border-bottom: 1px solid var(--usx-color-outline-variant, color-mix(in srgb, var(--usx-color-on-surface) 10%, transparent));
  flex-wrap: wrap;
  gap: 0.75rem;
}

.header-left {
  display: flex;
  align-items: center;
  gap: 0.75rem;
}

.header-icon {
  font-size: var(--usx-font-size-2xl);
  color: var(--usx-color-primary, var(--usx-color-primary));
}

.recipe-title {
  margin: 0;
  font-size: var(--usx-font-size-xl);
  font-weight: 600;
  color: var(--usx-color-on-surface, var(--usx-color-on-surface));
}

.recipe-desc {
  margin: 0.25rem 0 0;
  font-size: var(--usx-font-size-sm);
  color: var(--usx-color-on-surface-variant, var(--usx-color-on-surface-muted));
}

.header-meta,
.header-actions {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  flex-wrap: wrap;
}

/* ── M3 Button Pattern ── */
.m3-button {
  display: inline-flex;
  align-items: center;
  gap: 0.4rem;
  padding: 0.4rem 0.75rem;
  font-size: var(--usx-font-size-sm);
  font-weight: 500;
  border-radius: var(--usx-radius-sm);
  border: 1px solid var(--usx-color-outline-variant, color-mix(in srgb, var(--usx-color-on-surface) 15%, transparent));
  background: var(--usx-color-surface-container, color-mix(in srgb, var(--usx-color-on-surface) 4%, transparent));
  color: var(--usx-color-on-surface, var(--usx-color-on-surface));
  cursor: pointer;
  transition: all 0.15s ease;
}

.m3-button:hover:not(:disabled) {
  background: var(--usx-color-surface-container-high, color-mix(in srgb, var(--usx-color-on-surface) 8%, transparent));
  border-color: var(--usx-color-outline, color-mix(in srgb, var(--usx-color-on-surface) 25%, transparent));
}

.m3-button:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.m3-button .material-symbols-outlined {
  font-size: var(--usx-font-size-lg);
}

.m3-button-danger {
  background: color-mix(in srgb, var(--usx-color-danger) 15%, transparent);
  border-color: color-mix(in srgb, var(--usx-color-danger) 35%, transparent);
  color: var(--usx-color-danger);
}

.m3-button-danger:hover:not(:disabled) {
  background: color-mix(in srgb, var(--usx-color-danger) 25%, transparent);
}

/* ── Callout Content ── */
.crash-banner-content {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 1rem;
  flex-wrap: wrap;
  margin-top: 0.25rem;
}

/* ── Table Container Card ── */
.table-container-card {
  border-radius: var(--usx-radius-lg);
  background: var(--usx-color-surface-container, color-mix(in srgb, var(--usx-color-on-surface) 3%, transparent));
  border: 1px solid var(--usx-color-outline-variant, color-mix(in srgb, var(--usx-color-on-surface) 8%, transparent));
  overflow: hidden;
}

.server-empty-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 3rem;
  color: var(--usx-color-on-surface-variant, var(--usx-color-on-surface-muted));
}

.empty-icon {
  font-size: var(--usx-font-size-3xl);
  margin-bottom: 0.5rem;
  opacity: 0.5;
}

.server-table-wrap {
  overflow-x: auto;
}

.usx-table {
  width: 100%;
  border-collapse: collapse;
  font-size: var(--usx-font-size-sm);
}

.usx-table th {
  text-align: left;
  font-weight: 600;
  color: var(--usx-color-on-surface-variant, var(--usx-color-on-surface-muted));
  padding: 0.75rem 1rem;
  border-bottom: 1px solid var(--usx-color-outline-variant, color-mix(in srgb, var(--usx-color-on-surface) 10%, transparent));
  background: var(--usx-color-surface, var(--usx-color-surface));
  white-space: nowrap;
}

.usx-table td {
  padding: 0.75rem 1rem;
  border-bottom: 1px solid var(--usx-color-outline-variant, color-mix(in srgb, var(--usx-color-on-surface) 5%, transparent));
  vertical-align: middle;
}

.usx-table tr:hover {
  background: var(--usx-color-surface-container-high, color-mix(in srgb, var(--usx-color-on-surface) 3%, transparent));
}

.server-service-name-cell {
  display: inline-flex;
  align-items: center;
  gap: 0.65rem;
  font-weight: 500;
  color: var(--usx-color-on-surface, var(--usx-color-on-surface));
}

.service-table-icon {
  width: 28px;
  height: 28px;
  border-radius: var(--usx-radius-sm);
  background: color-mix(in srgb, var(--usx-color-primary) 12%, transparent);
  display: inline-flex;
  align-items: center;
  justify-content: center;
  color: var(--usx-color-primary, var(--usx-color-primary));
}

.service-table-icon .material-symbols-outlined {
  font-size: var(--usx-font-size-base);
}

.service-name-text {
  font-size: var(--usx-font-size-sm);
  font-weight: 600;
}

.server-desc-cell {
  font-size: var(--usx-font-size-sm);
  color: var(--usx-color-on-surface-variant, var(--usx-color-on-surface-muted));
  max-width: 320px;
}

.server-mono-cell {
  font-family: var(--usx-font-family-mono, monospace);
  font-size: var(--usx-font-size-xs);
  color: var(--usx-color-on-surface-variant, var(--usx-color-on-surface-muted));
}

/* ── Pills and Badges ── */
.kind-pill {
  font-size: var(--usx-font-size-xs);
  text-transform: uppercase;
  font-weight: 600;
  padding: 0.15rem 0.45rem;
  border-radius: var(--usx-radius-sm);
  background: color-mix(in srgb, var(--usx-color-on-surface) 6%, transparent);
  color: var(--usx-color-on-surface-variant, var(--usx-color-on-surface-muted));
  font-family: var(--usx-font-family-mono, monospace);
}

.kind-pill--service {
  background: color-mix(in srgb, var(--usx-color-primary) 12%, transparent);
  color: var(--usx-color-primary);
}

.kind-pill--tool {
  background: color-mix(in srgb, var(--usx-color-success) 12%, transparent);
  color: var(--usx-color-success);
}

.kind-pill--mcp {
  background: color-mix(in srgb, var(--usx-color-warning) 12%, transparent);
  color: var(--usx-color-warning);
}

.status-pill {
  display: inline-flex;
  align-items: center;
  font-size: var(--usx-font-size-xs);
  font-weight: 600;
  text-transform: uppercase;
  padding: 0.15rem 0.5rem;
  border-radius: var(--usx-radius-full);
  letter-spacing: 0.03em;
}

.status-pill--up {
  background: color-mix(in srgb, var(--usx-color-success) 15%, transparent);
  color: var(--usx-color-success);
}

.status-pill--degraded {
  background: color-mix(in srgb, var(--usx-color-warning) 15%, transparent);
  color: var(--usx-color-warning);
}

.status-pill--down {
  background: color-mix(in srgb, var(--usx-color-danger) 15%, transparent);
  color: var(--usx-color-danger);
}

.status-pill--neutral {
  background: color-mix(in srgb, var(--usx-color-on-surface) 6%, transparent);
  color: var(--usx-color-on-surface-variant, var(--usx-color-on-surface-muted));
}

.crash-inline-actions {
  display: flex;
  gap: 0.35rem;
}

.crash-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 28px;
  height: 28px;
  border: 1px solid var(--usx-color-outline-variant, color-mix(in srgb, var(--usx-color-on-surface) 15%, transparent));
  border-radius: var(--usx-radius-sm);
  background: transparent;
  color: var(--usx-color-on-surface-variant, var(--usx-color-on-surface-muted));
  cursor: pointer;
  transition: all 0.15s ease;
}

.crash-btn:hover:not(:disabled) {
  color: var(--usx-color-danger);
  border-color: var(--usx-color-danger);
  background: color-mix(in srgb, var(--usx-color-danger) 12%, transparent);
}

.crash-btn .material-symbols-outlined {
  font-size: var(--usx-font-size-base);
}

</style>
