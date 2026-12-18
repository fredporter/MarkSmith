<template>
  <section class="feedmachine-dispatch" aria-labelledby="feedmachine-dispatch-heading">
    <div class="feedmachine-dispatch__intro">
      <h3 id="feedmachine-dispatch-heading">Dispatch stories</h3>
      <p>
        Ephemeral, tracked-free interactive stories published by Feedmachine.
        Create one from a Mission, then share its story link; responses come
        back through the same dispatch.
      </p>
      <div class="feedmachine-dispatch__actions">
        <RouterLink class="usx-btn" to="/workflow?tab=binder">
          <UIcon name="book" aria-hidden="true" /> Open Missions to create
        </RouterLink>
        <a class="usx-btn" :href="feedmachineDispatchPath('feed.xml')" target="_blank" rel="noopener noreferrer">
          <UIcon name="rss_feed" aria-hidden="true" /> Dispatch RSS
        </a>
        <a class="usx-btn" :href="feedmachineDispatchPath('feed.json')" target="_blank" rel="noopener noreferrer">
          <UIcon name="data_object" aria-hidden="true" /> Dispatch JSON Feed
        </a>
      </div>
    </div>

    <form class="feedmachine-dispatch__lookup" @submit.prevent="load">
      <label>
        <span>Mission / binder id</span>
        <input v-model.trim="binderId" type="text" autocomplete="off"
          placeholder="garden" :disabled="loading" />
      </label>
      <button type="submit" class="usx-btn" :disabled="loading || !binderId">
        <UIcon name="refresh" aria-hidden="true" />
        {{ loading ? "Loading…" : "Load dispatches" }}
      </button>
    </form>

    <p v-if="error" role="alert">{{ error }}</p>
    <p v-else-if="loaded && !dispatches.length" role="status">
      No dispatches published for {{ loadedBinder }} yet.
    </p>

    <div v-if="dispatches.length" class="feedmachine-dispatch__list"
      :class="`feedmachine-dispatch__list--${viewMode}`">
      <article v-for="dispatch in dispatches" :key="dispatch.id" class="feedmachine-dispatch__card">
        <div class="feedmachine-dispatch__copy">
          <strong>{{ dispatch.title }}</strong>
          <span>
            Mode: {{ dispatch.mode_default }}
            <template v-if="dispatch.burn_after_read"> · Burn after read</template>
            <template v-if="dispatch.is_expired"> · Expired</template>
          </span>
          <span v-if="dispatch.created_at">
            Created {{ formatDate(dispatch.created_at) }}
            <template v-if="dispatch.expires_at"> · Expires {{ formatDate(dispatch.expires_at) }}</template>
            · Views: {{ dispatch.views_count || 0 }}
          </span>
        </div>
        <a v-if="dispatch.token" class="usx-btn" :href="`/p/${dispatch.token}`"
          target="_blank" rel="noopener noreferrer">
          <UIcon name="open_in_new" aria-hidden="true" /> Open story
        </a>
      </article>
    </div>
  </section>
</template>

<script setup lang="ts">
/**
 * Dispatch section: read-only index over the Feedmachine dispatch API.
 * Creation stays in the Mission (NotebookBinderPanel) where the story
 * content lives; this panel never duplicates that composer.
 */
import { onMounted, ref } from "vue";
import { useRoute } from "vue-router";
import { feedmachineDispatchPath } from "../../../api/feedmachine";
import UIcon from "../../../skills/atoms/UIcon.vue";

withDefaults(defineProps<{ viewMode?: "list" | "cards" }>(), { viewMode: "list" });

interface DispatchSummary {
  id: string;
  title: string;
  token?: string;
  mode_default: string;
  burn_after_read?: boolean;
  is_expired?: boolean;
  created_at?: string;
  expires_at?: string | null;
  views_count?: number;
}

const route = useRoute();
const binderId = ref(typeof route.query.binder === "string" ? route.query.binder : "");
const dispatches = ref<DispatchSummary[]>([]);
const loading = ref(false);
const loaded = ref(false);
const loadedBinder = ref("");
const error = ref("");

function formatDate(value: string): string {
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? value : date.toLocaleDateString();
}

async function load() {
  if (!binderId.value || loading.value) return;
  loading.value = true;
  error.value = "";
  try {
    const response = await fetch(
      feedmachineDispatchPath(`by-binder/${encodeURIComponent(binderId.value)}`),
    );
    const body = await response.json().catch(() => null);
    if (!response.ok) {
      throw new Error(body?.error || `Dispatches are unavailable (${response.status}).`);
    }
    dispatches.value = Array.isArray(body?.dispatches) ? body.dispatches : [];
    loadedBinder.value = binderId.value;
    loaded.value = true;
  } catch (exc) {
    dispatches.value = [];
    loaded.value = false;
    error.value = exc instanceof Error ? exc.message : "Dispatches are unavailable.";
  } finally {
    loading.value = false;
  }
}

onMounted(() => {
  if (binderId.value) void load();
});
</script>

<style scoped>
.feedmachine-dispatch {
  display: grid;
  gap: var(--usx-spacing-md);
  min-width: 0;
}
.feedmachine-dispatch__intro {
  display: grid;
  gap: var(--usx-spacing-xs);
  min-width: 0;
}
.feedmachine-dispatch__intro h3,
.feedmachine-dispatch__intro p {
  margin: 0;
}
.feedmachine-dispatch__intro p {
  color: var(--usx-color-on-surface-muted);
  font-size: var(--usx-font-size-sm);
}
.feedmachine-dispatch__actions,
.feedmachine-dispatch__lookup {
  display: flex;
  flex-wrap: wrap;
  align-items: end;
  gap: var(--usx-spacing-xs);
  min-width: 0;
}
.feedmachine-dispatch__actions .usx-btn,
.feedmachine-dispatch__lookup .usx-btn {
  margin: 0;
}
.feedmachine-dispatch__lookup label {
  display: grid;
  gap: var(--usx-spacing-xs);
  flex: 1 1 14rem;
  min-width: 0;
  margin: 0;
}
.feedmachine-dispatch__lookup input {
  box-sizing: border-box;
  width: 100%;
  min-width: 0;
  min-height: max(44px, var(--usx-touch-min));
  margin: 0;
}
.feedmachine-dispatch__list {
  display: grid;
  gap: var(--usx-spacing-sm);
  min-width: 0;
}
.feedmachine-dispatch__list--cards {
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 16rem), 1fr));
}
.feedmachine-dispatch__card {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: var(--usx-spacing-sm);
  min-width: 0;
  padding: var(--usx-card-padding);
  border: var(--usx-border-width) solid var(--usx-color-border);
  border-radius: var(--usx-radius-md);
  background: var(--usx-color-surface-variant);
}
.feedmachine-dispatch__copy {
  display: grid;
  gap: var(--usx-spacing-xs);
  flex: 1 1 12rem;
  min-width: 0;
}
.feedmachine-dispatch__copy strong,
.feedmachine-dispatch__copy span {
  overflow-wrap: anywhere;
}
.feedmachine-dispatch__copy span {
  color: var(--usx-color-on-surface-muted);
  font-size: var(--usx-font-size-sm);
}
.feedmachine-dispatch__card .usx-btn {
  margin: 0;
}
</style>
