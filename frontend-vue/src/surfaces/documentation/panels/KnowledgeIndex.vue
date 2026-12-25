<template>
  <section class="knowledge-index usx-prose usx-prose--full" aria-labelledby="wiki-library-title">
    <header class="knowledge-index__header">
      <p class="knowledge-index__eyebrow">Knowledge index</p>
      <h1 id="wiki-library-title" tabindex="-1">Global Knowledge</h1>
      <p class="knowledge-index__lede">
        A calm, offline reference library. Layer 0 canon lives in
        <code>{{ vaultPaths.effective.public }}/global-knowledge</code>; personal and shared overlays
        resolve above it without changing the source.
      </p>
      <div class="usx-frontmatter-card" aria-label="Knowledge index summary">
        <span class="usx-frontmatter-chip"><strong>{{ topics.length }}</strong> {{ topics.length === 1 ? "topic" : "topics" }}</span>
        <span class="usx-frontmatter-chip"><strong>{{ totalDocuments }}</strong> {{ totalDocuments === 1 ? "document" : "documents" }}</span>
        <span class="usx-frontmatter-chip">Layer 0 canon</span>
        <span class="usx-frontmatter-chip">100% offline</span>
      </div>
    </header>

    <div class="knowledge-index__actions" aria-label="Knowledge index actions">
      <button type="button" class="usx-btn usx-btn--primary" @click="emit('search')">
        <UIcon name="search" aria-hidden="true" /> Search the library
      </button>
      <button type="button" class="usx-btn wiki-index-browse" @click="emit('browse')">
        <UIcon name="folder_open" aria-hidden="true" /> Browse files
      </button>
      <button type="button" class="usx-btn" :disabled="loading" @click="emit('refresh')">
        <UIcon :name="loading ? 'sync' : 'refresh'" aria-hidden="true" />
        {{ loading ? "Refreshing…" : "Refresh" }}
      </button>
      <button v-if="advanced" type="button" class="usx-btn" @click="emit('federation')">
        <UIcon name="hub" aria-hidden="true" /> Knowledge layers
      </button>
    </div>

    <p v-if="loading" class="knowledge-index__status" role="status">Loading library…</p>
    <p v-else-if="error" class="knowledge-index__status knowledge-index__status--error" role="alert">{{ error }}</p>

    <template v-else>
      <section class="knowledge-index__layers" aria-labelledby="knowledge-layers-title">
        <h2 id="knowledge-layers-title">Layers</h2>
        <div class="knowledge-layer-grid">
          <article v-for="layer in layers" :key="layer.id" class="knowledge-layer-card">
            <span class="knowledge-layer-card__icon"><UIcon :name="layer.icon" aria-hidden="true" /></span>
            <div class="knowledge-layer-card__body">
              <h3>{{ layer.title }}</h3>
              <p>{{ layer.path }}</p>
            </div>
            <span class="knowledge-layer-card__count">{{ layer.count }}</span>
            <button type="button" class="usx-btn" @click="emit('search', layer.zone)">
              Search {{ layer.short }}
            </button>
          </article>
        </div>
      </section>

      <section v-if="libraries.length" aria-labelledby="public-libraries-title">
        <h2 id="public-libraries-title">Public libraries</h2>
        <p>
          Published on the home network{{ host ? ` (${host})` : "" }}.
          Published-cloud libraries are mirrored locally and stay readable offline;
          local-only libraries never leave the home network.
        </p>
        <div class="knowledge-index__actions" role="group" aria-label="Filter libraries by tier">
          <button v-for="option in TIER_FILTERS" :key="option.id" type="button" class="usx-btn"
            :aria-pressed="tierFilter === option.id" @click="tierFilter = option.id">
            {{ option.label }}
          </button>
        </div>
        <ul class="knowledge-library-list">
          <li v-for="library in visibleLibraries" :key="library.id" class="knowledge-library-card">
            <div class="knowledge-library-card__body">
              <h3>{{ library.name }}</h3>
              <p>
                <span class="usx-frontmatter-chip">{{ library.tier_label || library.tier }}</span>
                <span class="usx-frontmatter-chip">{{ library.documents }} {{ library.kind === "depot-installers" ? "items" : "documents" }}</span>
                <span class="usx-frontmatter-chip">read-only · {{ library.owner }}</span>
                <span v-if="library.mirror_receipt" class="usx-frontmatter-chip">
                  mirror receipt {{ library.mirror_receipt.synced_at }} · {{ library.mirror_receipt.manifest }}
                </span>
                <span v-else class="usx-frontmatter-chip">no mirror receipt yet</span>
              </p>
              <p v-if="library.shelves?.length">
                Shelves: {{ library.shelves.map((shelf) => `${shelf.name} (${shelf.items})`).join(" · ") }}
              </p>
              <p v-if="library.published_url"><code>{{ library.published_url }}</code></p>
              <p v-if="library.funnel_url">Funnel: <code>{{ library.funnel_url }}</code></p>
              <p v-else>Local only — no published cloud URL.</p>
            </div>
            <div class="knowledge-library-card__actions">
              <button v-if="library.article" type="button" class="usx-btn"
                @click="emit('openLibrary', library)">Open</button>
              <button v-if="library.published_url" type="button" class="usx-btn"
                @click="copyUrl(library.published_url)">
                {{ copied === library.published_url ? "Copied" : "Copy published URL" }}
              </button>
              <button type="button" class="usx-btn" @click="recordReceipt(library)">
                Record mirror receipt
              </button>
            </div>
          </li>
        </ul>
        <p v-if="receiptNote" role="status">{{ receiptNote }}</p>
      </section>

      <section aria-labelledby="knowledge-topics-title">
        <h2 id="knowledge-topics-title">Topics</h2>
        <p v-if="!topics.length">
          The Global Knowledge collection is unavailable. Check the library in Public and refresh.
        </p>
        <ul v-else class="doc-card-grid">
          <li v-for="topic in topics" :key="topic.path">
            <DocCard
              :title="topic.name"
              :icon="topicIcon(topic.name)"
              :meta="`${topic.count} ${topic.count === 1 ? 'document' : 'documents'}`"
              :hint="topic.overviewPath ? 'Read the topic overview' : 'Browse the topic'"
              @open="emit('openTopic', topic)"
            />
          </li>
        </ul>
      </section>

      <section v-if="rootDocuments.length" aria-labelledby="knowledge-guides-title">
        <h2 id="knowledge-guides-title">Guides &amp; standards</h2>
        <ul class="doc-card-grid">
          <li v-for="doc in rootDocuments" :key="doc.path">
            <DocCard :title="doc.title || doc.name" icon="description" @open="emit('openDocument', doc)" />
          </li>
        </ul>
      </section>
    </template>
  </section>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from "vue";
import UIcon from "../../../skills/atoms/UIcon.vue";
import DocCard from "./DocCard.vue";
import { useVaultPathsStore } from "../../../stores/vaultPaths";
import type {
  KnowledgeDocumentView,
  KnowledgeLayerCounts,
  PublicLibraryView,
  KnowledgeTopicView,
} from "../documentationNav";

const props = withDefaults(defineProps<{
  libraries?: PublicLibraryView[];
  host?: string;
  topics: KnowledgeTopicView[];
  rootDocuments: KnowledgeDocumentView[];
  layerCounts: KnowledgeLayerCounts;
  totalDocuments: number;
  loading: boolean;
  error: string;
  advanced: boolean;
}>(), { libraries: () => [], host: "" });

const emit = defineEmits<{
  (event: "openTopic", topic: KnowledgeTopicView): void;
  (event: "openDocument", doc: KnowledgeDocumentView): void;
  (event: "search", zone?: "all" | "personal" | "public" | "shared"): void;
  (event: "browse"): void;
  (event: "refresh"): void;
  (event: "federation"): void;
  (event: "openLibrary", library: PublicLibraryView): void;
}>();

const TIER_FILTERS = [
  { id: "all", label: "All tiers" },
  { id: "published-cloud", label: "Published · mirrored locally" },
  { id: "local-only", label: "Local only" },
];
const tierFilter = ref("all");
const copied = ref("");
const receiptNote = ref("");
const visibleLibraries = computed(() =>
  props.libraries.filter((library) => tierFilter.value === "all" || library.tier === tierFilter.value));
async function copyUrl(url: string) {
  try { await navigator.clipboard.writeText(url); copied.value = url; } catch { copied.value = ""; }
}
async function recordReceipt(library: PublicLibraryView) {
  try {
    const res = await fetch(`/api/docs/wiki/libraries/${encodeURIComponent(library.id)}/mirror-receipt`, { method: "POST" });
    const data = await res.json();
    receiptNote.value = res.ok
      ? `Mirror receipt recorded for ${library.name}: ${data.documents} documents, manifest ${data.manifest}, offline-ready ${data.offline_ready ? "yes" : "no"}.`
      : data.error || "Mirror receipt failed";
  } catch { receiptNote.value = "Mirror receipt failed"; }
}

const vaultPaths = useVaultPathsStore();
onMounted(() => void vaultPaths.load());

const layers = computed(() => [
  {
    id: "personal",
    title: "Personal Vault",
    short: "personal",
    path: vaultPaths.effective.user,
    zone: "personal" as const,
    icon: "person",
    count: props.layerCounts.personal,
  },
  {
    id: "shared",
    title: "Shared Vaults",
    short: "shared",
    path: vaultPaths.effective.shared,
    zone: "shared" as const,
    icon: "groups",
    count: props.layerCounts.shared,
  },
  {
    id: "public",
    title: "Public Canon",
    short: "canon",
    path: `${vaultPaths.effective.public}/global-knowledge`,
    zone: "public" as const,
    icon: "verified",
    count: props.layerCounts.public,
  },
]);

const TOPIC_ICONS: Record<string, string> = {
  communication: "forum",
  datasets: "database",
  fire: "local_fire_department",
  food: "restaurant",
  learn: "school",
  making: "construction",
  medical: "medical_services",
  navigation: "explore",
  reference: "menu_book",
  research: "science",
  shelter: "home",
  skills: "handyman",
  standards: "rule",
  survival: "forest",
  tech: "memory",
  water: "water_drop",
  wellbeing: "self_improvement",
};

function topicIcon(name: string): string {
  return TOPIC_ICONS[name.toLocaleLowerCase()] ?? "folder";
}
</script>

<style scoped>
.knowledge-index {
  display: flex;
  flex-direction: column;
  gap: var(--usx-spacing-xl);
  box-sizing: border-box;
  inline-size: min(100%, 96rem);
  margin-inline: auto;
  padding: clamp(var(--usx-spacing-md), 3vw, var(--usx-spacing-2xl));
}

.knowledge-index__header,
.knowledge-index__lede {
  max-inline-size: var(--usx-prose-width);
}

.knowledge-index__eyebrow {
  margin: 0 0 var(--usx-spacing-xs);
  color: var(--usx-color-on-surface-muted);
  font-family: var(--usx-font-family-sans);
  font-size: var(--usx-font-size-xs);
  font-weight: var(--usx-font-weight-semibold);
  letter-spacing: var(--usx-letter-spacing-wide);
  text-transform: uppercase;
}

.knowledge-index__header h1 {
  margin-block-start: 0;
}

.knowledge-index__lede {
  font-size: var(--usx-font-size-base);
}

.knowledge-index__actions {
  display: flex;
  flex-wrap: wrap;
  gap: var(--usx-spacing-sm);
}

.knowledge-index__status {
  margin: 0;
  color: var(--usx-color-on-surface-muted);
  font-family: var(--usx-font-family-sans);
  font-size: var(--usx-font-size-sm);
}

.knowledge-index__status--error {
  color: var(--usx-color-danger);
}

.knowledge-layer-grid,
.knowledge-topic-grid,
.knowledge-doc-list {
  list-style: none;
  margin: 0;
  padding: 0;
}

.knowledge-layer-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 16rem), 1fr));
  gap: var(--usx-spacing-md);
}

.knowledge-layer-card {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: var(--usx-spacing-sm);
  padding: var(--usx-spacing-md);
  border: var(--usx-border-width) solid var(--usx-color-border);
  border-radius: var(--usx-radius-md);
  background: var(--usx-color-surface);
  font-family: var(--usx-font-family-sans);
}

.knowledge-layer-card__icon,
.knowledge-topic-card__icon {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  flex: 0 0 auto;
  inline-size: var(--usx-touch-min);
  block-size: var(--usx-touch-min);
  border-radius: var(--usx-radius-sm);
  background: var(--usx-color-surface-variant);
  color: var(--usx-color-primary);
  font-size: var(--usx-icon-size-lg);
}

.knowledge-layer-card__body {
  flex: 1;
  min-inline-size: 8rem;
}

.knowledge-layer-card h3 {
  margin: 0;
  font-size: var(--usx-font-size-base);
}

.knowledge-layer-card p {
  margin: 0;
  color: var(--usx-color-on-surface-muted);
  font-family: var(--usx-font-family-mono);
  font-size: var(--usx-font-size-xs);
}

.knowledge-layer-card__count {
  color: var(--usx-color-on-surface-muted);
  font-size: var(--usx-font-size-sm);
  font-variant-numeric: tabular-nums;
}

.knowledge-layer-card .usx-btn {
  flex-basis: 100%;
  justify-content: flex-start;
}

.knowledge-topic-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(min(100%, 15rem), 1fr));
  gap: var(--usx-spacing-sm);
  margin-block-start: var(--usx-spacing-sm);
}

.knowledge-topic-card {
  display: flex;
  align-items: flex-start;
  gap: var(--usx-spacing-sm);
  inline-size: 100%;
  block-size: 100%;
  padding: var(--usx-spacing-md);
  border: var(--usx-border-width) solid var(--usx-color-border);
  border-radius: var(--usx-radius-md);
  background: var(--usx-color-surface);
  color: var(--usx-color-on-surface);
  cursor: pointer;
  text-align: start;
  font-family: var(--usx-font-family-sans);
  transition:
    border-color var(--usx-transition-fast),
    background var(--usx-transition-fast);
}

.knowledge-topic-card:hover,
.knowledge-topic-card:focus-visible {
  border-color: var(--usx-color-primary);
  background: var(--usx-color-surface-hover);
}

.knowledge-topic-card__body {
  display: flex;
  flex-direction: column;
  gap: var(--usx-spacing-xs);
  min-inline-size: 0;
}

.knowledge-topic-card__title {
  font-size: var(--usx-font-size-base);
  font-weight: var(--usx-font-weight-semibold);
}

.knowledge-topic-card__meta {
  color: var(--usx-color-on-surface-muted);
  font-size: var(--usx-font-size-xs);
}

.knowledge-topic-card__hint {
  color: var(--usx-color-primary);
  font-size: var(--usx-font-size-xs);
}

.knowledge-doc-list {
  display: flex;
  flex-wrap: wrap;
  gap: var(--usx-spacing-sm);
}

.knowledge-doc-list .usx-btn {
  justify-content: flex-start;
}
.knowledge-library-list { list-style: none; margin: var(--usx-spacing-sm) 0 0; padding: 0; display: flex; flex-direction: column; gap: var(--usx-spacing-sm); }
.knowledge-library-card { display: flex; flex-wrap: wrap; align-items: start; justify-content: space-between; gap: var(--usx-spacing-md); padding: var(--usx-spacing-md); border: var(--usx-border-width) solid var(--usx-color-border); border-radius: var(--usx-radius-md); background: var(--usx-color-surface); font-family: var(--usx-font-family-sans); }
.knowledge-library-card__body { flex: 1; min-inline-size: 16rem; }
.knowledge-library-card__body h3 { margin-block: 0 var(--usx-spacing-xs); }
.knowledge-library-card__body p { display: flex; flex-wrap: wrap; gap: var(--usx-spacing-xs); color: var(--usx-color-on-surface-muted); font-size: var(--usx-font-size-sm); overflow-wrap: anywhere; }
.knowledge-library-card__actions { display: flex; flex-wrap: wrap; gap: var(--usx-spacing-sm); }
</style>
