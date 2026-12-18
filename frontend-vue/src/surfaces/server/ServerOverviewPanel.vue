<template>
  <div class="server-dashboard" v-if="!srv.loading">
    <!-- Header strip -->
    <div class="recipe-header">
      <div class="header-left">
        <span class="material-symbols-outlined header-icon">dashboard</span>
        <div>
          <h2 class="recipe-title">Server Overview</h2>
          <p class="recipe-desc">
            {{ statusHeading }} &middot; {{ statusSummary }}
          </p>
          <p class="recipe-desc">
            {{ srv.services.length }} services &middot; {{ srv.upCount }} online &middot; checked {{ lastCheck }}
          </p>
        </div>
      </div>
      <div class="header-meta">
        <span class="recipe-badge">{{ statusCode }}</span>
        <button class="usx-btn usx-btn--secondary" @click="refreshHealth">Refresh Health</button>
        <button
          v-if="unhealthy.length"
          class="usx-btn usx-btn--danger"
          @click="restartUnhealthy"
        >
          Restart {{ unhealthy.length }} unhealthy service{{ unhealthy.length === 1 ? '' : 's' }}
        </button>
      </div>
    </div>

    <!-- USX Card Matrix for System Metrics -->
    <div class="matrix-grid">
      <!-- Health Score -->
      <div class="matrix-card">
        <div class="card-top-row">
          <div class="icon-avatar" :class="`icon-avatar--${healthClass}`">
            <span class="material-symbols-outlined">health_and_safety</span>
          </div>
          <span class="card-tag">Overall</span>
        </div>
        <h3 class="card-title">System Health</h3>
        <p class="card-description">Service availability.</p>
        <div class="card-footer">
          <span class="card-metric" :class="`metric--${healthClass}`">{{ srv.healthPct }}%</span>
          <span class="card-metric-sub">Nominal</span>
        </div>
      </div>

      <!-- Online -->
      <div class="matrix-card">
        <div class="card-top-row">
          <div class="icon-avatar icon-avatar--success">
            <span class="material-symbols-outlined">check_circle</span>
          </div>
          <span class="card-tag card-tag--success">Normal</span>
        </div>
        <h3 class="card-title">Online Services</h3>
        <p class="card-description">Responding local services and background workers.</p>
        <div class="card-footer">
          <span class="card-metric metric--success">{{ srv.upCount }} Up</span>
          <span class="card-metric-sub">of {{ srv.services.length }} total</span>
        </div>
      </div>

      <!-- Degraded -->
      <div class="matrix-card">
        <div class="card-top-row">
          <div class="icon-avatar icon-avatar--warning">
            <span class="material-symbols-outlined">warning</span>
          </div>
          <span class="card-tag card-tag--warning">Investigate</span>
        </div>
        <h3 class="card-title">Degraded</h3>
        <p class="card-description">Services experiencing latency, throttling, or partial capability.</p>
        <div class="card-footer">
          <span class="card-metric metric--warning">{{ srv.degradedCount }} Degraded</span>
          <span class="card-metric-sub">Attention needed</span>
        </div>
      </div>

      <!-- Down -->
      <div class="matrix-card">
        <div class="card-top-row">
          <div class="icon-avatar icon-avatar--danger">
            <span class="material-symbols-outlined">error</span>
          </div>
          <span class="card-tag card-tag--danger">Down</span>
        </div>
        <h3 class="card-title">Offline</h3>
        <p class="card-description">Services stopped or unreachable on their designated local port.</p>
        <div class="card-footer">
          <span class="card-metric metric--danger">{{ srv.downCount }} Down</span>
          <span class="card-metric-sub">Action required</span>
        </div>
      </div>
    </div>

    <p v-if="unhealthy.length" class="overview-unhealthy">
      Unhealthy: {{ unhealthy.map((s) => s.name).join(', ') }} — review in Services,
      check Logs, or open System Pages for recovery guidance.
    </p>
    <nav class="overview-links" aria-label="Server sections">
      <RouterLink class="usx-btn usx-btn--secondary" to="/server?tab=services">Services</RouterLink>
      <RouterLink class="usx-btn usx-btn--secondary" to="/server?tab=logs">Logs</RouterLink>
      <RouterLink class="usx-btn usx-btn--secondary" to="/server?tab=pages">System Pages</RouterLink>
    </nav>
  </div>

  <div v-else class="server-loading">
    <span class="material-symbols-outlined spinning">progress_activity</span>
    <span>Loading service status…</span>
  </div>
</template>

<script setup lang="ts">
import { computed, ref } from "vue";
import { useSnackbarOpsStore } from "../../stores/snackbarOps";
import { useToast } from "../../composables/useToast";

const srv = useSnackbarOpsStore();
const { toast } = useToast();
const lastCheck = ref(new Date().toLocaleString());

const healthClass = computed(() => {
  const pct = srv.healthPct;
  return pct >= 80 ? "success" : pct >= 50 ? "warning" : "danger";
});

const unhealthy = computed(() => srv.services.filter((s) => s.status !== "up"));

const statusCode = computed(() =>
  srv.healthPct < 50 ? "S500" : srv.healthPct < 80 ? "S300" : srv.healthPct < 100 ? "S101" : "S100",
);
const statusHeading = computed(() =>
  srv.healthPct < 50
    ? "System Critical"
    : srv.healthPct < 80
      ? "System Degraded"
      : srv.healthPct < 100
        ? "System Partially Healthy"
        : "System Healthy",
);
const statusSummary = computed(() =>
  srv.healthPct < 50
    ? "Multiple services are down or degraded. Immediate attention required."
    : srv.healthPct < 80
      ? "Some services are experiencing issues. Investigation recommended."
      : srv.healthPct < 100
        ? "Most services operational with minor issues."
        : "All services are operating normally.",
);

async function refreshHealth() {
  await Promise.all([srv.fetchHealth(), srv.fetchUnifiedServices()]);
  lastCheck.value = new Date().toLocaleString();
  toast("Health refreshed.", "info");
}

async function restartUnhealthy() {
  if (!unhealthy.value.length) {
    toast("Every service is already up; nothing was restarted.", "info");
    return;
  }
  const restarted: string[] = [];
  const failed: string[] = [];
  for (const service of unhealthy.value) {
    const ok = await srv.restartService(service.name);
    (ok ? restarted : failed).push(service.name);
  }
  await Promise.all([srv.fetchHealth(), srv.fetchUnifiedServices()]);
  lastCheck.value = new Date().toLocaleString();
  if (failed.length) {
    toast(`Restart failed for ${failed.join(", ")}.`, "error");
  } else {
    toast(`Restarted ${restarted.join(", ")}.`, "success");
  }
}
</script>

<style scoped>
.server-dashboard {
  display: flex;
  flex-direction: column;
  gap: 1.5rem;
  width: 100%;
}

.server-loading {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 0.75rem;
  padding: 3rem;
  color: var(--usx-color-on-surface-variant, var(--usx-color-on-surface-muted));
  font-size: var(--usx-font-size-sm);
}

.spinning {
  animation: spin 1s linear infinite;
}

@keyframes spin {
  from { transform: rotate(0deg); }
  to { transform: rotate(360deg); }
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

.header-meta {
  display: flex;
  gap: 0.5rem;
}

.recipe-badge {
  font-size: var(--usx-font-size-xs);
  padding: 0.25rem 0.6rem;
  background: var(--usx-color-surface-container, color-mix(in srgb, var(--usx-color-on-surface) 6%, transparent));
  border-radius: var(--usx-radius-sm);
  color: var(--usx-color-on-surface-variant, var(--usx-color-on-surface-muted));
  font-family: var(--usx-font-family-mono, monospace);
}

/* ── USX Card Matrix ── */
.matrix-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(240px, 1fr));
  gap: 1rem;
  width: 100%;
}

.matrix-card {
  display: flex;
  flex-direction: column;
  padding: 1.25rem;
  border-radius: var(--usx-radius-lg);
  background: var(--usx-color-surface-container, color-mix(in srgb, var(--usx-color-on-surface) 4%, transparent));
  border: 1px solid var(--usx-color-outline-variant, color-mix(in srgb, var(--usx-color-on-surface) 8%, transparent));
  transition: transform 0.15s ease, box-shadow 0.15s ease, background 0.15s ease;
}

.matrix-card:hover {
  background: var(--usx-color-surface-container-high, color-mix(in srgb, var(--usx-color-on-surface) 7%, transparent));
  border-color: var(--usx-color-outline, color-mix(in srgb, var(--usx-color-on-surface) 20%, transparent));
  transform: translateY(-2px);
  box-shadow: 0 4px 12px color-mix(in srgb, var(--usx-color-scrim) 25%, transparent);
}

.card-top-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 0.75rem;
}

.icon-avatar {
  width: var(--usx-control-size-md);
  height: var(--usx-control-size-md);
  border-radius: var(--usx-radius-md);
  background: color-mix(in srgb, var(--usx-color-primary) 12%, transparent);
  display: flex;
  align-items: center;
  justify-content: center;
  color: var(--usx-color-primary, var(--usx-color-primary));
}

.icon-avatar .material-symbols-outlined {
  font-size: var(--usx-font-size-xl);
}

.icon-avatar--success {
  background: color-mix(in srgb, var(--usx-color-success) 12%, transparent);
  color: var(--usx-color-success);
}

.icon-avatar--warning {
  background: color-mix(in srgb, var(--usx-color-warning) 12%, transparent);
  color: var(--usx-color-warning);
}

.icon-avatar--danger {
  background: color-mix(in srgb, var(--usx-color-danger) 12%, transparent);
  color: var(--usx-color-danger);
}

.card-tag {
  font-size: var(--usx-font-size-xs);
  padding: 0.2rem 0.5rem;
  border-radius: var(--usx-radius-lg);
  background: color-mix(in srgb, var(--usx-color-on-surface) 6%, transparent);
  color: var(--usx-color-on-surface-variant, var(--usx-color-on-surface-muted));
  font-weight: 500;
}

.card-tag--success {
  background: color-mix(in srgb, var(--usx-color-success) 12%, transparent);
  color: var(--usx-color-success);
}

.card-tag--warning {
  background: color-mix(in srgb, var(--usx-color-warning) 12%, transparent);
  color: var(--usx-color-warning);
}

.card-tag--danger {
  background: color-mix(in srgb, var(--usx-color-danger) 12%, transparent);
  color: var(--usx-color-danger);
}

.card-title {
  margin: 0 0 0.35rem;
  font-size: var(--usx-font-size-base);
  font-weight: 600;
  color: var(--usx-color-on-surface, var(--usx-color-on-surface));
}

.card-description {
  margin: 0 0 1rem;
  font-size: var(--usx-font-size-sm);
  line-height: 1.4;
  color: var(--usx-color-on-surface-variant, var(--usx-color-on-surface-muted));
  flex: 1;
}

.card-footer {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  padding-top: 0.75rem;
  border-top: 1px solid var(--usx-color-outline-variant, color-mix(in srgb, var(--usx-color-on-surface) 6%, transparent));
}

.card-metric {
  font-size: var(--usx-font-size-2xl);
  font-family: var(--usx-font-family-mono, monospace);
  font-weight: 700;
  color: var(--usx-color-on-surface, var(--usx-color-on-surface));
}

.card-metric-sub {
  font-size: var(--usx-font-size-xs);
  color: var(--usx-color-on-surface-variant, var(--usx-color-on-surface-muted));
}

.metric--success { color: var(--usx-color-success); }
.metric--warning { color: var(--usx-color-warning); }
.metric--danger { color: var(--usx-color-danger); }

.overview-unhealthy {
  margin: 0;
  font-size: var(--usx-font-size-sm);
  color: var(--usx-color-warning);
}
.overview-links {
  display: flex;
  gap: 0.5rem;
  flex-wrap: wrap;
}
</style>
