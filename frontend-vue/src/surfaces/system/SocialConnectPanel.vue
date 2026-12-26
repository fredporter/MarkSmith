<template>
  <section class="social-connect" aria-labelledby="social-title">
    <header>
      <h2 id="social-title">uSocial Space settings</h2>
      <p>Manage Cloudflare, CogSend, the local social vault and publication-feed defaults.</p>
    </header>

    <div class="social-field">
      <label for="social-workspace">Space</label>
      <div class="social-actions">
        <div class="social-picker">
          <select id="social-workspace" v-model="selectedName" :disabled="busy || loading">
            <option v-if="!legacyUrl && !visibleWorkspaces.length" value="">No Spaces yet</option>
            <option v-if="legacyUrl && !visibleWorkspaces.some((workspace) => workspace.name === 'fredporter')" value="">wonderland</option>
            <option v-for="workspace in visibleWorkspaces" :key="workspace.name" :value="workspace.name">
              {{ spaceDisplayName(workspace.name) }}
            </option>
          </select>
          <UIcon class="social-picker-chevron" name="expand_more" aria-hidden="true" />
        </div>
        <a v-if="openUrl" class="usx-btn usx-btn--primary" :href="openUrl" target="_blank" rel="noopener noreferrer">
          <UIcon name="open_in_new" /> Open Space
        </a>
        <button v-if="creatableWorkspaces.length" class="usx-btn" type="button" :disabled="busy || loading" @click="showCreate = !showCreate">
          <UIcon :name="showCreate ? 'close' : 'add'" /> {{ showCreate ? "Close setup" : "Add Space" }}
        </button>
        <button class="usx-btn" type="button" :disabled="busy || loading" @click="refresh()">
          <UIcon name="refresh" /> Refresh
        </button>
      </div>
    </div>

    <p v-if="loading" role="status">Loading Spaces…</p>
    <p v-if="error" role="alert" class="social-error">{{ error }}</p>
    <p v-if="notice" role="status">{{ notice }}</p>

    <form v-if="showCreate && creatableWorkspaces.length" class="social-panel" @submit.prevent="create">
      <h3>Add a Space</h3>
      <label class="social-field">
        Space
        <span class="social-picker">
          <select v-model="newName" required :disabled="busy">
            <option v-for="name in creatableWorkspaces" :key="name" :value="name">{{ spaceDisplayName(name) }}</option>
          </select>
          <UIcon class="social-picker-chevron" name="expand_more" aria-hidden="true" />
        </span>
        <small>Feedmachine has three Spaces: wonderland and agentdigital (User){{ developerMode ? ", everland (Developer Mode)" : "" }}.</small>
      </label>
      <label class="social-field">
        Cloudflare Account ID
        <input v-model.trim="accountId" autocomplete="off" maxlength="32"
          pattern="[0-9a-f]{32}" required :disabled="busy" />
      </label>
      <div class="social-actions">
        <button type="submit" class="usx-btn usx-btn--primary" :disabled="busy">
          <UIcon name="add" /> Create configuration
        </button>
      </div>
    </form>

    <template v-if="selected">
      <section class="social-setup-launchers" aria-label="uSocial setup stories">
        <article class="social-panel social-setup-card">
          <UIcon name="campaign" aria-hidden="true" />
          <div>
            <h3>Space Setup</h3>
            <p>Connect the Cloudflare worker, publication feed defaults and Space credentials.</p>
          </div>
          <RouterLink class="usx-btn usx-btn--primary"
            :to="`/social/setup?story=workspace&workspace=${encodeURIComponent(selected.name)}`">
            <UIcon name="auto_stories" /> Launch story
          </RouterLink>
        </article>
        <article class="social-panel social-setup-card">
          <UIcon name="perm_media" aria-hidden="true" />
          <div>
            <h3>Media Library Setup</h3>
            <p>Connect CogSend, choose the local vault and verify local-to-R2 media sync.</p>
          </div>
          <RouterLink class="usx-btn usx-btn--primary"
            :to="`/social/setup?story=media&workspace=${encodeURIComponent(selected.name)}`">
            <UIcon name="auto_stories" /> Launch story
          </RouterLink>
        </article>
      </section>

      <form id="publication-feed" class="social-panel" @submit.prevent="run('feed-settings', {
        feed: {
          title: feedTitle,
          description: feedDescription,
          language: feedLanguage,
          tags: feedTags.split(',').map(tag => tag.trim()).filter(Boolean),
          cta: { label: ctaLabel, url: ctaUrl },
        },
      })">
        <h3>Publication feed</h3>
        <p>These defaults are emitted with each Space feed for CogSend, uHome and content engines.</p>
        <label class="social-field">Feed title<input v-model.trim="feedTitle" maxlength="120" required :disabled="busy" /></label>
        <label class="social-field">Meta description<textarea v-model.trim="feedDescription" maxlength="500" rows="3" :disabled="busy" /></label>
        <div class="social-grid">
          <label class="social-field">Language<input v-model.trim="feedLanguage" maxlength="16" :disabled="busy" /></label>
          <label class="social-field">Default tags<input v-model.trim="feedTags" placeholder="theatre, culture" :disabled="busy" /></label>
        </div>
        <div class="social-grid">
          <label class="social-field">Default CTA<input v-model.trim="ctaLabel" maxlength="80" placeholder="Book tickets" :disabled="busy" /></label>
          <label class="social-field">Default CTA URL<input v-model.trim="ctaUrl" type="url" placeholder="https://" :disabled="busy" /></label>
        </div>
        <div class="social-actions">
          <button type="submit" class="usx-btn" :disabled="busy"><UIcon name="save" /> Save feed defaults</button>
          <a class="usx-btn" :href="`${UCORE_BASE}${selected.feed_url}`" download>
            <UIcon name="rss_feed" /> Download JSON Feed
          </a>
        </div>
      </form>

      <details id="social-connection" class="social-panel social-advanced">
        <summary>Cloudflare Space connection</summary>
        <form @submit.prevent="run('settings', { url, profile })">
        <h3>Cloudflare connection</h3>
        <dl class="social-details">
          <dt>Worker</dt><dd>{{ selected.worker }}</dd>
          <dt>Account ID</dt><dd>{{ selected.account_id }}</dd>
        </dl>
        <label class="social-field">
          Wrangler profile (optional)
          <input v-model.trim="profile" autocomplete="off" maxlength="64"
            pattern="[A-Za-z0-9][A-Za-z0-9_\\-]{0,63}" :disabled="busy" />
        </label>
        <label class="social-field">
          Space URL
          <input v-model.trim="url" type="url" placeholder="https://usocialfeed-studio.example.workers.dev" :disabled="busy" />
        </label>
        <div class="social-actions">
          <button type="submit" class="usx-btn" :disabled="busy || (url === selected.url && profile === selected.profile)">
            <UIcon name="save" /> Save connection
          </button>
        </div>
        </form>
      </details>

      <details class="social-panel social-advanced">
        <summary>Cloudflare deployment</summary>
        <section aria-labelledby="social-deploy">
        <h3 id="social-deploy">Deployment</h3>
        <p>Sign in to Wrangler and enable R2 in the target account. Deploy the Worker, apply the database migrations, then push the Space secrets.</p>
        <div class="social-actions">
          <button class="usx-btn" type="button" :disabled="busy" @click="run('validate')">
            <UIcon name="check_circle" /> Validate configuration
          </button>
          <button class="usx-btn usx-btn--primary" type="button" :disabled="busy" @click="deploy">
            <UIcon name="cloud_upload" /> Deploy to Cloudflare
          </button>
          <button class="usx-btn" type="button" :disabled="busy" @click="run('migrate')">
            <UIcon name="database" /> Apply database migrations
          </button>
        </div>
        </section>
      </details>

      <details class="social-panel social-advanced">
        <summary>Space encryption secret</summary>
        <section aria-labelledby="social-secrets">
        <h3 id="social-secrets">Space secrets</h3>
        <p v-if="selected.has_key">The Space encryption key is saved in uCore. Push it before opening a new instance to claim it.</p>
        <form v-else class="social-key-form" @submit.prevent="saveKey">
          <label class="social-field">
            Encryption key
            <input v-model.trim="key" :type="showKey ? 'text' : 'password'" autocomplete="off"
              pattern="[0-9a-fA-F]{64}" maxlength="64" required :disabled="busy" />
            <small>Keep a copy of the 64-character key. You’ll need it to claim this instance.</small>
          </label>
          <div class="social-actions">
            <button class="usx-btn" type="button" :disabled="busy" @click="generateKey">
              <UIcon name="key" /> Generate key
            </button>
            <button class="usx-btn" type="button" :disabled="busy || !key" @click="showKey = !showKey">
              <UIcon :name="showKey ? 'visibility_off' : 'visibility'" /> {{ showKey ? "Hide key" : "Show key" }}
            </button>
            <button type="submit" class="usx-btn" :disabled="busy || !key"><UIcon name="save" /> Save key</button>
          </div>
        </form>
        <div class="social-actions" v-if="selected.has_key">
          <button class="usx-btn" type="button" :disabled="busy" @click="run('push-secrets')">
            <UIcon name="key" /> Push Space secrets
          </button>
        </div>
        </section>
      </details>

      <details class="social-panel social-advanced">
        <summary>Remove Space</summary>
        <section aria-labelledby="social-remove">
          <h3 id="social-remove">Remove this Space</h3>
          <p>Deletes the local Space record and its stored secrets. The social vault and the deployed Cloudflare resources are kept.</p>
          <form class="social-key-form" @submit.prevent="removeWorkspace">
            <label class="social-field">
              Type <code>{{ spaceDisplayName(selected.name) }}</code> to confirm
              <input v-model.trim="removeConfirm" autocomplete="off" :placeholder="spaceDisplayName(selected.name)" :disabled="busy" />
            </label>
            <div class="social-actions">
              <button type="submit" class="usx-btn usx-btn--danger" :disabled="busy || !removeConfirmed">
                <UIcon name="delete" /> Remove Space
              </button>
            </div>
          </form>
        </section>
      </details>

      <section id="social-local" class="social-panel" aria-labelledby="social-local">
        <h3 id="social-local">CogSend API and local vault</h3>
        <p>The API key lets uCore read this Space's CogSend media library. Local binaries stay outside Git; only Markdown and JSON indexes are tracked.</p>
        <form class="social-key-form" @submit.prevent="saveApiKey">
          <label class="social-field">
            CogSend personal API key
            <input v-model.trim="apiKey" type="password" autocomplete="off"
              placeholder="Paste a read-capable CogSend API key" :disabled="busy" />
            <small v-if="selected.has_api_key">A key is already stored. Saving here replaces it.</small>
          </label>
          <div class="social-actions">
            <button type="submit" class="usx-btn" :disabled="busy || !apiKey"><UIcon name="save" /> Save API key</button>
          </div>
        </form>
        <form class="social-key-form" @submit.prevent="run('vault-settings', { vault: vaultPath })">
          <label class="social-field">
            Space vault
            <input v-model.trim="vaultPath" required :disabled="busy" />
            <small>Choose a path beneath your Vault or Shared documents.</small>
          </label>
          <div class="social-actions">
            <button type="submit" class="usx-btn" :disabled="busy"><UIcon name="folder" /> Save vault path</button>
          </div>
        </form>
      </section>
    </template>
  </section>
</template>

<script setup lang="ts">
import { computed, onMounted, ref, watch } from "vue";
import { UCORE_BASE } from "../../api/base";
import { fetchUiHubCards } from "../../api/uiHubCards";
import type { SocialFeedSettings } from "../../api/social";
import UIcon from "../../skills/atoms/UIcon.vue";
import { SPACES, spaceDisplayName } from "../feedmachine/sections";

/**
 * Space settings controls (entry 55): rendered in place under
 * System > Space via SpaceSettingsPanel. Only the three Spaces exist
 * here — wonderland (fredporter) and agentdigital (fitzroysttheatre)
 * are User, everland (wizard) only when Developer Mode is on, so user
 * and developer Space settings stay mutually hidden. Stable ids keep
 * data and secret namespaces; display names are the Space names.
 * Secret values are never shown; user and Space secrets stay separate.
 */
const props = withDefaults(defineProps<{ developerMode?: boolean }>(), {
  developerMode: false,
});

interface SocialWorkspace {
  name: string;
  account_id: string;
  worker: string;
  url: string;
  profile: string;
  has_key: boolean;
  has_api_key: boolean;
  vault: string;
  feed: SocialFeedSettings;
  feed_url: string;
}

const selectionKey = "ucore.socials.selected-workspace";
const workspaceApi = `${UCORE_BASE}/api/system/social/workspaces`;
const workspaces = ref<SocialWorkspace[]>([]);
const legacyUrl = ref("");
const selectedName = ref(localStorage.getItem(selectionKey) ?? "");
const visibleWorkspaces = computed(() =>
  SPACES
    .filter((space) => space.mode !== "Developer Mode" || props.developerMode)
    .flatMap((space) => workspaces.value.filter((row) => row.name === space.id)),
);
const creatableWorkspaces = computed(() =>
  SPACES
    .filter((space) => space.mode !== "Developer Mode" || props.developerMode)
    .map((space) => space.id)
    .filter((name) => !workspaces.value.some((row) => row.name === name)),
);
const selected = computed(() => visibleWorkspaces.value.find((workspace) => workspace.name === selectedName.value));
const openUrl = computed(() => selected.value ? selected.value.url : legacyUrl.value);
const loading = ref(true);
const busy = ref(false);
const error = ref("");
const notice = ref("");
const showCreate = ref(false);
const newName = ref("");
const accountId = ref("");
const url = ref("");
const profile = ref("");
const key = ref("");
const showKey = ref(false);
const apiKey = ref("");
const vaultPath = ref("");
const removeConfirm = ref("");
const feedTitle = ref("");
const feedDescription = ref("");
const feedLanguage = ref("en");
const feedTags = ref("");
const ctaLabel = ref("");
const ctaUrl = ref("");

watch(selectedName, (name) => {
  localStorage.setItem(selectionKey, name);
  error.value = "";
  notice.value = "";
  key.value = "";
  showKey.value = false;
});
watch([selectedName, () => selected.value?.url, () => selected.value?.profile], ([, currentUrl, currentProfile]) => {
  url.value = currentUrl ?? "";
  profile.value = currentProfile ?? "";
});
watch(selected, (workspace) => {
  if (!workspace) return;
  vaultPath.value = workspace.vault;
  feedTitle.value = workspace.feed.title;
  feedDescription.value = workspace.feed.description;
  feedLanguage.value = workspace.feed.language;
  feedTags.value = workspace.feed.tags.join(", ");
  ctaLabel.value = workspace.feed.cta.label;
  ctaUrl.value = workspace.feed.cta.url;
  apiKey.value = "";
}, { immediate: true });
watch(creatableWorkspaces, (names) => {
  if (!names.includes(newName.value as (typeof names)[number])) newName.value = names[0] ?? "";
}, { immediate: true });
watch(() => props.developerMode, () => {
  if (selectedName.value && !selected.value) {
    selectedName.value = visibleWorkspaces.value[0]?.name ?? "";
  }
});
watch(() => selected.value?.has_key, (hasKey) => {
  if (hasKey) {
    key.value = "";
    showKey.value = false;
  }
});

async function request<T>(path = "", body?: Record<string, unknown>): Promise<T> {
  const response = await fetch(workspaceApi + path, body === undefined ? undefined : {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!response.ok) throw new Error((await response.text()).slice(0, 400));
  return response.json();
}

async function refresh() {
  loading.value = true;
  error.value = "";
  try {
    const [report, result] = await Promise.allSettled([
      fetchUiHubCards(true),
      request<{ workspaces: SocialWorkspace[] }>(),
    ]);
    if (report.status === "fulfilled") {
      legacyUrl.value = report.value.cards.find((card) => card.id === "udos-social")?.target ?? "";
    }
    if (result.status === "rejected") throw result.reason;
    workspaces.value = result.value.workspaces;
    if (!selected.value) selectedName.value = legacyUrl.value ? "" : visibleWorkspaces.value[0]?.name ?? "";
    if (!legacyUrl.value && !visibleWorkspaces.value.length) showCreate.value = true;
  } catch (failure) {
    error.value = failure instanceof Error ? failure.message : "Could not load Socials Spaces.";
  } finally {
    loading.value = false;
  }
}

async function execute(message: string, work: () => Promise<void>, success: string) {
  if (busy.value) return;
  busy.value = true;
  error.value = "";
  notice.value = message;
  try {
    await work();
    notice.value = success;
  } catch (failure) {
    notice.value = "";
    error.value = failure instanceof Error ? failure.message : "The Space operation failed.";
  } finally {
    busy.value = false;
  }
}

async function create() {
  await execute("Creating Space…", async () => {
    const workspace = await request<SocialWorkspace>("", { name: newName.value, account_id: accountId.value });
    workspaces.value = [...workspaces.value, workspace].sort((a, b) => a.name.localeCompare(b.name));
    selectedName.value = workspace.name;
    showCreate.value = false;
    newName.value = "";
    accountId.value = "";
  }, "Space created.");
}

const messages = {
  settings: ["Saving connection…", "Connection saved."],
  validate: ["Validating configuration…", "Configuration validated."],
  deploy: ["Deploying to Cloudflare…", "Deployment completed. Apply database migrations and push secrets for a new instance."],
  migrate: ["Applying database migrations…", "Database migrations completed."],
  "save-key": ["Saving encryption key…", "Encryption key saved."],
  "push-secrets": ["Pushing Space secrets…", "Space secrets pushed."],
  "save-api-key": ["Saving CogSend API key…", "CogSend API key saved."],
  "feed-settings": ["Saving feed defaults…", "Publication feed defaults saved."],
  "vault-settings": ["Saving vault path…", "Space vault saved."],
} as const;

async function run(action: keyof typeof messages, body: Record<string, unknown> = {}) {
  const name = selected.value?.name;
  if (!name) return;
  const [pending, success] = messages[action];
  await execute(pending, async () => {
    const workspace = await request<SocialWorkspace>(`/${name}/${action}`, body);
    workspaces.value = workspaces.value.map((row) => row.name === name ? workspace : row);
  }, success);
}

function deploy() {
  if (selected.value && window.confirm(`Deploy ${selected.value.worker} to Cloudflare account ${selected.value.account_id}?`)) {
    void run("deploy");
  }
}

function generateKey() {
  key.value = Array.from(crypto.getRandomValues(new Uint8Array(32)), (byte) => byte.toString(16).padStart(2, "0")).join("");
  showKey.value = true;
}

function saveKey() {
  return run("save-key", { key: key.value });
}

function saveApiKey() {
  return run("save-api-key", { api_key: apiKey.value }).then(() => {
    apiKey.value = "";
  });
}

const removeConfirmed = computed(() => {
  const name = selected.value?.name;
  return Boolean(name) && [name, spaceDisplayName(name)].includes(removeConfirm.value);
});

async function removeWorkspace() {
  const name = selected.value?.name;
  if (!name || !removeConfirmed.value) return;
  await execute("Removing Space…", async () => {
    await request<{ removed: string }>(`/${name}/remove`, { confirm: name });
    workspaces.value = workspaces.value.filter((row) => row.name !== name);
    selectedName.value = visibleWorkspaces.value[0]?.name ?? "";
    removeConfirm.value = "";
  }, "Space removed. Its vault and Cloudflare resources were kept.");
}

onMounted(refresh);
</script>

<style scoped>
.social-connect, .social-panel, .social-key-form, .social-field {
  display: grid;
  gap: var(--usx-space-3, 0.75rem);
}
.social-connect { max-width: 54rem; }
.social-connect h2, .social-connect h3, .social-connect p { margin: 0; }
.social-panel {
  padding: var(--usx-space-4, 1rem);
  border: 1px solid var(--usx-color-border);
  border-radius: var(--usx-radius-md, 0.5rem);
}
.social-actions { display: flex; flex-wrap: wrap; gap: var(--usx-space-2, 0.5rem); }
.social-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: var(--usx-space-3, 0.75rem); }
.social-setup-launchers { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: var(--usx-space-3, 0.75rem); }
.social-setup-card { grid-template-columns: auto 1fr; align-items: start; }
.social-setup-card > .u-icon { font-size: var(--usx-font-size-2xl); color: var(--usx-color-primary); }
.social-setup-card .usx-btn { grid-column: 2; justify-self: start; }
.social-setup-card p { color: var(--usx-color-on-surface-muted); }
.social-advanced > summary { cursor: pointer; font-weight: var(--usx-font-weight-semibold); }
.social-advanced > :not(summary) { margin-top: var(--usx-space-3, 0.75rem); }
.social-field textarea {
  min-width: 0;
  color: var(--usx-color-text);
  background: var(--usx-color-surface);
  border: 1px solid var(--usx-color-border);
  border-radius: var(--usx-radius-sm, 0.25rem);
  padding: var(--usx-space-2, 0.5rem);
  resize: vertical;
}
.social-actions > :is(.social-picker, .usx-btn) {
  box-sizing: border-box;
  min-height: 2.75rem;
  max-width: 100%;
  margin: 0;
}
@media (max-width: 600px) {
  .social-setup-launchers { grid-template-columns: 1fr; }
  .social-actions {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
  .social-actions > :is(.social-picker, .usx-btn--primary) { grid-column: 1 / -1; }
}
@media (max-width: 480px) {
  .social-actions { grid-template-columns: minmax(0, 1fr); }
  .social-grid { grid-template-columns: 1fr; }
}
.social-field { gap: var(--usx-space-1, 0.25rem); }
.social-field :is(input, select) {
  min-width: 0;
  min-height: 2.25rem;
  color: var(--usx-color-text);
  background: var(--usx-color-surface);
  border: 1px solid var(--usx-color-border);
  border-radius: var(--usx-radius-sm, 0.25rem);
  padding-inline: var(--usx-space-2, 0.5rem);
}
.social-picker { position: relative; min-width: 0; }
.social-picker select {
  appearance: none;
  width: 100%;
  min-height: 2.75rem;
  margin: 0;
  padding-inline-end: 2.25rem;
}
.social-picker select:focus {
  outline: none;
  box-shadow: none;
}
.social-picker select:focus-visible {
  outline: 2px solid var(--usx-color-primary);
  outline-offset: 2px;
}
.social-picker-chevron {
  position: absolute;
  inset-inline-end: 0.625rem;
  top: 50%;
  transform: translateY(-50%);
  pointer-events: none;
}
.social-details { display: grid; grid-template-columns: auto 1fr; gap: 0.25rem 1rem; margin: 0; }
.social-details dd { margin: 0; overflow-wrap: anywhere; }
.social-error { color: var(--usx-color-danger); }
</style>
