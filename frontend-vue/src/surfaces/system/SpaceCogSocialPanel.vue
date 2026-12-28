<template>
  <section class="space-cogsocial" aria-labelledby="space-cogsocial-heading">
    <div class="space-cogsocial__intro">
      <h3 id="space-cogsocial-heading">CogSocial spaces</h3>
      <p>
        Social spaces owned by Feedmachine on everland. Drafts only —
        nothing here schedules, publishes or deploys. Secrets are
        presence-only via the Snackbar Secret Store; values never show.
        Feed and media vaults are canonical on everland; Macs reach
        them over the tailnet API, never a duplicated copy.
      </p>
    </div>

    <p v-if="loading" role="status">Loading CogSocial spaces…</p>
    <p v-else-if="error" role="alert" class="space-cogsocial__error">{{ error }}</p>

    <template v-else-if="status">
      <p v-if="!status.applicable" role="status">{{ status.reason }}</p>
      <p v-else role="status">
        CogSocial {{ status.installed ? "installed" : "not installed" }} on
        everland. {{ status.spaces.length }} social spaces registered.
      </p>

      <div class="space-cogsocial__roster">
        <article
          v-for="space in status.spaces"
          :key="space.id"
          class="space-cogsocial__card"
        >
          <div class="space-cogsocial__copy">
            <strong>{{ space.display_name }}</strong>
            <span>{{ space.id }} · {{ space.timezone || "Australia/Melbourne" }} · drafts only</span>
          </div>
          <dl class="space-cogsocial__secrets">
            <dt>Cloudflare</dt>
            <dd>{{ space.cloudflare?.worker_url || "pending — own account/zone/worker" }}</dd>
            <template v-if="space.cloudflare?.profile">
              <dt>Profile</dt><dd>{{ space.cloudflare.profile }}</dd>
            </template>
            <dt>Feed</dt>
            <dd>{{ space.feed?.title || space.display_name }} ({{ space.feed?.format || "json" }})</dd>
            <dt>Media</dt>
            <dd>{{ space.media?.library_path || "everland vault" }}</dd>
            <dt>Handles</dt>
            <dd>{{ handleText(space) }}</dd>
            <template v-for="(present, kind) in space.secrets" :key="kind">
              <dt>{{ kind }}</dt>
              <dd>{{ present === null ? "unknown" : present ? "present" : "missing" }}</dd>
            </template>
          </dl>
          <ul v-if="space.pending.length" class="space-cogsocial__pending">
            <li v-for="item in space.pending" :key="item">{{ item }}</li>
          </ul>
          <p v-else class="space-cogsocial__ready">Ready for drafts.</p>
        </article>
      </div>

      <div class="space-cogsocial__actions">
        <button type="button" class="usx-btn" @click="showCreate = !showCreate">
          <UIcon name="add" /> Add a social space
        </button>
        <RouterLink class="usx-btn" to="/feeds?section=social">
          <UIcon name="share" /> Open Feedmachine Social
        </RouterLink>
        <a v-if="status.hosted_url" class="usx-btn" :href="status.hosted_url" target="_blank" rel="noreferrer">
          <UIcon name="share" /> Open everland
        </a>
        <button type="button" class="usx-btn" :disabled="loading" @click="refresh">
          <UIcon name="refresh" /> Re-check
        </button>
      </div>

      <section v-if="showCreate" class="space-cogsocial__story" aria-label="Setup Steps">
        <h4>Setup Steps ({{ step + 1 }} of {{ STEPS.length }}): {{ STEPS[step] }}</h4>
        <div class="space-cogsocial__slide">
          <template v-if="step === 0">
            <label>Display name
              <input v-model="form.display_name" class="usx-input" placeholder="Grindr Musical" />
            </label>
            <label>Slug
              <input v-model="form.slug" class="usx-input" placeholder="grindr-musical" />
            </label>
            <label>Timezone
              <input v-model="form.timezone" class="usx-input" placeholder="Australia/Melbourne" />
            </label>
          </template>
          <template v-else-if="step === 1">
            <label>Channels (comma separated)
              <input v-model="form.channels" class="usx-input" placeholder="ig, threads, x, linkedin, mastodon, bluesky" />
            </label>
            <label>Instagram handle
              <input v-model="form.handle_ig" class="usx-input" placeholder="@grindrparody" />
            </label>
            <p>Leave a handle blank to mark it pending; confirm it later.</p>
          </template>
          <template v-else-if="step === 2">
            <label>Cloudflare account label
              <input v-model="form.cf_account_label" class="usx-input" placeholder="own account label" />
            </label>
            <label>Wrangler profile
              <input v-model="form.cf_profile" class="usx-input" placeholder="profile name" />
            </label>
            <label>Worker name
              <input v-model="form.cf_worker_name" class="usx-input" placeholder="usocial" />
            </label>
            <label>Worker URL (blank until deployed)
              <input v-model="form.cf_worker_url" class="usx-input" placeholder="https://usocial.example.workers.dev" />
            </label>
            <label>Zone
              <input v-model="form.cf_zone" class="usx-input" placeholder="example.com" />
            </label>
            <label>Tunnel name
              <input v-model="form.cf_tunnel_name" class="usx-input" placeholder="optional" />
            </label>
            <p>No deploy runs from this story. Pending Cloudflare is a valid state.</p>
          </template>
          <template v-else>
            <label>Feed title
              <input v-model="form.feed_title" class="usx-input" placeholder="Same as display name" />
            </label>
            <label>Feed format
              <select v-model="form.feed_format" class="usx-input">
                <option value="json">JSON Feed</option>
                <option value="rss">RSS</option>
              </select>
            </label>
            <label>Media library path on everland (blank = default vault)
              <input v-model="form.media_path" class="usx-input" placeholder="~/Documents/Shared/<slug>-social" />
            </label>
            <label>Cloudflare API token (optional, Snackbar only)
              <input v-model="form.secret_cf_token" class="usx-input" type="password" autocomplete="off" />
            </label>
            <label>App encryption key (optional, Snackbar only)
              <input v-model="form.secret_encryption_key" class="usx-input" type="password" autocomplete="off" />
            </label>
            <label>CogSend API key (optional, Snackbar only)
              <input v-model="form.secret_cogsend_key" class="usx-input" type="password" autocomplete="off" />
            </label>
            <p>
              Secret values go straight to the Snackbar Secret Store under
              snackbar/feedmachine/{{ form.slug || "<slug>" }}/* and are never shown again.
            </p>
          </template>
        </div>
        <p v-if="createError" role="alert" class="space-cogsocial__error">{{ createError }}</p>
        <div v-if="created" class="space-cogsocial__copy" role="status">
          <strong>{{ created.display_name }} created (drafts only).</strong>
          <ul class="space-cogsocial__pending">
            <li v-for="item in created.pending" :key="item">{{ item }}</li>
          </ul>
          <ol class="space-cogsocial__pending">
            <li v-for="item in created.setup_steps" :key="item">{{ item }}</li>
          </ol>
        </div>
        <div class="space-cogsocial__actions">
          <button type="button" class="usx-btn" :disabled="step === 0" @click="step -= 1">Back</button>
          <button v-if="step < STEPS.length - 1" type="button" class="usx-btn" @click="step += 1">Next</button>
          <button v-else type="button" class="usx-btn" :disabled="creating" @click="createSpace">
            {{ creating ? "Creating…" : "Create space" }}
          </button>
        </div>
      </section>
    </template>
  </section>
</template>

<script setup lang="ts">
/**
 * Space > CogSocial config tab. Social spaces (fredporter,
 * fitzroysttheatre, grindr-musical, baby-shark) are Feedmachine-owned
 * on everland, drafts-only; wizard/dev is not a social space. The
 * Add-a-space Setup Story writes registry + vault on everland (Macs
 * proxy over tailnet) and routes secret values to Snackbar only.
 */
import { onMounted, reactive, ref } from "vue";
import { UCORE_BASE } from "../../api/base";
import { createSocialSpace, type SocialWorkspace } from "../../api/social";
import UIcon from "../../skills/atoms/UIcon.vue";

withDefaults(defineProps<{ developerMode?: boolean }>(), {
  developerMode: false,
});

interface CogSocialSpace {
  id: string;
  display_name: string;
  timezone?: string;
  handles?: Record<string, string>;
  cloudflare?: Record<string, string>;
  feed?: Record<string, string>;
  media?: Record<string, string>;
  secrets: Record<string, boolean | null>;
  pending: string[];
}
interface CogSocialStatus {
  applicable: boolean;
  hosted_on: string;
  hosted_url?: string;
  reason: string | null;
  installed: boolean;
  drafts_only: boolean;
  spaces: CogSocialSpace[];
}

const STEPS = ["Space", "Channels and handles", "Cloudflare", "Feed, media and secrets"];
const loading = ref(true);
const error = ref("");
const status = ref<CogSocialStatus | null>(null);
const showCreate = ref(false);
const step = ref(0);
const creating = ref(false);
const createError = ref("");
const created = ref<SocialWorkspace | null>(null);
const form = reactive({
  display_name: "", slug: "", timezone: "Australia/Melbourne",
  channels: "ig, threads, x, linkedin, mastodon, bluesky", handle_ig: "",
  cf_account_label: "", cf_profile: "", cf_worker_name: "usocial",
  cf_worker_url: "", cf_zone: "", cf_tunnel_name: "",
  feed_title: "", feed_format: "json", media_path: "",
  secret_cf_token: "", secret_encryption_key: "", secret_cogsend_key: "",
});

function handleText(space: CogSocialSpace): string {
  const handles = Object.entries(space.handles ?? {})
    .filter(([, handle]) => handle)
    .map(([channel, handle]) => `${channel} ${handle}`);
  return handles.length ? handles.join(", ") : "pending";
}

async function refresh() {
  loading.value = true;
  error.value = "";
  try {
    const response = await fetch(`${UCORE_BASE}/api/system/space/cogsocial`);
    if (!response.ok) throw new Error(`CogSocial status failed (${response.status}).`);
    status.value = await response.json();
  } catch (failure) {
    error.value = failure instanceof Error ? failure.message : "Could not load CogSocial status.";
  } finally {
    loading.value = false;
  }
}

async function createSpace() {
  creating.value = true;
  createError.value = "";
  created.value = null;
  try {
    created.value = await createSocialSpace({
      slug: form.slug.trim(),
      display_name: form.display_name.trim(),
      timezone: form.timezone.trim(),
      channels: form.channels.split(",").map((c) => c.trim()).filter(Boolean),
      handles: form.handle_ig.trim() ? { ig: form.handle_ig.trim() } : {},
      social_accounts: [{ channel: "ig", handle: form.handle_ig.trim() }],
      cloudflare: {
        account_label: form.cf_account_label.trim(),
        profile: form.cf_profile.trim(),
        worker_name: form.cf_worker_name.trim() || "usocial",
        worker_url: form.cf_worker_url.trim(),
        zone: form.cf_zone.trim(),
        tunnel_name: form.cf_tunnel_name.trim(),
      },
      feed: {
        title: form.feed_title.trim() || form.display_name.trim(),
        format: form.feed_format,
      },
      media: { library_path: form.media_path.trim() },
      secrets: {
        cloudflare_api_token: form.secret_cf_token,
        encryption_key: form.secret_encryption_key,
        cogsend_api_key: form.secret_cogsend_key,
      },
    });
    form.secret_cf_token = "";
    form.secret_encryption_key = "";
    form.secret_cogsend_key = "";
    await refresh();
  } catch (failure) {
    createError.value = failure instanceof Error ? failure.message : "Could not create the space.";
  } finally {
    creating.value = false;
  }
}

onMounted(refresh);
</script>

<style scoped>
.space-cogsocial {
  display: grid;
  gap: var(--usx-spacing-md);
  min-width: 0;
}
.space-cogsocial__intro {
  display: grid;
  gap: var(--usx-spacing-xs);
  min-width: 0;
}
.space-cogsocial h3,
.space-cogsocial h4,
.space-cogsocial p {
  margin: 0;
}
.space-cogsocial__intro p,
.space-cogsocial__copy span,
.space-cogsocial__slide p,
.space-cogsocial__ready {
  color: var(--usx-color-on-surface-muted);
  font-size: var(--usx-font-size-sm);
}
.space-cogsocial__error {
  color: var(--usx-color-danger);
}
.space-cogsocial__roster {
  display: grid;
  gap: var(--usx-spacing-sm);
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 16rem), 1fr));
  min-width: 0;
}
.space-cogsocial__card,
.space-cogsocial__story {
  display: grid;
  gap: var(--usx-spacing-sm);
  min-width: 0;
  padding: var(--usx-card-padding);
  border: var(--usx-border-width) solid var(--usx-color-border);
  border-radius: var(--usx-radius-md);
  background: var(--usx-color-surface-variant);
}
.space-cogsocial__copy {
  display: grid;
  gap: var(--usx-spacing-xs);
  min-width: 0;
}
.space-cogsocial__secrets {
  display: grid;
  grid-template-columns: auto 1fr;
  gap: var(--usx-spacing-xs) var(--usx-spacing-md);
  margin: 0;
  font-size: var(--usx-font-size-sm);
  overflow-wrap: anywhere;
}
.space-cogsocial__secrets dd {
  margin: 0;
}
.space-cogsocial__pending {
  display: grid;
  gap: var(--usx-spacing-xs);
  margin: 0;
  padding-inline-start: var(--usx-spacing-md);
  font-size: var(--usx-font-size-sm);
}
.space-cogsocial__actions {
  display: flex;
  flex-wrap: wrap;
  gap: var(--usx-spacing-sm);
}
.space-cogsocial__slide {
  display: grid;
  gap: var(--usx-spacing-sm);
  max-height: 24rem;
  overflow-y: auto;
  min-width: 0;
}
.space-cogsocial__slide label {
  display: grid;
  gap: var(--usx-spacing-xs);
  font-size: var(--usx-font-size-sm);
}
</style>
