<template>
  <section class="cogsend" aria-labelledby="cogsend-heading">
    <div class="cogsend__intro">
      <h3 id="cogsend-heading">CogSend</h3>
      <p>
        Workspaces, channels, drafts and scheduling are Feedmachine-owned.
        Secrets stay in the Snackbar Secret Store; snacks are Snackbar
        device skills only and never carry CogSend work.
      </p>
    </div>

    <div class="cogsend__toolbar">
      <label class="cogsend__workspace">
        <span>Workspace</span>
        <USelectChevron>
          <select v-model="selectedName" :disabled="loading" @change="refresh">
            <option v-for="workspace in workspaces" :key="workspace.name" :value="workspace.name">
              {{ workspace.name }}
            </option>
          </select>
        </USelectChevron>
      </label>
      <button class="usx-btn" type="button" :disabled="loading" @click="refresh">
        <UIcon name="refresh" aria-hidden="true" /> Refresh
      </button>
      <a v-if="selected?.url" class="usx-btn" :href="selected.url" target="_blank" rel="noopener noreferrer">
        <UIcon name="open_in_new" aria-hidden="true" /> Open CogSend
      </a>
    </div>

    <p v-if="loading" role="status">Loading CogSend workspace…</p>
    <p v-if="error" class="cogsend__error" role="alert">{{ error }}</p>

    <article v-if="setupStory" class="cogsend__card cogsend__setup">
      <div>
        <strong>Setup Story outstanding</strong>
        <span>{{ setupStory.title }} — {{ setupStory.missingSteps.join("; ") }}.
          Nothing is scheduled or published by setup.</span>
      </div>
      <a class="usx-btn usx-btn--primary" :href="setupStory.url" target="_blank" rel="noopener noreferrer">
        <UIcon name="auto_stories" aria-hidden="true" /> Continue setup
      </a>
    </article>
    <p v-else-if="selected" class="cogsend__status" role="status">
      Setup Story complete for {{ selected.name }}.
      <template v-if="selected.secret_migration">
        Secrets in Snackbar Feedmachine namespaces:
        encryption key {{ selected.secret_migration.encryption_key ? "migrated" : "legacy" }},
        API key {{ selected.secret_migration.cogsend_api_key ? "migrated" : "legacy" }}.
      </template>
    </p>

    <div v-if="selected" class="cogsend__grid">
      <article class="cogsend__card">
        <h4>Channels</h4>
        <ul v-if="connections.length" class="cogsend__list">
          <li v-for="connection in connections" :key="connection.id">
            <strong>{{ connection.handle || connection.id }}</strong>
            <span>{{ connection.platform || "channel" }}<template v-if="connection.status"> · {{ connection.status }}</template></span>
          </li>
        </ul>
        <p v-else>No channels listed. Save a CogSend API key in Workspace settings.</p>
      </article>

      <article class="cogsend__card">
        <h4>Drafts</h4>
        <ul v-if="drafts.length" class="cogsend__list">
          <li v-for="draft in drafts" :key="draft.id">
            <strong>{{ draft.title || draft.id }}</strong>
            <span>{{ draft.status || "draft" }}</span>
          </li>
        </ul>
        <p v-else>No CogSend drafts in this workspace.</p>
      </article>

      <article class="cogsend__card">
        <h4>Scheduling queue</h4>
        <ul v-if="queue.length" class="cogsend__list">
          <li v-for="item in queue" :key="item.id">
            <strong>{{ item.runAt || item.scheduledFor || item.scheduled_for || item.id }}</strong>
            <span>{{ item.status || "queued" }}</span>
          </li>
        </ul>
        <p v-else>Nothing scheduled. Schedule a publication feed item below.</p>
      </article>

      <article class="cogsend__card">
        <h4>Carousel</h4>
        <p>Feed item media keeps authored order, up to {{ CAROUSEL_MAX_SLIDES }} slides.</p>
        <ol v-if="carousel.length" class="cogsend__slides">
          <li v-for="(slide, index) in carousel" :key="`${index}-${slide}`">
            <span>{{ index + 1 }}</span>{{ slide }}
          </li>
        </ol>
        <p v-else>No carousel media on the latest feed item yet.</p>
      </article>
    </div>
  </section>
</template>

<script setup lang="ts">
/**
 * CogSend status for the selected Feedmachine workspace: channels,
 * drafts, scheduling queue, carousel order and Setup Story status.
 * Read-only here — composing and scheduling live in the publication
 * feed below; secrets are Snackbar metadata only.
 */
import { computed, onMounted, ref } from "vue";
import {
  getSetupStories,
  getSocialConnections,
  getSocialDrafts,
  getSocialFeed,
  getSocialQueue,
  listSocialWorkspaces,
  type SetupStoryStatus,
  type SocialConnection,
  type SocialDraft,
  type SocialQueueItem,
  type SocialWorkspace,
} from "../../../api/social";
import UIcon from "../../../skills/atoms/UIcon.vue";
import USelectChevron from "../../../skills/atoms/USelectChevron.vue";
import { CAROUSEL_MAX_SLIDES, orderedCarouselSlides } from "../sections";

const workspaces = ref<SocialWorkspace[]>([]);
const selectedName = ref("");
const connections = ref<SocialConnection[]>([]);
const drafts = ref<SocialDraft[]>([]);
const queue = ref<SocialQueueItem[]>([]);
const carousel = ref<string[]>([]);
const stories = ref<SetupStoryStatus[]>([]);
const loading = ref(false);
const error = ref("");

const selected = computed(() =>
  workspaces.value.find((workspace) => workspace.name === selectedName.value),
);
const setupStory = computed(() =>
  stories.value.find((story) => story.workspace === selectedName.value),
);

async function refresh() {
  loading.value = true;
  error.value = "";
  try {
    workspaces.value = await listSocialWorkspaces();
    if (!selectedName.value && workspaces.value.length) {
      selectedName.value = workspaces.value[0].name;
    }
    stories.value = await getSetupStories().catch(() => []);
    const name = selectedName.value;
    if (!name) return;
    const [channelRows, draftRows, queueRows, feed] = await Promise.all([
      getSocialConnections(name).catch(() => []),
      getSocialDrafts(name).catch(() => []),
      getSocialQueue(name).catch(() => []),
      getSocialFeed(name).catch(() => null),
    ]);
    connections.value = channelRows;
    drafts.value = draftRows;
    queue.value = queueRows;
    const latest = feed?.items?.[0];
    carousel.value = orderedCarouselSlides(latest?.media || []);
  } catch (failure) {
    error.value = failure instanceof Error ? failure.message : "CogSend status failed to load.";
  } finally {
    loading.value = false;
  }
}

onMounted(refresh);
</script>

<style scoped>
.cogsend {
  display: grid;
  gap: var(--usx-spacing-md);
  min-width: 0;
}
.cogsend__intro {
  display: grid;
  gap: var(--usx-spacing-xs);
  min-width: 0;
}
.cogsend__intro h3,
.cogsend__intro p,
.cogsend__card h4,
.cogsend__card p {
  margin: 0;
}
.cogsend__intro p,
.cogsend__card p,
.cogsend__status,
.cogsend__list span {
  color: var(--usx-color-on-surface-muted);
  font-size: var(--usx-font-size-sm);
}
.cogsend__toolbar {
  display: flex;
  flex-wrap: wrap;
  align-items: end;
  gap: var(--usx-spacing-sm);
  min-width: 0;
}
.cogsend__workspace {
  display: grid;
  gap: var(--usx-spacing-xs);
  flex: 1 1 14rem;
  min-width: 0;
}
.cogsend__error {
  color: var(--usx-color-error);
}
.cogsend__grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 16rem), 1fr));
  gap: var(--usx-spacing-sm);
  min-width: 0;
}
.cogsend__card {
  display: grid;
  align-content: start;
  gap: var(--usx-spacing-sm);
  min-width: 0;
  padding: var(--usx-card-padding);
  border: var(--usx-border-width) solid var(--usx-color-border);
  border-radius: var(--usx-radius-md);
  background: var(--usx-color-surface-variant);
}
.cogsend__setup {
  grid-template-columns: minmax(0, 1fr) auto;
  align-items: center;
}
.cogsend__setup div {
  display: grid;
  gap: var(--usx-spacing-xs);
  min-width: 0;
}
.cogsend__setup span {
  color: var(--usx-color-on-surface-muted);
  font-size: var(--usx-font-size-sm);
}
.cogsend__list,
.cogsend__slides {
  display: grid;
  gap: var(--usx-spacing-xs);
  margin: 0;
  padding: 0;
  list-style: none;
  min-width: 0;
}
.cogsend__list li,
.cogsend__slides li {
  display: grid;
  gap: var(--usx-spacing-xs);
  min-width: 0;
  overflow-wrap: anywhere;
}
.cogsend__slides span {
  color: var(--usx-color-on-surface-muted);
  font-size: var(--usx-font-size-sm);
}
</style>
