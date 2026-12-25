<template>
  <section class="social-dashboard" aria-labelledby="social-dashboard-title">
    <header class="social-dashboard__header">
      <div>
        <h1 id="social-dashboard-title">Social</h1>
        <p>Publish from one Space, with media and content-engine metadata kept together.</p>
      </div>
      <RouterLink class="usx-btn" to="/system?tab=space">
        <UIcon name="settings" aria-hidden="true" /> Space settings
      </RouterLink>
    </header>

    <aside v-if="selected && setupRemaining" class="social-dashboard__setup-story" aria-label="uSocial setup">
      <div><strong>uSocial Setup Story</strong><span>{{ setupRemaining }} required {{ setupRemaining === 1 ? "step" : "steps" }} remaining for {{ selected.name }}.</span></div>
      <RouterLink class="usx-btn usx-btn--primary"
        :to="`/social/setup?story=${selected.has_api_key ? 'workspace' : 'media'}&workspace=${encodeURIComponent(selected.name)}`">
        <UIcon name="auto_stories" /> Continue setup
      </RouterLink>
    </aside>

    <div class="social-dashboard__toolbar">
      <label class="social-dashboard__workspace">
        <span>Space</span>
        <USelectChevron>
          <select v-model="selectedName" :disabled="busy || loading">
            <option v-for="workspace in workspaces" :key="workspace.name" :value="workspace.name">
              {{ spaceDisplayName(workspace.name) }}
            </option>
          </select>
        </USelectChevron>
      </label>
      <a v-if="selected?.url" class="usx-btn usx-btn--primary" :href="selected.url"
        target="_blank" rel="noopener noreferrer">
        <UIcon name="open_in_new" aria-hidden="true" /> Open uSocial
      </a>
      <button class="usx-btn" type="button" :disabled="busy || loading" @click="refresh">
        <UIcon name="refresh" aria-hidden="true" /> Refresh
      </button>
      <a v-if="selected" class="usx-btn" :href="`${apiBase}${selected.feed_url}`" download>
        <UIcon name="rss_feed" aria-hidden="true" /> JSON Feed
      </a>
    </div>

    <p v-if="loading" class="social-dashboard__notice" role="status">Loading Space…</p>
    <p v-if="error" class="social-dashboard__error" role="alert">{{ error }}</p>
    <p v-if="notice" class="social-dashboard__notice" role="status">{{ notice }}</p>
    <p v-if="warning" class="social-dashboard__warning" role="status">{{ warning }}</p>

    <section v-if="selected" class="social-dashboard__summary" aria-label="Space summary">
      <div><strong>{{ feedSettings?.title }}</strong><span>{{ feedSettings?.description || "Add a feed description in Space settings." }}</span></div>
      <div><strong>{{ media.length }}</strong><span>media items</span></div>
      <div><strong>{{ feedItems.length }}</strong><span>feed items</span></div>
      <div><strong>{{ unsyncedLocalCount }}</strong><span>local files to sync</span></div>
    </section>

    <div v-if="selected" class="social-dashboard__section-tabs" role="tablist" aria-label="Social content">
      <button class="usx-btn" :class="{ 'social-dashboard__section-tab--active': section === 'media' }"
        type="button" role="tab" :aria-selected="section === 'media'" @click="section = 'media'">
        <UIcon name="perm_media" /> Media library
      </button>
      <button class="usx-btn" :class="{ 'social-dashboard__section-tab--active': section === 'feed' }"
        type="button" role="tab" :aria-selected="section === 'feed'" @click="section = 'feed'">
        <UIcon name="rss_feed" /> Publication feed
      </button>
      <button class="usx-btn" :class="{ 'social-dashboard__section-tab--active': section === 'slots' }"
        type="button" role="tab" :aria-selected="section === 'slots'" @click="section = 'slots'">
        <UIcon name="view_module" /> Slots
      </button>
    </div>

    <template v-if="section === 'media' && selected">
      <div class="social-dashboard__section-head">
        <div>
          <h2>Media library</h2>
          <p>CogSend/R2 assets and the selected Space vault index.</p>
        </div>
        <div class="social-dashboard__actions">
          <label class="usx-btn usx-btn--primary" :class="{ 'is-disabled': busy }">
            <UIcon name="add" /> Add media
            <input class="social-dashboard__file-input" type="file" multiple
              accept="image/*,video/*,audio/*,.pdf" :disabled="busy" @change="onMediaFiles" />
          </label>
          <button class="usx-btn usx-btn--primary" type="button"
            :disabled="busy || !unsyncedLocalCount" @click="syncMedia">
            <UIcon name="cloud_upload" /> Sync local to R2
          </button>
          <div class="social-dashboard__view-toggle" aria-label="Media layout">
            <button class="usx-btn" :class="{ 'is-active': view === 'cards' }" type="button"
              aria-label="Card view" title="Card view" @click="view = 'cards'">
              <UIcon name="grid_view" />
            </button>
            <button class="usx-btn" :class="{ 'is-active': view === 'list' }" type="button"
              aria-label="List view" title="List view" @click="view = 'list'">
              <UIcon name="view_list" />
            </button>
          </div>
        </div>
      </div>

      <div class="social-dashboard__media" :class="`social-dashboard__media--${view}`">
        <article v-for="item in media" :key="`${item.source}-${item.id}`" class="social-dashboard__media-item">
          <div class="social-dashboard__preview">
            <img v-if="item.preview_url && item.mime.startsWith('image/')"
              :src="`${apiBase}${item.preview_url}`" :alt="item.alt_text || item.title" loading="lazy" />
            <UIcon v-else :name="mediaIcon(item.mime)" aria-hidden="true" />
          </div>
          <div class="social-dashboard__media-copy">
            <strong>{{ item.title }}</strong>
            <span>{{ item.mime }} · {{ formatBytes(item.size) }}</span>
            <span>{{ item.source === "cogsend" ? "Cloudflare / CogSend" : `${item.area}: ${item.path}` }}</span>
            <label v-if="slots.length" class="social-dashboard__assign">
              <span>Assign to slot</span>
              <USelectChevron>
                <select :value="selectedSlotForMedia(item)" :disabled="busy"
                  @change="assignToSlot(item, ($event.target as HTMLSelectElement).value)">
                  <option value="">Choose slot…</option>
                  <option v-for="slot in slots" :key="slot.id" :value="slot.id"
                    :disabled="!slotAccepts(slot, item.mime)">
                    {{ slot.label }} ({{ slot.kind }})
                  </option>
                </select>
              </USelectChevron>
            </label>
            <small v-if="assignedSlotsForMedia(item).length" class="social-dashboard__assigned-slots">
              Assigned: {{ assignedSlotsForMedia(item).map((slot) => slot.label).join(", ") }}
            </small>
          </div>
          <span class="social-dashboard__badge" :class="{ 'social-dashboard__badge--local': !item.synced }">
            {{ item.synced ? "Synced" : "Local" }}
          </span>
        </article>
        <p v-if="!media.length" class="social-dashboard__empty">
          No media yet. Use “Add media” above, or drop files into
          <code>{{ selected.vault }}/staging</code> and click Refresh.
        </p>
      </div>
    </template>

    <template v-else-if="section === 'slots' && selected">
      <div class="social-dashboard__section-head">
        <div>
          <h2>Slots</h2>
          <p>Fixed placements for this Space. Assign media from the library or replace a slot here; the previous file moves to history.</p>
        </div>
        <button class="usx-btn usx-btn--primary" type="button" @click="showSlotEditor = !showSlotEditor">
          <UIcon :name="showSlotEditor ? 'close' : 'add'" /> {{ showSlotEditor ? "Close" : "New slot" }}
        </button>
      </div>

      <form v-if="showSlotEditor" class="social-dashboard__panel-editor" @submit.prevent="saveSlotDefinition">
        <div class="social-dashboard__panel-editor-head">
          <h3>{{ slotDraft.existingId ? "Edit slot" : "New slot" }}</h3>
          <button class="usx-btn social-dashboard__panel-editor-close" type="button" :disabled="busy"
            aria-label="Close slot editor" @click="showSlotEditor = false">
            <UIcon name="close" />
          </button>
        </div>
        <div class="social-dashboard__panel-editor-body">
        <label>Existing slot<USelectChevron><select v-model="slotDraft.existingId" :disabled="busy" @change="loadExistingSlot">
          <option value="">New slot…</option>
          <option v-for="slot in slots" :key="slot.id" :value="slot.id">{{ slot.label }} ({{ slot.id }})</option>
        </select></USelectChevron></label>
        <label>Slot ID<input v-model.trim="slotDraft.id" maxlength="64" required placeholder="social-photo-13" :disabled="busy" @input="autopopulateFromId" /></label>
        <label>Label<input v-model.trim="slotDraft.label" maxlength="80" placeholder="Social photo 13" :disabled="busy" /></label>
        <div class="social-dashboard__composer-row">
          <label>Kind<USelectChevron><select v-model="slotDraft.kind" :disabled="busy">
            <option value="image">Image</option><option value="video">Video</option>
            <option value="audio">Audio</option><option value="any">Any</option>
          </select></USelectChevron></label>
          <label>Aspect<USelectChevron><select v-model="slotDraft.aspect" :disabled="busy">
            <option value="variable">Variable</option><option value="1:1">1:1</option>
            <option value="9:16">9:16</option><option value="16:9">16:9</option>
            <option value="4:3">4:3</option><option value="3:4">3:4</option><option value="2:3">2:3</option>
          </select></USelectChevron></label>
          <label>Recipe<USelectChevron><select v-model="slotDraft.recipe" :disabled="busy">
            <option value="card-matrix">Card matrix</option><option value="task-list">Task list</option>
            <option value="prose-document">Prose document</option><option value="settings-form">Settings form</option>
          </select></USelectChevron></label>
        </div>
        <label>Sort order<input v-model.number="slotDraft.sort" type="number" :disabled="busy" /></label>
        </div>
        <div class="social-dashboard__panel-editor-foot">
          <button class="usx-btn" type="button" :disabled="busy" @click="showSlotEditor = false">
            <UIcon name="close" /> Cancel
          </button>
          <button type="submit" class="usx-btn usx-btn--primary" :disabled="busy"><UIcon name="save" /> Save slot</button>
        </div>
      </form>
      <div v-for="group in groupedSlots" :key="group.family" class="social-dashboard__slot-group">
        <h3 class="social-dashboard__feed-group-title">{{ group.family }}</h3>
        <div class="social-dashboard__slots">
        <article v-for="slot in group.slots" :key="slot.id" class="social-dashboard__slot">
          <div v-if="slot.current" class="social-dashboard__preview" :style="{ aspectRatio: slotAspectCss(slot) }">
            <img v-if="slot.current.preview_url && slot.current.mime.startsWith('image/')"
              :src="`${apiBase}${slot.current.preview_url}`" :alt="slot.current.title" loading="lazy" />
            <video v-else-if="slot.current.preview_url && slot.current.mime.startsWith('video/')"
              :src="`${apiBase}${slot.current.preview_url}`" controls preload="metadata" />
            <UIcon v-else :name="mediaIcon(slot.current.mime)" aria-hidden="true" />
          </div>
          <div class="social-dashboard__media-copy">
            <strong>{{ slot.label }}</strong>
            <span>{{ slot.id }} · {{ slot.kind }} · {{ slot.aspect }} · {{ slot.recipe }}</span>
            <span v-if="slot.current">{{ slot.current.title }} · {{ slot.current.mime }}</span>
            <span v-else class="social-dashboard__draft-badge">Draft — not published</span>
            <span v-if="slot.updated_at">Updated {{ formatDate(slot.updated_at) }}</span>
            <span v-if="slot.history_count">{{ slot.history_count }} in history</span>
          </div>
          <div class="social-dashboard__actions">
            <label class="social-dashboard__assign">
              <USelectChevron>
                <select :value="slotPick[slot.id] || slot.current?.sha256 || slot.current?.r2_key || ''" :disabled="busy"
                  @change="assignToSlotById(slot.id, ($event.target as HTMLSelectElement).value)">
                  <option value="">Choose media…</option>
                  <option v-for="item in media" :key="`${item.source}-${item.id}`"
                    :value="item.sha256 || item.r2_key || item.storage_key || ''"
                    :disabled="!slotAccepts(slot, item.mime)">
                    {{ item.title }} ({{ item.mime }})
                  </option>
                </select>
              </USelectChevron>
            </label>
            <button v-if="slot.current" class="usx-btn" type="button" :disabled="busy" @click="clearSlot(slot)">
              <UIcon name="clear" /> Clear
            </button>
            <button class="usx-btn" type="button" :disabled="busy" @click="section = 'media'">
              <UIcon name="perm_media" /> Choose media…
            </button>
            <button class="usx-btn" type="button" :disabled="busy" @click="editSlot(slot)">
              <UIcon name="edit" /> Edit
            </button>
            <button class="usx-btn" type="button" :disabled="busy" @click="removeSlot(slot)">
              <UIcon name="delete" /> Remove
            </button>
          </div>
        </article>
        </div>
      </div>
      <p v-if="!slots.length" class="social-dashboard__empty">
        No slots defined. Add <code>slots.json</code> to this Space vault to create placements.
      </p>
    </template>

    <template v-else-if="selected">
      <div class="social-dashboard__section-head">
        <div>
          <h2>Publication feed</h2>
          <p>Titles, descriptions, tags, calls to action and source media for social and content engines.</p>
        </div>
        <button class="usx-btn usx-btn--primary" type="button" @click="showComposer = !showComposer">
          <UIcon :name="showComposer ? 'close' : 'add'" /> {{ showComposer ? "Close" : "New feed item" }}
        </button>
      </div>

      <form v-if="showComposer" class="social-dashboard__panel-editor" @submit.prevent="createFeedItem">
        <div class="social-dashboard__panel-editor-head">
          <h3>New feed item</h3>
          <button class="usx-btn social-dashboard__panel-editor-close" type="button" :disabled="busy"
            aria-label="Close feed editor" @click="showComposer = false">
            <UIcon name="close" />
          </button>
        </div>
        <div class="social-dashboard__panel-editor-body">
        <label>Title<input v-model.trim="draft.title" maxlength="160" required :disabled="busy" /></label>
        <label>Meta description<textarea v-model.trim="draft.metaDescription" maxlength="500" rows="3" /></label>
        <label>Post / content body<textarea v-model.trim="draft.body" rows="6" required /></label>
        <label>Tags<input v-model.trim="draft.tags" placeholder="theatre, opening-night" /></label>
        <div class="social-dashboard__composer-row">
          <label>CTA label<input v-model.trim="draft.ctaLabel" maxlength="80" placeholder="Book tickets" /></label>
          <label>CTA URL<input v-model.trim="draft.ctaUrl" type="url" placeholder="https://" /></label>
          <label>Status<USelectChevron><select v-model="draft.status">
            <option value="draft">Draft</option><option value="ready">Ready</option>
            <option value="scheduled">Scheduled</option><option value="published">Published</option>
          </select></USelectChevron></label>
        </div>
        <fieldset v-if="filledSlots.length" class="social-dashboard__media-picks">
          <legend>Slot media</legend>
          <label v-for="slot in filledSlots" :key="slot.id">
            <input v-model="draft.media" type="checkbox" :value="slotMediaRef(slot)" />
            <span>{{ slot.label }}</span>
            <small>{{ slot.current?.title }} · {{ slot.id }}</small>
          </label>
        </fieldset>
        <fieldset class="social-dashboard__media-picks">
          <legend>Media references</legend>
          <label v-for="item in media" :key="`${item.source}-${item.id}`">
            <input v-model="draft.media" type="checkbox"
              :value="item.r2_key || item.storage_key || item.path" />
            <span>{{ item.title }}</span>
            <small>{{ item.source === "cogsend" ? "CogSend" : item.area }}</small>
          </label>
        </fieldset>
        </div>
        <div class="social-dashboard__panel-editor-foot">
          <button class="usx-btn" type="button" :disabled="busy" @click="showComposer = false">
            <UIcon name="close" /> Cancel
          </button>
          <button type="submit" class="usx-btn usx-btn--primary" :disabled="busy"><UIcon name="save" /> Save feed item</button>
        </div>
      </form>

      <div class="social-dashboard__feed-filters">
        <label>Status
          <USelectChevron>
            <select v-model="feedStatusFilter">
              <option value="">All</option>
              <option value="draft">Draft</option>
              <option value="ready">Ready</option>
              <option value="scheduled">Scheduled</option>
              <option value="published">Published</option>
            </select>
          </USelectChevron>
        </label>
        <label>Tag<input v-model.trim="feedTagFilter" placeholder="theatre" /></label>
      </div>
      <div v-for="group in groupedFeedItems" :key="group.label" class="social-dashboard__feed-group">
        <h3 class="social-dashboard__feed-group-title">{{ group.label }}</h3>
        <div class="social-dashboard__feed-list">
        <article v-for="item in group.items" :key="item.id" class="social-dashboard__feed-item">
          <div class="social-dashboard__feed-copy">
            <span class="social-dashboard__eyebrow">{{ item.status }}</span>
            <h3>{{ item.title }}</h3>
            <p>{{ item.meta_description || item.body }}</p>
            <div class="social-dashboard__tags">
              <span v-for="tag in item.tags" :key="tag">#{{ tag }}</span>
            </div>
            <a v-if="item.cta.url" class="usx-btn" :href="item.cta.url" target="_blank" rel="noopener noreferrer">
              {{ item.cta.label || "Open call to action" }} <UIcon name="arrow_forward" />
            </a>
            <form class="social-dashboard__schedule" @submit.prevent="scheduleItem(item)">
              <label>Schedule for<input v-model="scheduleRunAt[item.id]" type="datetime-local" required /></label>
              <fieldset class="social-dashboard__accounts">
                <legend>Accounts</legend>
                <label v-for="account in connections" :key="account.id">
                  <input v-model="scheduleAccounts[item.id]" type="checkbox" :value="account.id" />
                  <span>{{ account.handle || account.id }}</span>
                  <small>{{ account.platform }}</small>
                </label>
                <p v-if="!connections.length">Save a CogSend API key to list accounts.</p>
              </fieldset>
              <button class="usx-btn usx-btn--primary" type="submit" :disabled="busy">
                <UIcon name="schedule" /> Schedule via CogSend
              </button>
            </form>
          </div>
          <code>{{ item.id }}</code>
        </article>
        </div>
      </div>
      <p v-if="!feedItems.length" class="social-dashboard__empty">No feed records yet. Add the first item above.</p>
      <p v-else-if="!groupedFeedItems.length" class="social-dashboard__empty">No feed items match the current filters.</p>
    </template>
  </section>
</template>

<script setup lang="ts">
import { usePanelView } from "../../composables/usePanelView";
import { computed, onMounted, reactive, ref, watch } from "vue";
import { UCORE_BASE } from "../../api/base";
import { spaceDisplayName } from "../feedmachine/sections";
import {
  getSocialConnections,
  getSocialFeed,
  getSocialMedia,
  listSocialWorkspaces,
  uploadSocialMedia,
  scheduleFeedItem,
  slotAccepts,
  slotAspectCss,
  slotFamily,
  slotMediaRef,
  socialAction,
  socialReadiness,
  type SocialConnection,
  type SocialFeedItem,
  type SocialFeedSettings,
  type SocialMediaItem,
  type SocialSlot,
  type SocialWorkspace,
} from "../../api/social";
import UIcon from "../../skills/atoms/UIcon.vue";
import USelectChevron from "../../skills/atoms/USelectChevron.vue";

const apiBase = UCORE_BASE;
const selectionKey = "ucore.socials.selected-workspace";
const workspaces = ref<SocialWorkspace[]>([]);
const selectedName = ref(localStorage.getItem(selectionKey) || "");
const selected = computed(() => workspaces.value.find((item) => item.name === selectedName.value));
const media = ref<SocialMediaItem[]>([]);
const slots = ref<SocialSlot[]>([]);
const feedItems = ref<SocialFeedItem[]>([]);
const feedSettings = ref<SocialFeedSettings | null>(null);
const warning = ref("");
const error = ref("");
const notice = ref("");
const loading = ref(false);
const busy = ref(false);
const section = ref<"media" | "feed" | "slots">("media");
const view = usePanelView("social", "cards");
const showComposer = ref(false);
const draft = reactive({
  title: "",
  metaDescription: "",
  body: "",
  tags: "",
  ctaLabel: "",
  ctaUrl: "",
  status: "draft" as SocialFeedItem["status"],
  media: [] as string[],
});
const showSlotEditor = ref(false);
const slotDraft = reactive({
  existingId: "",
  id: "",
  label: "",
  kind: "image" as SocialSlot["kind"],
  aspect: "variable" as SocialSlot["aspect"],
  recipe: "card-matrix",
  sort: 0,
});
const assignSlot = reactive<Record<string, string>>({});
const slotPick = reactive<Record<string, string>>({});
const feedStatusFilter = ref("");
const feedTagFilter = ref("");
const connections = ref<SocialConnection[]>([]);
const scheduleRunAt = reactive<Record<string, string>>({});
const scheduleAccounts = reactive<Record<string, string[]>>({});
const filledSlots = computed(() => slots.value.filter((slot) => slot.current && slotMediaRef(slot)));
const groupedSlots = computed(() => {
  const groups = new Map<string, SocialSlot[]>();
  for (const slot of slots.value) {
    const family = slotFamily(slot);
    groups.set(family, [...(groups.get(family) || []), slot]);
  }
  return [...groups.entries()].map(([family, familySlots]) => ({ family, slots: familySlots }));
});
const groupedFeedItems = computed(() => {
  const status = feedStatusFilter.value;
  const tag = feedTagFilter.value.toLowerCase();
  const filtered = feedItems.value.filter((item) =>
    (!status || item.status === status)
    && (!tag || item.tags.some((value) => value.toLowerCase().includes(tag))),
  );
  const groups = new Map<string, SocialFeedItem[]>();
  for (const item of filtered) {
    const label = item.date_published ? formatDate(item.date_published) : "Undated";
    groups.set(label, [...(groups.get(label) || []), item]);
  }
  return [...groups.entries()].map(([label, items]) => ({ label, items }));
});
const unsyncedLocalCount = computed(() => media.value.filter((item) => item.source === "local" && !item.synced).length);
const setupRemaining = computed(() =>
  selected.value ? socialReadiness(selected.value, "workspace").remaining : 0,
);

watch(selectedName, async (name) => {
  localStorage.setItem(selectionKey, name);
  if (name) await refreshContent();
});

async function refresh() {
  loading.value = true;
  error.value = "";
  try {
    workspaces.value = await listSocialWorkspaces();
    if (!selected.value) selectedName.value = workspaces.value[0]?.name || "";
    if (selected.value) await refreshContent();
  } catch (failure) {
    error.value = message(failure);
  } finally {
    loading.value = false;
  }
}

async function refreshContent() {
  const name = selectedName.value;
  if (!name) return;
  loading.value = true;
  try {
    const [mediaReport, feedReport, accountList] = await Promise.all([
      getSocialMedia(name),
      getSocialFeed(name),
      getSocialConnections(name).catch(() => [] as SocialConnection[]),
    ]);
    if (name !== selectedName.value) return;
    media.value = mediaReport.items;
    slots.value = feedReport.slots || [];
    warning.value = mediaReport.warning;
    feedItems.value = feedReport.items;
    feedSettings.value = feedReport.feed;
    connections.value = accountList;
  } catch (failure) {
    error.value = message(failure);
  } finally {
    if (name === selectedName.value) loading.value = false;
  }
}

async function assignToSlot(item: SocialMediaItem, slotId: string) {
  if (!selected.value || !slotId || busy.value) return;
  assignSlot[item.id] = slotId;
  busy.value = true;
  error.value = "";
  notice.value = "Assigning media to slot…";
  try {
    const body: Record<string, string> = { slot_id: slotId };
    if (item.source === "local" && item.sha256) body.sha256 = item.sha256;
    else body.r2_key = item.r2_key || item.storage_key || item.id;
    const result = await socialAction<{ slots: SocialSlot[] }>(selected.value.name, "slot-assign", body);
    slots.value = result.slots;
    notice.value = "Slot updated.";
  } catch (failure) {
    delete assignSlot[item.id];
    notice.value = "";
    error.value = message(failure);
  } finally {
    busy.value = false;
  }
}

async function assignToSlotById(slotId: string, ref: string) {
  if (!selected.value || !ref || busy.value) return;
  slotPick[slotId] = ref;
  const item = media.value.find((candidate) =>
    candidate.sha256 === ref || candidate.r2_key === ref || candidate.storage_key === ref || candidate.id === ref,
  );
  if (!item) return;
  await assignToSlot(item, slotId);
}

function assignedSlotsForMedia(item: SocialMediaItem): SocialSlot[] {
  return slots.value.filter((slot) => {
    const current = slot.current;
    if (!current) return false;
    if (item.source === "local" && item.sha256) return current.sha256 === item.sha256;
    const remoteRef = item.r2_key || item.storage_key || item.id;
    return Boolean(remoteRef) && current.r2_key === remoteRef;
  });
}

function selectedSlotForMedia(item: SocialMediaItem): string {
  return assignSlot[item.id] || assignedSlotsForMedia(item)[0]?.id || "";
}

function editSlot(slot: SocialSlot) {
  Object.assign(slotDraft, {
    existingId: slot.id,
    id: slot.id,
    label: slot.label,
    kind: slot.kind,
    aspect: slot.aspect,
    recipe: slot.recipe,
    sort: slot.sort,
  });
  showSlotEditor.value = true;
}

function loadExistingSlot() {
  const slot = slots.value.find((candidate) => candidate.id === slotDraft.existingId);
  if (slot) editSlot(slot);
}

function autopopulateFromId() {
  const id = slotDraft.id.trim().toLowerCase();
  if (!id) return;
  if (!slotDraft.label) {
    slotDraft.label = id.replace(/[_-]+/g, " ").replace(/\b\w/g, (char) => char.toUpperCase());
  }
  const match = id.match(/^(social-photo|social-tile|video-vox|video-trailer)-(\d+)$/);
  if (!match) return;
  const [, family, indexText] = match;
  const index = Number(indexText);
  if (family === "social-photo") {
    slotDraft.kind = "image";
    slotDraft.aspect = "variable";
    slotDraft.sort = index;
  } else {
    slotDraft.kind = family.startsWith("video") ? "video" : "image";
    slotDraft.aspect = (["1:1", "9:16", "16:9"] as const)[(index - 1) % 3];
    slotDraft.sort = family === "social-tile" ? 12 + index : family === "video-vox" ? 24 + index : 27 + index;
  }
  slotDraft.recipe = "card-matrix";
}

async function saveSlotDefinition() {
  if (!selected.value || busy.value) return;
  busy.value = true;
  error.value = "";
  notice.value = "Saving slot…";
  try {
    const result = await socialAction<{ slots: SocialSlot[] }>(selected.value.name, "slot-define", {
      id: slotDraft.id,
      label: slotDraft.label,
      kind: slotDraft.kind,
      aspect: slotDraft.aspect,
      recipe: slotDraft.recipe,
      sort: slotDraft.sort,
    });
    slots.value = result.slots;
    Object.assign(slotDraft, { existingId: "", id: "", label: "", kind: "image", aspect: "variable", recipe: "card-matrix", sort: 0 });
    showSlotEditor.value = false;
    notice.value = "Slot saved to the Space taxonomy.";
  } catch (failure) {
    notice.value = "";
    error.value = message(failure);
  } finally {
    busy.value = false;
  }
}

async function removeSlot(slot: SocialSlot) {
  if (!selected.value || busy.value) return;
  busy.value = true;
  error.value = "";
  notice.value = "Removing slot…";
  try {
    const result = await socialAction<{ slots: SocialSlot[] }>(selected.value.name, "slot-remove", {
      slot_id: slot.id,
    });
    slots.value = result.slots;
    notice.value = "Slot removed from the taxonomy.";
  } catch (failure) {
    notice.value = "";
    error.value = message(failure);
  } finally {
    busy.value = false;
  }
}

async function clearSlot(slot: SocialSlot) {
  if (!selected.value || busy.value) return;
  busy.value = true;
  error.value = "";
  notice.value = "Clearing slot…";
  try {
    const result = await socialAction<{ slots: SocialSlot[] }>(selected.value.name, "slot-clear", {
      slot_id: slot.id,
    });
    slots.value = result.slots;
    delete slotPick[slot.id];
    notice.value = "Slot cleared; previous media moved to history.";
  } catch (failure) {
    notice.value = "";
    error.value = message(failure);
  } finally {
    busy.value = false;
  }
}

function formatDate(value: string): string {
  const date = new Date(value);
  return Number.isNaN(date.getTime())
    ? value
    : date.toLocaleDateString(undefined, { year: "numeric", month: "short", day: "numeric" });
}

async function onMediaFiles(event: Event) {
  const input = event.target as HTMLInputElement;
  const files = input.files;
  if (!selected.value || !files?.length || busy.value) return;
  busy.value = true;
  error.value = "";
  notice.value = `Uploading ${files.length} file${files.length === 1 ? "" : "s"} to the vault…`;
  try {
    const result = await uploadSocialMedia(selected.value.name, files);
    media.value = result.items;
    notice.value = `Added ${result.uploaded.length} file${result.uploaded.length === 1 ? "" : "s"} to staging. Sync to R2 when ready.`;
  } catch (failure) {
    notice.value = "";
    error.value = message(failure);
  } finally {
    busy.value = false;
    input.value = "";
  }
}

async function syncMedia() {
  if (!selected.value || busy.value) return;
  busy.value = true;
  notice.value = "Syncing local media to Cloudflare R2…";
  error.value = "";
  try {
    await socialAction(selected.value.name, "sync");
    await refreshContent();
    notice.value = "Local media synced and indexed.";
  } catch (failure) {
    notice.value = "";
    error.value = message(failure);
  } finally {
    busy.value = false;
  }
}

async function createFeedItem() {
  if (!selected.value || busy.value) return;
  busy.value = true;
  error.value = "";
  notice.value = "Saving feed item…";
  try {
    await socialAction(selected.value.name, "feed-item", {
      title: draft.title,
      meta_description: draft.metaDescription,
      body: draft.body,
      tags: draft.tags.split(",").map((tag) => tag.trim()).filter(Boolean),
      cta_label: draft.ctaLabel,
      cta_url: draft.ctaUrl,
      status: draft.status,
      media: draft.media,
    });
    Object.assign(draft, {
      title: "",
      metaDescription: "",
      body: "",
      tags: "",
      ctaLabel: "",
      ctaUrl: "",
      status: "draft",
      media: [],
    });
    showComposer.value = false;
    await refreshContent();
    notice.value = "Feed item saved as Markdown and added to JSON Feed.";
  } catch (failure) {
    notice.value = "";
    error.value = message(failure);
  } finally {
    busy.value = false;
  }
}

async function scheduleItem(item: SocialFeedItem) {
  if (!selected.value || busy.value) return;
  const runAt = scheduleRunAt[item.id];
  const accounts = scheduleAccounts[item.id] || [];
  if (!runAt || !accounts.length) {
    error.value = "Choose a date/time and at least one account.";
    return;
  }
  busy.value = true;
  error.value = "";
  notice.value = "Creating task and scheduling via CogSend…";
  try {
    const task = await socialAction<{ task: { source_id?: string } }>(
      selected.value.name,
      "feed-task",
      {
        feed_id: item.id,
        run_at: new Date(runAt).toISOString(),
        connection_ids: accounts,
      },
    );
    const scheduled = await scheduleFeedItem({
      workspace: selected.value.name,
      feed_id: item.id,
      run_at: new Date(runAt).toISOString(),
      connection_ids: accounts,
      task_id: task.task.source_id || item.id,
    });
    notice.value = `Scheduled ${item.title} via CogSend${scheduled.draft_id ? ` (draft ${scheduled.draft_id})` : ""}.`;
  } catch (failure) {
    notice.value = "";
    error.value = message(failure);
  } finally {
    busy.value = false;
  }
}

function formatBytes(value: number): string {
  if (value < 1024) return `${value} B`;
  if (value < 1024 ** 2) return `${(value / 1024).toFixed(1)} KB`;
  return `${(value / 1024 ** 2).toFixed(1)} MB`;
}

function mediaIcon(mime: string): string {
  if (mime.startsWith("video/")) return "movie";
  if (mime.startsWith("audio/")) return "audio_file";
  if (mime === "application/pdf") return "picture_as_pdf";
  return "image";
}

function message(value: unknown): string {
  return value instanceof Error ? value.message : "The social Space operation failed.";
}

onMounted(refresh);
</script>

<style scoped>
.social-dashboard, .social-dashboard__header, .social-dashboard__summary, .social-dashboard__composer { display: grid; gap: var(--usx-spacing-md); }
.social-dashboard { min-width: 0; }
.social-dashboard__header, .social-dashboard__toolbar, .social-dashboard__section-head,
.social-dashboard__actions, .social-dashboard__view-toggle, .social-dashboard__tags {
  display: flex; align-items: center; gap: var(--usx-spacing-sm); flex-wrap: wrap;
}
.social-dashboard__header, .social-dashboard__section-head { justify-content: space-between; }
.social-dashboard__header h1, .social-dashboard__header p, .social-dashboard__section-head h2,
.social-dashboard__section-head p, .social-dashboard__feed-copy h3, .social-dashboard__feed-copy p { margin: 0; }
.social-dashboard__workspace { display: grid; gap: 0.25rem; min-width: min(20rem, 100%); }
.social-dashboard :is(input, select, textarea) {
  /* Pico leaks margin-bottom, label margin-top and a focus box-shadow ring;
     USX owns spacing and the single focus outline, so reset all three. */
  margin: 0;
  box-shadow: none;
  /* Pico sets an explicit height on inputs but not selects; pin both to the
     USX touch height so paired controls align. */
  height: var(--usx-touch-min);
  box-sizing: border-box; min-width: 0; min-height: var(--usx-touch-min); padding: 0.5rem 0.75rem;
  color: var(--usx-color-on-surface); background: var(--usx-color-surface);
  border: 1px solid var(--usx-color-border); border-radius: var(--usx-radius-sm);
}
.social-dashboard :is(input, select, textarea):focus { box-shadow: none; }
/* Keep chevron clearance: the panel padding above would otherwise override
   USelectChevron's end padding and the icon sits on the selected text. */
.social-dashboard .u-select-chevron select {
  padding-inline-start: var(--usx-spacing-sm);
  padding-inline-end: calc(20px + 2 * var(--usx-spacing-sm));
}
/* Single active edge: the border itself turns primary. An offset outline
   plus the resting border reads as a double ring. */
.social-dashboard :is(input, select, textarea):focus-visible {
  outline: none;
  border-color: var(--usx-color-primary);
}
.social-dashboard textarea { height: auto; resize: vertical; }
.social-dashboard__summary {
  grid-template-columns: minmax(16rem, 2fr) repeat(3, minmax(7rem, 1fr));
  padding: var(--usx-spacing-md); border: 1px solid var(--usx-color-border); border-radius: var(--usx-radius-md);
}
.social-dashboard__summary div { display: grid; gap: 0.25rem; }
.social-dashboard__summary span { color: var(--usx-color-on-surface-muted); font-size: var(--usx-font-size-sm); }
.social-dashboard__setup-story {
  display: flex; align-items: center; justify-content: space-between; gap: 1rem;
  padding: var(--usx-spacing-md); border: 1px solid var(--usx-color-warning);
  border-radius: var(--usx-radius-md); background: var(--usx-color-surface);
}
.social-dashboard__setup-story > div { display: grid; gap: 0.25rem; }
.social-dashboard__setup-story span { color: var(--usx-color-on-surface-muted); }
.social-dashboard__section-tabs {
  display: flex; flex-wrap: wrap; gap: var(--usx-spacing-sm);
  padding: var(--usx-spacing-2) 0; overflow: visible;
}
.social-dashboard__section-tab--active, .social-dashboard__view-toggle .is-active { color: var(--usx-color-primary); border-color: var(--usx-color-primary); }
/* Flat panel buttons: no glow, shadow or gradient — one border edge only. */
.social-dashboard .usx-btn {
  box-shadow: none;
  background-image: none;
  text-shadow: none;
}
.social-dashboard .usx-btn--primary {
  background: var(--usx-color-primary);
  border-color: var(--usx-color-primary);
  color: var(--usx-color-on-primary);
  box-shadow: none;
}
.social-dashboard .usx-btn--primary:hover { background: var(--usx-color-primary-hover); border-color: var(--usx-color-primary-hover); }
.social-dashboard .usx-btn:hover { box-shadow: none; }
.social-dashboard__media { display: grid; gap: var(--usx-spacing-sm); }
.social-dashboard__media--cards { grid-template-columns: repeat(auto-fill, minmax(min(14rem, 100%), 1fr)); }
.social-dashboard__media-item {
  display: flex; min-width: 0; gap: var(--usx-spacing-sm); padding: var(--usx-spacing-sm);
  border: 1px solid var(--usx-color-border); border-radius: var(--usx-radius-md); background: var(--usx-color-surface);
}
.social-dashboard__media--cards .social-dashboard__media-item { flex-direction: column; }
.social-dashboard__preview {
  display: grid; place-items: center; overflow: hidden; aspect-ratio: 16 / 9;
  color: var(--usx-color-on-surface-muted); background: var(--usx-color-surface-variant); border-radius: var(--usx-radius-sm);
}
.social-dashboard__media--list .social-dashboard__preview { width: 5rem; min-width: 5rem; aspect-ratio: 1; }
.social-dashboard__preview img, .social-dashboard__preview video { width: 100%; height: 100%; object-fit: cover; }
.social-dashboard__assign { display: grid; gap: 0.25rem; font-size: var(--usx-font-size-sm); }
.social-dashboard__assigned-slots {
  color: var(--usx-color-primary);
  font-size: var(--usx-font-size-xs);
}
.social-dashboard__draft-badge {
  display: inline-flex; align-self: start; width: fit-content;
  padding: 0.1rem 0.45rem; border: 1px solid var(--usx-color-border); border-radius: var(--usx-radius-full);
  color: var(--usx-color-on-surface-muted); background: transparent;
  font-size: var(--usx-font-size-xs); line-height: 1.4; text-transform: uppercase;
}
.social-dashboard__slot-group { display: grid; gap: var(--usx-spacing-sm); }
.social-dashboard__slots {
  display: grid; gap: var(--usx-grid-gap-sm);
  grid-template-columns: repeat(auto-fill, minmax(min(var(--usx-grid-min-col-width), 100%), 1fr));
}
.social-dashboard__slot {
  display: flex; flex-direction: column; gap: var(--usx-grid-gap-sm);
  padding: var(--usx-card-padding); background: var(--usx-color-surface-variant);
  border: 1px solid var(--usx-color-border); border-radius: var(--usx-radius-md);
  transition: all var(--usx-transition-base);
}
.social-dashboard__slot:hover { border-color: var(--usx-color-primary); background: var(--usx-color-surface-hover); }
.social-dashboard__feed-filters { display: flex; flex-wrap: wrap; align-items: end; gap: var(--usx-spacing-sm); }
.social-dashboard__feed-filters label { display: grid; gap: 0.25rem; }
.social-dashboard__feed-group { display: grid; gap: var(--usx-spacing-sm); }
.social-dashboard__feed-group-title { margin: 0; color: var(--usx-color-on-surface-muted); font-size: var(--usx-font-size-sm); text-transform: uppercase; }
.social-dashboard__media-copy { display: grid; align-content: start; gap: 0.2rem; min-width: 0; flex: 1; }
.social-dashboard__media-copy > * { overflow-wrap: anywhere; }
.social-dashboard__media-copy span { color: var(--usx-color-on-surface-muted); font-size: var(--usx-font-size-sm); }
.social-dashboard__badge, .social-dashboard__eyebrow {
  align-self: start; padding: 0.2rem 0.5rem; border-radius: var(--usx-radius-full);
  color: var(--usx-color-on-success); background: var(--usx-color-success); font-size: var(--usx-font-size-xs);
  text-transform: uppercase;
}
.social-dashboard__badge--local { color: var(--usx-color-on-warning); background: var(--usx-color-warning); }
.social-dashboard__composer, .social-dashboard__feed-item {
  padding: var(--usx-spacing-md); border: 1px solid var(--usx-color-border); border-radius: var(--usx-radius-md);
}
/* Panel editor (uEngineering content-drawer pattern): bordered surface with
   a head row (title + close), scrolling body, and a footer action row. */
.social-dashboard__panel-editor {
  display: flex; flex-direction: column;
  border: var(--usx-border-width) solid var(--usx-color-border);
  border-radius: var(--usx-radius-md); background: var(--usx-color-surface);
  overflow: hidden;
}
.social-dashboard__panel-editor-head {
  display: flex; align-items: center; justify-content: space-between; gap: var(--usx-spacing-sm);
  padding: var(--usx-spacing-sm) var(--usx-spacing-md);
  border-bottom: var(--usx-border-width) solid var(--usx-color-border);
  background: var(--usx-color-surface-variant);
}
.social-dashboard__panel-editor-head h3 { margin: 0; font-size: var(--usx-font-size-base); }
.social-dashboard__panel-editor-close {
  display: inline-grid; place-items: center; min-width: 2rem; min-height: 2rem; padding: 0;
}
.social-dashboard__panel-editor-body {
  display: grid; gap: var(--usx-spacing-md); padding: var(--usx-spacing-md);
}
.social-dashboard__panel-editor-body label { display: grid; gap: 0.35rem; }
.social-dashboard__panel-editor-foot {
  display: flex; justify-content: flex-end; gap: var(--usx-spacing-sm);
  padding: var(--usx-spacing-sm) var(--usx-spacing-md);
  border-top: var(--usx-border-width) solid var(--usx-color-border);
  background: var(--usx-color-surface-variant);
}
.social-dashboard__file-input {
  position: absolute; width: 1px; height: 1px; opacity: 0; pointer-events: none;
}
.social-dashboard .usx-btn.is-disabled { opacity: 0.55; pointer-events: none; }
.social-dashboard__composer label { display: grid; gap: 0.35rem; }
.social-dashboard__composer-row { display: grid; grid-template-columns: 1fr 2fr 10rem; gap: var(--usx-spacing-sm); }
.social-dashboard__feed-list { display: grid; gap: var(--usx-spacing-sm); }
.social-dashboard__media-picks {
  display: grid; grid-template-columns: repeat(auto-fill, minmax(min(15rem, 100%), 1fr));
  gap: var(--usx-spacing-xs); margin: 0; padding: var(--usx-spacing-sm);
  border: 1px solid var(--usx-color-border); border-radius: var(--usx-radius-sm);
}
.social-dashboard__media-picks label {
  display: grid; grid-template-columns: auto 1fr; align-items: center; gap: 0 0.5rem;
}
.social-dashboard__media-picks input { min-height: auto; }
.social-dashboard__media-picks small { grid-column: 2; color: var(--usx-color-on-surface-muted); }
.social-dashboard__feed-item { display: flex; justify-content: space-between; gap: var(--usx-spacing-md); background: var(--usx-color-surface); }
.social-dashboard__feed-copy { display: grid; justify-items: start; gap: var(--usx-spacing-sm); min-width: 0; }
.social-dashboard__schedule { display: grid; gap: var(--usx-spacing-sm); width: 100%; padding-top: var(--usx-spacing-sm); border-top: 1px solid var(--usx-color-border); }
.social-dashboard__schedule label { display: grid; gap: 0.35rem; }
.social-dashboard__accounts { display: flex; flex-wrap: wrap; gap: var(--usx-spacing-sm); margin: 0; padding: var(--usx-spacing-sm); border: 1px solid var(--usx-color-border); border-radius: var(--usx-radius-sm); }
.social-dashboard__accounts label { display: inline-flex; align-items: center; gap: 0.4rem; }
.social-dashboard__accounts input { min-height: auto; }
.social-dashboard__accounts small, .social-dashboard__accounts p { color: var(--usx-color-on-surface-muted); margin: 0; }
.social-dashboard__feed-item code { color: var(--usx-color-on-surface-muted); overflow-wrap: anywhere; }
.social-dashboard__tags span { color: var(--usx-color-primary); font-size: var(--usx-font-size-sm); }
.social-dashboard__notice, .social-dashboard__warning, .social-dashboard__error, .social-dashboard__empty { margin: 0; }
.social-dashboard__error { color: var(--usx-color-danger); }
.social-dashboard__warning { color: var(--usx-color-warning); }
.social-dashboard__empty { grid-column: 1 / -1; color: var(--usx-color-on-surface-muted); }
@media (max-width: 720px) {
  .social-dashboard__setup-story { align-items: flex-start; flex-direction: column; }
  .social-dashboard__summary { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .social-dashboard__composer-row { grid-template-columns: 1fr; }
  .social-dashboard__feed-item { display: grid; }
}
</style>
