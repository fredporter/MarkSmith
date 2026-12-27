<template>
  <section class="network" aria-labelledby="network-heading">
    <div class="network__header">
      <div>
        <h2 id="network-heading">Network</h2>
        <p>
          everland, agentdigital and wonderland: state, config, repos,
          services, versions and sync debt, probed live.
        </p>
        <p v-if="report">{{ report.routing_policy }}</p>
        <p v-if="report">
          {{ report.summary.online }}/{{ report.devices.length }} online
          · {{ report.summary.lan_direct }} LAN-direct
          · {{ report.summary.tailscale_fallback }} on Tailscale fallback
          · {{ report.summary.sync_attention }} repos need sync attention
          · checked {{ checkedAt }}
        </p>
      </div>
      <button type="button" class="usx-btn usx-btn--secondary"
        :disabled="loading" @click="refresh(true)">
        <UIcon name="refresh" /> Probe again
      </button>
    </div>

    <p v-if="loading && !report" role="status">Probing LAN and tailnet…</p>
    <p v-else-if="error" role="alert" class="network__error">{{ error }}</p>

    <template v-if="report">
      <article v-for="device in report.devices" :key="device.id"
        class="network__device">
        <div class="network__device-head">
          <div>
            <h3>
              {{ device.label }}
              <span v-if="device.is_self">(this device)</span>
            </h3>
            <p>
              {{ device.hardware }} · {{ device.role }} ·
              Space {{ device.space }} ({{ device.mode }})
            </p>
          </div>
          <div class="network__badges">
            <UBadge :type="device.online ? 'info' : 'warning'" size="sm">
              {{ device.health }}
            </UBadge>
            <UBadge :type="routeBadge(device)" size="sm">
              {{ routeLabel(device) }}
            </UBadge>
          </div>
        </div>

        <dl class="network__details">
          <dt>Host</dt>
          <dd>{{ device.hostname || "—" }} · {{ device.user || "—" }} ·
            {{ device.os || "—" }}</dd>
          <dt>LAN</dt>
          <dd>
            {{ (device.lan_hosts || []).join(", ") || "—" }}
            <template v-if="device.lan_ips?.length">
              · {{ device.lan_ips.join(", ") }}
            </template>
            · {{ routeText(device.route.lan) }}
          </dd>
          <dt>Tailscale</dt>
          <dd>
            {{ device.route.tailnet.host }}
            <template v-if="device.tailnet_ip">· {{ device.tailnet_ip }}</template>
            · {{ routeText(device.route.tailnet) }}
          </dd>
          <dt>Versions</dt>
          <dd>{{ versionsText(device) }}</dd>
          <dt>Config</dt>
          <dd>
            Serve :{{ device.serve_port || 8443 }}
            <template v-if="device.config">
              · {{ device.config.code_root }}
              · canonical venv {{ device.config.canonical_venv ? "yes" : "no" }}
            </template>
          </dd>
          <dt>Sync debt</dt>
          <dd>{{ syncText(device) }}</dd>
        </dl>

        <p v-if="device.note" role="status">{{ device.note }}</p>

        <div class="network__columns">
          <div>
            <h4>Services</h4>
            <p v-if="!device.services?.length">Not reported by this build.</p>
            <ul v-else class="network__list">
              <li v-for="service in device.services" :key="service.name">
                <UBadge :type="service.running ? 'info' : 'warning'" size="sm">
                  {{ service.running ? "running" : "down" }}
                </UBadge>
                <strong>{{ service.name }}</strong>
                <span>:{{ service.port }}<template v-if="service.detail">
                  · {{ service.detail }}</template></span>
              </li>
            </ul>
          </div>
          <div>
            <h4>Repos installed</h4>
            <p v-if="!device.repos?.length">Not reported by this build.</p>
            <ul v-else class="network__list">
              <li v-for="repo in device.repos" :key="repo.name">
                <UBadge :type="repo.sync === 'clean' ? 'info' : 'warning'"
                  size="sm">{{ repo.sync }}</UBadge>
                <strong>{{ repo.name }}</strong>
                <span>
                  {{ repo.branch || "—" }} {{ repo.head || "" }}
                  <template v-if="repo.version">· v{{ repo.version }}</template>
                  <template v-if="repo.dirty">· {{ repo.dirty }} dirty</template>
                  <template v-if="repo.ahead">· {{ repo.ahead }} ahead</template>
                  <template v-if="repo.behind">· {{ repo.behind }} behind</template>
                </span>
              </li>
            </ul>
          </div>
        </div>

        <div class="network__actions">
          <RouterLink class="usx-btn" to="/system?tab=setup">
            Setup story for {{ device.label }}
          </RouterLink>
          <a v-if="device.route.tailnet.serve_url" class="usx-btn"
            :href="device.route.tailnet.serve_url" target="_blank"
            rel="noreferrer">Open via Tailscale</a>
          <span v-if="device.route.lan.tunnel" class="network__tunnel">
            LAN tunnel: {{ device.route.lan.tunnel }}
          </span>
        </div>
      </article>

      <p class="network__foot">
        Tailnet {{ report.tailnet.tailnet || "—" }} ·
        {{ report.tailnet.backend_state || "state unknown" }} ·
        Serve mappings on this device: {{ report.tailnet.serve.length }}.
        Away from home the LAN route drops and Tailscale carries it;
        nothing to reconfigure.
      </p>
    </template>
  </section>
</template>

<script setup lang="ts">
/**
 * Server > Network (Fred, 2026-12-27): home-network devices with
 * live LAN-direct / Tailscale-fallback routing health. All state
 * comes from GET /api/server/network; the panel invents nothing.
 */
import { computed, onMounted, ref } from "vue";
import { UCORE_BASE } from "../../api/base";
import UBadge from "../../skills/atoms/UBadge.vue";
import UIcon from "../../skills/atoms/UIcon.vue";

interface RouteLeg {
  ok: boolean;
  host?: string | null;
  ip?: string | null;
  ms?: number | null;
  error?: string | null;
  serve_url?: string;
  tunnel?: string;
}
interface Repo {
  name: string; branch: string | null; head: string | null;
  version: string | null; dirty: number; ahead: number;
  behind: number; sync: string;
}
interface Service {
  name: string; port: number; running: boolean;
  ms: number | null; detail: string | null;
}
interface Device {
  id: string; label: string; hardware?: string; role?: string;
  space?: string; mode?: string; user?: string; hostname?: string;
  os?: string; lan_hosts?: string[]; lan_ips?: string[];
  serve_port?: number; is_self: boolean; online: boolean;
  health: string; tailnet_ip?: string | null; note?: string;
  versions?: Record<string, string | null>;
  config?: { code_root: string; canonical_venv: boolean };
  repos?: Repo[]; services?: Service[];
  sync_debt?: { repos: number; dirty: number; ahead: number;
    behind: number; diverged: string[]; attention: string[] } | null;
  route: { preferred: string; lan: RouteLeg; tailnet: RouteLeg };
}
interface Report {
  generated_at: string; this_device: string; routing_policy: string;
  tailnet: { available: boolean; backend_state: string | null;
    tailnet: string | null; serve: unknown[] };
  devices: Device[];
  summary: { online: number; lan_direct: number;
    tailscale_fallback: number; unreachable: number;
    sync_attention: number };
}

const loading = ref(true);
const error = ref("");
const report = ref<Report | null>(null);
const checkedAt = computed(() =>
  report.value ? new Date(report.value.generated_at).toLocaleTimeString() : "");

function routeLabel(device: Device): string {
  return {
    "self": "this device",
    "lan-direct": "LAN-direct",
    "tailscale-fallback": "Tailscale fallback",
    "unreachable": "unreachable",
  }[device.route.preferred] || device.route.preferred;
}
function routeBadge(device: Device): "info" | "warning" {
  return device.route.preferred === "lan-direct"
    || device.route.preferred === "self" ? "info" : "warning";
}
function routeText(leg: RouteLeg): string {
  if (leg.ok) return leg.ms != null ? `reachable, ${leg.ms}ms` : "reachable";
  return leg.error ? `not reachable (${leg.error})` : "not reachable";
}
function versionsText(device: Device): string {
  const versions = device.versions || {};
  const parts = Object.entries(versions)
    .filter(([, value]) => value)
    .map(([name, value]) => `${name} ${value}`);
  return parts.length ? parts.join(" · ") : "not reported by this build";
}
function syncText(device: Device): string {
  const debt = device.sync_debt;
  if (!debt) return "not reported by this build";
  if (!debt.attention.length) return `${debt.repos} repos, all clean`;
  return `${debt.repos} repos · ${debt.dirty} dirty · `
    + `${debt.ahead} ahead · ${debt.behind} behind`
    + (debt.diverged.length ? ` · diverged: ${debt.diverged.join(", ")}` : "")
    + ` · attention: ${debt.attention.join(", ")}`;
}

async function refresh(fresh = false) {
  loading.value = true;
  error.value = "";
  try {
    const response = await fetch(
      `${UCORE_BASE}/api/server/network${fresh ? "?fresh=1" : ""}`);
    if (!response.ok) {
      throw new Error(`Network probe failed (${response.status}).`);
    }
    report.value = await response.json();
  } catch (failure) {
    error.value = failure instanceof Error
      ? failure.message : "Could not probe the home network.";
  } finally {
    loading.value = false;
  }
}

onMounted(() => refresh());
</script>

<style scoped>
.network {
  display: grid;
  gap: var(--usx-spacing-md);
  min-width: 0;
}
.network h2,
.network h3,
.network h4,
.network p {
  margin: 0;
}
.network__header,
.network__device-head {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-start;
  justify-content: space-between;
  gap: var(--usx-spacing-md);
  min-width: 0;
}
.network__header p,
.network__device-head p,
.network__foot {
  color: var(--usx-color-on-surface-muted);
  font-size: var(--usx-font-size-sm);
}
.network__error {
  color: var(--usx-color-danger);
}
.network__device {
  display: grid;
  gap: var(--usx-spacing-md);
  min-width: 0;
  padding: var(--usx-card-padding);
  border: var(--usx-border-width) solid var(--usx-color-border);
  border-radius: var(--usx-radius-md);
  background: var(--usx-color-surface-variant);
}
.network__badges,
.network__actions {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--usx-spacing-sm);
}
.network__details {
  display: grid;
  grid-template-columns: auto 1fr;
  gap: var(--usx-spacing-xs) var(--usx-spacing-md);
  margin: 0;
  min-width: 0;
}
.network__details dt {
  font-weight: 600;
}
.network__details dd {
  margin: 0;
  overflow-wrap: anywhere;
}
.network__columns {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 18rem), 1fr));
  gap: var(--usx-spacing-md);
  min-width: 0;
}
.network__list {
  display: grid;
  gap: var(--usx-spacing-xs);
  margin: var(--usx-spacing-sm) 0 0;
  padding: 0;
  list-style: none;
}
.network__list li {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--usx-spacing-sm);
  min-width: 0;
}
.network__list span,
.network__tunnel {
  color: var(--usx-color-on-surface-muted);
  font-size: var(--usx-font-size-sm);
  overflow-wrap: anywhere;
}
</style>
