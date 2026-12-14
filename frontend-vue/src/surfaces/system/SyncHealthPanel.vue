<script setup lang="ts">
import { onMounted, ref } from "vue";
import { useRouter } from "vue-router";
import UIcon from "../../skills/atoms/UIcon.vue";

interface SyncNotification {
  id: string;
  workflow: string;
  reason: string;
  title?: string;
  body?: string;
  state: string;
  acknowledged?: boolean;
  attempts?: number;
  last_attempt?: string;
  next_attempt_at?: string;
  deep_link?: string;
}

interface PlatformHealth {
  schema?: string;
  status?: string;
  binding_constraint?: string | null;
  held_reason?: string;
  job_held?: boolean;
  available_space?: { target_free_bytes?: number };
  archive_growth?: { history_bytes?: number; vault_used_bytes?: number };
  recovery_status?: { fixity_status?: string };
}

const router = useRouter();
const notifications = ref<SyncNotification[]>([]);
const health = ref<PlatformHealth | null>(null);
const loading = ref(true);
const error = ref("");

function formatBytes(value?: number): string {
  if (value == null) return "unknown";
  if (value < 1024) return `${value} B`;
  const units = ["KiB", "MiB", "GiB", "TiB"];
  let size = value / 1024;
  let unit = 0;
  while (size >= 1024 && unit < units.length - 1) { size /= 1024; unit += 1; }
  return `${size.toFixed(1)} ${units[unit]}`;
}

async function load(): Promise<void> {
  loading.value = true;
  error.value = "";
  try {
    const [notesRes, healthRes] = await Promise.all([
      fetch("/api/system/notifications?state=open&limit=50"),
      fetch("/api/system/health/snapshot"),
    ]);
    if (notesRes.ok) {
      const payload = await notesRes.json();
      notifications.value = Array.isArray(payload.notifications) ? payload.notifications : [];
    }
    if (healthRes.ok) {
      const payload = await healthRes.json();
      health.value = (payload.platform ?? null) as PlatformHealth | null;
    }
  } catch (err) {
    error.value = err instanceof Error ? err.message : "Sync health unavailable";
  } finally {
    loading.value = false;
  }
}

async function openNotificationLink(item: SyncNotification): Promise<void> {
  try {
    const res = await fetch(`/api/system/notifications/${encodeURIComponent(item.id)}/link`);
    if (res.ok) {
      const payload = await res.json();
      const link = typeof payload.deep_link === "string" ? payload.deep_link : "/system";
      if (link.startsWith("/api/")) { await router.push("/system"); return; }
      await router.push(link);
      return;
    }
  } catch { /* fall through to the System page */ }
  await router.push("/system");
}

async function acknowledge(item: SyncNotification): Promise<void> {
  try {
    await fetch(`/api/system/notifications/${encodeURIComponent(item.id)}/acknowledge`, { method: "POST" });
    await load();
  } catch { /* refresh on next load */ }
}

onMounted(() => { void load(); });
</script>

<template>
  <section class="system-panel sync-health" aria-labelledby="sync-health-heading">
    <div class="sync-health-head">
      <h2 id="sync-health-heading" class="surface__panel-title">Sync &amp; Archive Health</h2>
      <button type="button" class="usx-btn sync-health-refresh" :disabled="loading" @click="load">
        <UIcon name="refresh" aria-hidden="true" /> Refresh
      </button>
    </div>
    <p v-if="loading" role="status">Checking sync health…</p>
    <p v-else-if="error" role="alert">{{ error }}</p>
    <template v-else>
      <div v-if="health" class="sync-health-summary">
        <span>Free space: {{ formatBytes(health.available_space?.target_free_bytes) }}</span>
        <span>Archive history: {{ formatBytes(health.archive_growth?.history_bytes ?? health.archive_growth?.vault_used_bytes) }}</span>
        <span>Recovery: {{ health.recovery_status?.fixity_status ?? "unknown" }}</span>
        <span v-if="health.job_held">Held: {{ health.held_reason || health.binding_constraint }}</span>
      </div>
      <p v-if="notifications.length === 0" class="system-muted-copy">No failed or blocked sync jobs.</p>
      <ul v-else class="sync-health-list">
        <li v-for="item in notifications" :key="item.id" class="sync-health-item">
          <span class="sync-health-title">{{ item.title || item.workflow }}</span>
          <span class="sync-health-reason">{{ item.reason || item.state }}</span>
          <span v-if="item.next_attempt_at" class="sync-health-next">Next attempt {{ item.next_attempt_at }}</span>
          <button type="button" class="usx-btn" @click="openNotificationLink(item)">Open run</button>
          <button v-if="!item.acknowledged" type="button" class="usx-btn" @click="acknowledge(item)">Acknowledge</button>
        </li>
      </ul>
    </template>
  </section>
</template>

<style scoped>
.sync-health-head { display: flex; align-items: center; justify-content: space-between; gap: 12px; }
.sync-health-summary { display: flex; flex-wrap: wrap; gap: 12px; }
.sync-health-list { list-style: none; padding: 0; margin: 0; display: grid; gap: 8px; }
.sync-health-item { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }
</style>
