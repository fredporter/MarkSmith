<template>
  <section class="space-cogsocial" aria-labelledby="space-cogsocial-heading">
    <div class="space-cogsocial__intro">
      <h3 id="space-cogsocial-heading">CogSocial spaces</h3>
      <p>
        Social spaces owned by FeedMaster on everland. Push-only:
        nothing is pulled in from social; a space feed is only what
        was pushed out from here via CogSend. Drafts only, unscheduled
        — nothing here schedules, publishes or deploys without Fred.
        Integrations are snacks attached per space. Secrets are
        presence-only via the SnackMachine Secret Store; values never show.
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
            <dd :title="space.cloudflare?.worker_url || undefined"><template v-for="(part, i) in softBreaks(space.cloudflare?.worker_url || 'pending — own account/zone/worker')" :key="i">{{ part }}<wbr /></template></dd>
            <template v-if="space.cloudflare?.profile">
              <dt>Profile</dt><dd>{{ space.cloudflare.profile }}</dd>
            </template>
            <dt>Feed</dt>
            <dd>{{ space.feed?.title || space.display_name }} ({{ space.feed?.format || "json" }})</dd>
            <dt>Media</dt>
            <dd :title="space.media?.library_path || undefined"><template v-for="(part, i) in softBreaks(space.media?.library_path || 'everland vault')" :key="i">{{ part }}<wbr /></template></dd>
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
          <button type="button" class="usx-btn" @click="loadSnacks(space.id)">
            Snacks and data
          </button>
          <div v-if="snackSpace === space.id" class="space-cogsocial__copy">
            <p v-if="snackError" role="alert">{{ snackError }}</p>
            <template v-for="snack in snacks" :key="snack.snack">
              <label>
                <input type="checkbox" :checked="snack.enabled"
                  @change="toggleSnack(snack, $event)" />
                {{ snack.title }} ({{ snack.snack }} v{{ snack.version }})
                — {{ snack.health || "unknown" }}
                {{ snack.schedule ? `· daily ${snack.schedule.time || ""}` : "" }}
              </label>
              <span>{{ snack.outputs.join(", ") }}
                {{ snack.boundary ? `· ${snack.boundary}` : "" }}</span>
              <button type="button" class="usx-btn" :disabled="!snack.enabled"
                @click="runSnackNow(snack)">Run now</button>
            </template>
            <p v-if="snackResult" role="status">{{ snackResult }}</p>
          </div>
        </article>
      </div>

      <div class="space-cogsocial__actions">
        <button type="button" class="usx-btn" @click="showCreate = !showCreate">
          <UIcon name="add" /> Add a social space
        </button>
        <RouterLink class="usx-btn" to="/feeds?section=social">
          <UIcon name="share" /> Open FeedMaster Social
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
            <p>One Cloudflare account per space. Create a scoped account
              API token from the template (Workers Scripts, D1 and R2
              Edit; Account Settings Read; set an expiry), pick the
              account, then paste the token — SnackMachine only, verified
              after create. Never wrangler login.</p>
            <a class="usx-btn" :href="cloudflareTemplateUrl" target="_blank" rel="noreferrer">
              Create Cloudflare token (template)
            </a>
            <label>Cloudflare account label
              <input v-model="form.cf_account_label" class="usx-input" placeholder="own account label" />
            </label>
            <label>Cloudflare account ID (32 chars, for provision)
              <input v-model="form.cf_account_id" class="usx-input" autocomplete="off" />
            </label>
            <label>Cloudflare API token (SnackMachine only)
              <input v-model="form.secret_cf_token" class="usx-input" type="password" autocomplete="off" />
            </label>
            <label>Zone
              <input v-model="form.cf_zone" class="usx-input" placeholder="example.com" />
            </label>
          </template>
          <template v-else-if="step === 3">
            <label>Worker name (registry wins)
              <input v-model="form.cf_worker_name" class="usx-input" placeholder="usocial" />
            </label>
            <label>Worker URL (blank until deployed)
              <input v-model="form.cf_worker_url" class="usx-input" placeholder="https://usocial.example.workers.dev" />
            </label>
            <label>Wrangler profile (optional fallback)
              <input v-model="form.cf_profile" class="usx-input" placeholder="profile name" />
            </label>
            <p>Provision plan: D1 {{ form.cf_worker_name || "usocial" }}-db,
              R2 {{ form.cf_worker_name || "usocial" }}-media, pinned
              CogSend Worker with cron. Dry-run after create; deploy
              runs on everland only, on Fred's tap — the Mac proxy
              blocks deploy/schedule (403).</p>
          </template>
          <template v-else-if="step === 4">
            <p>One Meta app per space; Facebook, Instagram and Threads
              are separate connections with separate credential pairs.
              LinkedIn needs its own app (plus Community Management
              app for Pages); X is direct OAuth with pay-per-use
              credits. Enter each redirect URI in that platform app,
              paste credentials in CogSend Accounts (browser session
              only), then Connect. TikTok is manual — no CogSend
              TikTok; Zernio is only an optional fallback sidecar.</p>
            <ul class="space-cogsocial__pending">
              <li v-for="platform in PLATFORMS" :key="platform.id">
                {{ platform.label }}: {{ redirectUri(platform.id) }}
              </li>
            </ul>
            <label>Agent prompt (copy)
              <textarea class="usx-input" readonly :value="agentPrompt" rows="3" />
            </label>
          </template>
          <template v-else-if="step === 5">
            <label>App encryption key (blank = generate, SnackMachine only)
              <input v-model="form.secret_encryption_key" class="usx-input" type="password" autocomplete="off" />
            </label>
            <label>CogSend API key (after deploy: Settings, API and MCP)
              <input v-model="form.secret_cogsend_key" class="usx-input" type="password" autocomplete="off" />
            </label>
            <p>Secret values go straight to SnackMachine under
              snackbar/feedmachine/{{ form.slug || "<slug>" }}/* and are
              never shown again. The API key cannot connect accounts.</p>
          </template>
          <template v-else-if="step === 6">
            <label>Feed title
              <input v-model="form.feed_title" class="usx-input" placeholder="Same as display name" />
            </label>
            <label>Media library path on everland (blank = default vault)
              <input v-model="form.media_path" class="usx-input" placeholder="~/Documents/Shared/<slug>-social" />
            </label>
            <label>
              <input v-model="form.feed_publish" type="checkbox" />
              Publish to feed (RSS + JSON; pushed-from-here items only,
              drafts excluded, carousel order preserved, max 12)
            </label>
            <p>Feed URL after deploy:
              {{ (form.cf_worker_url || "https://usocial.<account>.workers.dev") }}/feed.json
              and /feed.rss. Preview in the created-space panel.
              Media slots govern the feed library: posts reference
              slot:&lt;id&gt;, reallocation updates historical feed
              rendering and overwrites the stable R2 key.</p>
          </template>
          <template v-else>
            <p>Snacks attach to this space (configure/schedule later in
              Snacks and data): CogSend social, Meta Ads spend,
              Flicket sales, Gmail sales reports, WordPress monitor,
              feed publisher. Pulls write results to the Binder.</p>
            <label>Meta ad account ID
              <input v-model="form.meta_ad_account_id" class="usx-input" autocomplete="off" />
            </label>
            <label>Binder slug
              <input v-model="form.binder" class="usx-input" placeholder="fst" />
            </label>
            <label>Gmail sales label
              <input v-model="form.gmail_label" class="usx-input" placeholder="Sales/<slug>" />
            </label>
            <label>WordPress site (wp-operations, manual-only)
              <input v-model="form.wordpress_site" class="usx-input" />
            </label>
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
          <div class="space-cogsocial__actions">
            <button type="button" class="usx-btn" @click="wizardAction('cloudflare-verify')">
              Verify Cloudflare token
            </button>
            <button type="button" class="usx-btn" @click="wizardAction('provision-dry-run')">
              Provision dry-run
            </button>
            <a v-if="created.wizard?.accounts_url" class="usx-btn"
              :href="created.wizard.accounts_url" target="_blank" rel="noreferrer">
              CogSend Accounts
            </a>
            <button type="button" class="usx-btn" @click="previewFeed">
              Preview feed
            </button>
          </div>
          <p v-if="wizardResult" role="status">{{ wizardResult }}</p>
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
 * fitzroysttheatre, grindr-musical, baby-shark) are FeedMaster-owned
 * on everland, drafts-only; wizard/dev is not a social space. The
 * Add-a-space Setup Story writes registry + vault on everland (Macs
 * proxy over tailnet) and routes secret values to SnackMachine only.
 */
import { computed, onMounted, reactive, ref } from "vue";
import { UCORE_BASE } from "../../api/base";
import {
  configureSnack, createSocialSpace, getSpaceSnacks, runSnack,
  socialAction, type SnackAttachment, type SocialWorkspace,
} from "../../api/social";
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

const STEPS = ["Space", "Channels and handles", "Cloudflare connect",
  "Provision", "Social connect", "API key", "Feed and media slots",
  "Snacks and data"];
const PLATFORMS = [
  { id: "facebook", label: "Facebook Page (Meta app)" },
  { id: "instagram", label: "Instagram (Meta app, IG credentials)" },
  { id: "threads", label: "Threads (Meta app, Threads credentials)" },
  { id: "linkedin", label: "LinkedIn" },
  { id: "x", label: "X (OAuth PKCE, credits)" },
];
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
  cf_worker_url: "", cf_zone: "", cf_tunnel_name: "", cf_account_id: "",
  feed_title: "", feed_format: "json", media_path: "", feed_publish: false,
  meta_ad_account_id: "", binder: "", gmail_label: "", wordpress_site: "",
  secret_cf_token: "", secret_encryption_key: "", secret_cogsend_key: "",
});

const snackSpace = ref("");
const snacks = ref<SnackAttachment[]>([]);
const snackError = ref("");
const snackResult = ref("");
const wizardResult = ref("");
const cloudflareTemplateUrl = computed(() => {
  const perms = [
    { key: "workers_scripts", type: "edit" }, { key: "d1", type: "edit" },
    { key: "workers_r2", type: "edit" },
    { key: "account_settings", type: "read" },
  ];
  const query = new URLSearchParams({
    to: "/:account/api-tokens",
    permissionGroupKeys: JSON.stringify(perms),
    name: `FeedMaster ${form.slug || "space"} deploy`,
  });
  return `https://dash.cloudflare.com/?${query}`;
});
const agentPrompt = computed(() =>
  `Set up CogSend space ${form.slug || "<slug>"}: follow ` +
  "docs/COGSEND-SETUP.md, push-only, drafts only unscheduled, no " +
  "deploy without Fred tap, secrets only in SnackMachine (presence only).");
/* Split after /, ., - and _ so long URLs/paths wrap at those
   joins first instead of mid-word (workers.de/v). */
function softBreaks(value: string): string[] {
  return value.split(/(?<=[/.\-_])/).filter(Boolean);
}
function redirectUri(platform: string): string {
  const base = form.cf_worker_url.trim()
    || "https://usocial.<account>.workers.dev";
  return `${base}/api/connections/${platform}/callback`;
}
async function loadSnacks(slug: string) {
  snackSpace.value = slug; snackError.value = ""; snackResult.value = "";
  try { snacks.value = await getSpaceSnacks(slug); }
  catch (failure) {
    snackError.value = failure instanceof Error ? failure.message : "Snacks failed.";
  }
}
async function toggleSnack(snack: SnackAttachment, event: Event) {
  const enabled = (event.target as HTMLInputElement).checked;
  await configureSnack(snackSpace.value, snack.snack, { enabled });
  await loadSnacks(snackSpace.value);
}
async function runSnackNow(snack: SnackAttachment) {
  const result = await runSnack(snackSpace.value, snack.snack);
  snackResult.value = `${snack.title}: ${result.status}` +
    (result.binder_path ? ` — Binder: ${result.binder_path}` : "");
  await loadSnacks(snackSpace.value);
}
async function wizardAction(action: string) {
  if (!created.value) return;
  const result = await socialAction<Record<string, unknown>>(
    created.value.name, action, {});
  wizardResult.value = JSON.stringify(result).slice(0, 600);
}
async function previewFeed() {
  if (!created.value) return;
  const response = await fetch(
    `${UCORE_BASE}/api/feedmachine/social/workspaces/` +
    `${encodeURIComponent(created.value.name)}/feed/preview`);
  const payload = await response.json();
  wizardResult.value = `Feed preview: ${payload.item_count} pushed item(s), ` +
    `publish ${payload.publish_enabled ? "on" : "off"}. ${payload.excluded}`;
}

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
        publish_enabled: form.feed_publish,
      },
      integrations: {
        meta_ad_account_id: form.meta_ad_account_id.trim(),
        binder: form.binder.trim(),
        gmail_label: form.gmail_label.trim(),
        wordpress_site: form.wordpress_site.trim(),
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
/* Two columns (Fred, 2026-12-28), collapsing to one when narrow;
   URLs soft-break at slashes so cards stay readable at half width. */
.space-cogsocial__roster {
  display: grid;
  gap: var(--usx-spacing-sm);
  grid-template-columns: repeat(2, minmax(0, 1fr));
  min-width: 0;
}
@media (max-width: 48rem) {
  .space-cogsocial__roster {
    grid-template-columns: minmax(0, 1fr);
  }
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
/* Stacked label/value: the old auto+1fr grid let long labels
   (app-encryption-key) squeeze values into a ~6-char column, so
   worker URLs and vault paths wrapped mid-token. Full-width values
   wrap at natural breaks; break-word only as overflow backstop. */
.space-cogsocial__secrets {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: var(--usx-spacing-xs);
  margin: 0;
  min-width: 0;
  font-size: var(--usx-font-size-sm);
}
.space-cogsocial__secrets dt {
  color: var(--usx-color-on-surface-muted);
  overflow-wrap: break-word;
}
.space-cogsocial__secrets dd {
  margin: 0 0 var(--usx-spacing-xs);
  min-width: 0;
  overflow-wrap: break-word;
}
.space-cogsocial__copy strong,
.space-cogsocial__copy span,
.space-cogsocial__pending li,
.space-cogsocial__slide p {
  min-width: 0;
  overflow-wrap: break-word;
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
