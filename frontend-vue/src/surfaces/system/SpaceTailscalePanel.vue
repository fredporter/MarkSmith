<template>
  <section class="space-tailscale" aria-labelledby="space-tailscale-heading">
    <div class="space-tailscale__intro">
      <h3 id="space-tailscale-heading">Tailscale</h3>
      <p>
        This device, its tailnet peers and Serve mappings. Config values
        below are the recorded intent; applying a rename or Serve change
        to Tailscale itself is the GUI/sudo step at the bottom.
      </p>
    </div>

    <p v-if="loading" role="status">Loading Tailscale status…</p>
    <p v-else-if="error" role="alert" class="space-tailscale__error">{{ error }}</p>

    <template v-else-if="status">
      <p v-if="!status.available" role="status">
        Tailscale CLI not answering on this device. Open the Tailscale
        app, confirm this device is connected, then re-check.
      </p>

      <dl class="space-tailscale__details">
        <dt>This device</dt>
        <dd>{{ status.device.hostname }}<template v-if="status.device.device_name"> · {{ status.device.device_name }}</template></dd>
        <template v-if="status.self">
          <dt>MagicDNS</dt><dd>{{ status.self.dns_name || "—" }}</dd>
          <dt>Tailnet IP</dt><dd>{{ status.self.ips.join(", ") || "—" }}</dd>
        </template>
        <template v-if="status.magic_dns_suffix">
          <dt>MagicDNS suffix</dt><dd>{{ status.magic_dns_suffix }}</dd>
        </template>
        <template v-if="status.tailnet">
          <dt>Tailnet</dt><dd>{{ status.tailnet }}</dd>
        </template>
        <template v-if="status.backend_state">
          <dt>State</dt><dd>{{ status.backend_state }}</dd>
        </template>
      </dl>

      <h4>Peers</h4>
      <p v-if="!status.peers.length" role="status">No peers reported.</p>
      <ul v-else class="space-tailscale__peers">
        <li v-for="peer in status.peers" :key="peer.dns_name || peer.hostname" class="space-tailscale__peer">
          <strong>{{ peer.hostname }}</strong>
          <span>{{ peer.dns_name }}</span>
          <span>{{ peer.os }}</span>
          <UBadge :type="peer.online ? 'info' : 'warning'" size="sm">
            {{ peer.online ? "online" : "offline" }}
          </UBadge>
        </li>
      </ul>

      <h4>Serve mappings</h4>
      <p v-if="!status.serve.length" role="status">No Serve mappings on this device.</p>
      <ul v-else class="space-tailscale__peers">
        <li v-for="row in status.serve" :key="`${row.host_port}${row.path}`" class="space-tailscale__peer">
          <strong>{{ row.host_port }}{{ row.path }}</strong>
          <span>→ {{ row.proxy || "—" }}</span>
        </li>
      </ul>

      <form class="space-tailscale__config" @submit.prevent="saveConfig">
        <h4>Config</h4>
        <label class="space-tailscale__field">
          Device name
          <input v-model.trim="config.tailscale_device_name" autocomplete="off"
            placeholder="wonderland" :disabled="busy" />
          <small>Recorded intent. Renaming in Tailscale is the step below.</small>
        </label>
        <div class="space-tailscale__grid">
          <label class="space-tailscale__field">
            MarkSmith Serve port
            <input v-model.trim="config.tailscale_serve_port" inputmode="numeric"
              pattern="[0-9]{2,5}" required :disabled="busy" />
          </label>
          <label class="space-tailscale__field">
            SnackMachine bridge port
            <input v-model.trim="config.tailscale_bridge_port" inputmode="numeric"
              pattern="[0-9]{2,5}" required :disabled="busy" />
          </label>
        </div>
        <div class="space-tailscale__actions">
          <button type="submit" class="usx-btn usx-btn--primary" :disabled="busy">
            <UIcon name="save" /> Save config
          </button>
          <button type="button" class="usx-btn" :disabled="busy || loading" @click="refresh">
            <UIcon name="refresh" /> Re-check
          </button>
        </div>
        <p v-if="notice" role="status">{{ notice }}</p>
      </form>

      <p class="space-tailscale__step">{{ status.setup_step }}</p>
    </template>
  </section>
</template>

<script setup lang="ts">
/**
 * Space > Tailscale config tab (Fred, 2026-12-25). Read-only status
 * from the backend (tailscale CLI), editable config-sheet values via
 * the variables store, and the exact GUI/sudo step for changes that
 * cannot be applied from the page.
 */
import { onMounted, reactive, ref } from "vue";
import { UCORE_BASE } from "../../api/base";
import UBadge from "../../skills/atoms/UBadge.vue";
import UIcon from "../../skills/atoms/UIcon.vue";

interface Peer {
  hostname: string;
  dns_name: string;
  os: string;
  online: boolean;
  ips: string[];
}
interface TailscaleStatus {
  available: boolean;
  backend_state: string | null;
  self: Peer | null;
  peers: Peer[];
  magic_dns_suffix: string | null;
  tailnet: string | null;
  device: { hostname: string; device_name: string | null; platform: string };
  serve: Array<{ host_port: string; path: string; proxy: string | null }>;
  config: Record<string, string>;
  setup_step: string;
}

const loading = ref(true);
const busy = ref(false);
const error = ref("");
const notice = ref("");
const status = ref<TailscaleStatus | null>(null);
const config = reactive({
  tailscale_device_name: "",
  tailscale_serve_port: "8443",
  tailscale_bridge_port: "8490",
});

async function refresh() {
  loading.value = true;
  error.value = "";
  try {
    const response = await fetch(`${UCORE_BASE}/api/system/space/tailscale`);
    if (!response.ok) throw new Error(`Tailscale status failed (${response.status}).`);
    status.value = await response.json();
    Object.assign(config, status.value?.config ?? {});
  } catch (failure) {
    error.value = failure instanceof Error ? failure.message : "Could not load Tailscale status.";
  } finally {
    loading.value = false;
  }
}

async function saveConfig() {
  busy.value = true;
  error.value = "";
  notice.value = "";
  try {
    const response = await fetch(`${UCORE_BASE}/api/variables/user`, {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ ...config }),
    });
    if (!response.ok) throw new Error((await response.text()).slice(0, 300));
    notice.value = "Config saved. Apply renames/Serve changes with the step below, then re-check.";
  } catch (failure) {
    error.value = failure instanceof Error ? failure.message : "Could not save config.";
  } finally {
    busy.value = false;
  }
}

onMounted(refresh);
</script>

<style scoped>
.space-tailscale {
  display: grid;
  gap: var(--usx-spacing-md);
  min-width: 0;
}
.space-tailscale__intro {
  display: grid;
  gap: var(--usx-spacing-xs);
  min-width: 0;
}
.space-tailscale h3,
.space-tailscale h4,
.space-tailscale p {
  margin: 0;
}
.space-tailscale__intro p,
.space-tailscale__step,
.space-tailscale__field small {
  color: var(--usx-color-on-surface-muted);
  font-size: var(--usx-font-size-sm);
}
.space-tailscale__error {
  color: var(--usx-color-danger);
}
.space-tailscale__details {
  display: grid;
  grid-template-columns: auto 1fr;
  gap: var(--usx-spacing-xs) var(--usx-spacing-md);
  margin: 0;
  min-width: 0;
}
.space-tailscale__details dd {
  margin: 0;
  overflow-wrap: anywhere;
}
.space-tailscale__peers {
  display: grid;
  gap: var(--usx-spacing-sm);
  margin: 0;
  padding: 0;
  list-style: none;
}
.space-tailscale__peer {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--usx-spacing-sm);
  min-width: 0;
  padding: var(--usx-card-padding);
  border: var(--usx-border-width) solid var(--usx-color-border);
  border-radius: var(--usx-radius-md);
  background: var(--usx-color-surface-variant);
}
.space-tailscale__peer span {
  color: var(--usx-color-on-surface-muted);
  font-size: var(--usx-font-size-sm);
  overflow-wrap: anywhere;
}
.space-tailscale__config {
  display: grid;
  gap: var(--usx-spacing-sm);
  min-width: 0;
}
.space-tailscale__grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 16rem), 1fr));
  gap: var(--usx-spacing-sm);
}
.space-tailscale__field {
  display: grid;
  gap: var(--usx-spacing-xs);
  min-width: 0;
}
.space-tailscale__field input {
  min-width: 0;
  min-height: var(--usx-touch-min);
  color: var(--usx-color-on-surface);
  background: var(--usx-color-surface);
  border: var(--usx-border-width) solid var(--usx-color-border);
  border-radius: var(--usx-radius-md);
  padding-inline: var(--usx-spacing-md);
}
.space-tailscale__actions {
  display: flex;
  flex-wrap: wrap;
  gap: var(--usx-spacing-sm);
}
</style>
