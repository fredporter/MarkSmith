<template>
  <DocumentationSidebar
    v-if="docsTab"
    :groups="docs.groups"
    :active="docs.selection"
    :outline="docs.outline"
    :loading="docs.treeLoading"
    :error="docs.treeError"
    @overview="openDocsOverview"
    @select="openDocumentation"
    :slides="docs.docsMode === 'slides' ? docs.docsSlides : null"
    :slide-index="docs.docsSlide"
    @outline="docs.requestOutline"
    @refresh="docs.ensureTree(true)"
    @slide="docs.docsSlide = $event"
  />
  <aside v-else class="docs-sidebar" aria-label="Reader contents">
    <div class="docs-sidebar__head">
      <label class="docs-sidebar__filter">
        <UIcon name="search" aria-hidden="true" />
        <input
          v-model="filter"
          type="search"
          placeholder="Filter documents"
          aria-label="Filter documents"
        />
      </label>
      <button
        type="button"
        class="usx-btn"
        aria-label="Refresh reader contents"
        title="Refresh reader contents"
        :disabled="loading"
        @click="loadContents"
      >
        <UIcon :name="loading ? 'sync' : 'refresh'" aria-hidden="true" />
      </button>
    </div>
    <nav class="docs-sidebar__nav" aria-label="Index">
      <button
        type="button"
        class="docs-nav__home"
        :class="{ 'docs-nav__home--active': !route.query.article && !route.query.topic }"
        @click="openKnowledgeIndex"
      >
        <UIcon name="library_books" aria-hidden="true" />
        <span>Global Knowledge</span>
      </button>
      <p v-if="error" class="docs-sidebar__empty" role="alert">{{ error }}</p>
      <p v-else-if="loading && !topics.length" class="docs-sidebar__empty" role="status">Loading index…</p>
      <p v-else-if="!topics.length && !rootDocuments.length" class="docs-sidebar__empty">No indexed Markdown files</p>
      <section v-for="topic in visibleTopics" :key="topic.path" class="docs-sidebar__group">
        <button
          type="button"
          class="docs-nav__home"
          :class="{ 'docs-nav__home--active': activeTopic === topic.path }"
          @click="openTopic(topic.path)"
        >
          <UIcon name="folder" aria-hidden="true" />
          <span>{{ topic.name }}</span>
        </button>
        <ul class="docs-nav__list docs-nav__list--root">
          <li v-for="document in topic.documents" :key="document.path">
            <button
              type="button"
              class="docs-nav__link"
              :class="{ 'docs-nav__link--active': route.query.article === document.path }"
              :aria-current="route.query.article === document.path ? 'page' : undefined"
              @click="openArticle(document.source, document.path)"
            >
              <UIcon name="description" aria-hidden="true" />
              <span>{{ document.title || document.name }}</span>
            </button>
          </li>
        </ul>
      </section>
      <section v-if="visibleRootDocuments.length" class="docs-sidebar__group">
        <h2 class="docs-sidebar__group-title">Documents</h2>
        <ul class="docs-nav__list docs-nav__list--root">
          <li v-for="document in visibleRootDocuments" :key="document.path">
            <button
              type="button"
              class="docs-nav__link"
              :class="{ 'docs-nav__link--active': route.query.article === document.path }"
              @click="openArticle(document.source, document.path)"
            >
              <UIcon name="description" aria-hidden="true" />
              <span>{{ document.title || document.name }}</span>
            </button>
          </li>
        </ul>
      </section>
    </nav>
  </aside>
</template>

<script setup lang="ts">
import { computed, onMounted, ref, watch } from "vue";
import { useRoute, useRouter } from "vue-router";
import UIcon from "../atoms/UIcon.vue";
import DocumentationSidebar from "../../surfaces/documentation/panels/DocumentationSidebar.vue";
import { useDocumentationLibraryStore } from "../../stores/documentationLibrary";
import { useShellStore } from "../../stores/shell";
import type { DocumentationSelection, DocumentationTreeItem, DocumentationVault } from "../../surfaces/documentation/documentationNav";

const route = useRoute();
const router = useRouter();
const docs = useDocumentationLibraryStore();
const shell = useShellStore();
const filter = ref("");
const loading = ref(false);
const error = ref("");
const vaults = ref<DocumentationVault[]>([]);

const docsTab = computed(() =>
  ["/documentation", "/docs"].includes(route.path) && String(route.query.tab || "") === "udos",
);

const libraryEntries = computed(() =>
  vaults.value
    .find((vault) => vault.source === "public" || vault.id === "public")
    ?.items.find((item) => item.is_dir && item.path === "global-knowledge")
    ?.children ?? [],
);

function topicDocuments(items: DocumentationTreeItem[]): DocumentationTreeItem[] {
  return items.flatMap((item) => (item.is_dir ? topicDocuments(item.children ?? []) : [item]));
}

const topics = computed(() =>
  libraryEntries.value.filter((item) => item.is_dir).map((item) => ({
    name: item.name,
    path: item.path,
    documents: topicDocuments(item.children ?? []),
    overview: item.children?.find((child) => !child.is_dir && /^index\.md$/i.test(child.name))
      ?? item.children?.find((child) => !child.is_dir && /^readme\.md$/i.test(child.name)),
  })),
);

const rootDocuments = computed(() => libraryEntries.value.filter((item) => !item.is_dir));

const query = computed(() => filter.value.trim().toLocaleLowerCase());

function matchesDocument(document: DocumentationTreeItem) {
  if (!query.value) return true;
  return `${document.title ?? ""} ${document.name} ${document.path}`.toLocaleLowerCase().includes(query.value);
}

const visibleTopics = computed(() =>
  topics.value
    .map((topic) => ({
      ...topic,
      documents: topic.documents.filter(matchesDocument),
    }))
    .filter((topic) => !query.value || topic.name.toLocaleLowerCase().includes(query.value) || topic.documents.length),
);

const visibleRootDocuments = computed(() => rootDocuments.value.filter(matchesDocument));

const activeTopic = computed(() => {
  const article = String(route.query.article || "");
  if (article) return topics.value.find((topic) => article.startsWith(`${topic.path}/`))?.path || "";
  return String(route.query.topic || "");
});

async function loadContents() {
  if (docsTab.value) {
    await docs.ensureTree(true);
    return;
  }
  loading.value = true;
  error.value = "";
  try {
    const res = await fetch("/api/docs/wiki/tree");
    if (!res.ok) throw new Error(`Index returned ${res.status}`);
    const data = await res.json();
    vaults.value = data.vaults ?? [];
  } catch {
    vaults.value = [];
    error.value = "Reader contents are unavailable. Refresh to retry.";
  } finally {
    loading.value = false;
  }
}

async function openKnowledgeIndex() {
  await router.push({ path: "/documentation", query: { tab: "wiki" } });
}

async function openTopic(path: string) {
  const topic = topics.value.find((item) => item.path === path);
  if (topic?.overview) {
    await openArticle(topic.overview.source, topic.overview.path);
    return;
  }
  await router.push({ path: "/documentation", query: { tab: "wiki", topic: path } });
}

async function openArticle(source: string, path: string) {
  await router.push({
    path: "/documentation",
    query: { tab: "wiki", source, article: path },
  });
}

async function openDocsOverview() {
  docs.openOverview();
  shell.setSidebarOpen(true);
  await router.push({ path: "/documentation", query: { tab: "udos" } });
}

async function openDocumentation(selection: DocumentationSelection) {
  await docs.openDocument(selection);
  shell.setSidebarOpen(true);
  await router.push({
    path: "/documentation",
    query: { tab: "udos", source: selection.source, path: selection.path },
  });
}

watch(docsTab, () => {
  void loadContents();
});

onMounted(() => {
  void loadContents();
});
</script>

<style scoped>
.docs-sidebar {
  display: flex;
  flex-direction: column;
  flex: 1;
  min-width: 0;
  min-height: 0;
  overflow-y: auto;
  background: var(--usx-color-surface);
  font-family: var(--usx-font-family-sans);
  font-size: var(--usx-font-size-sm);
}

.docs-sidebar__head {
  display: flex;
  align-items: center;
  gap: var(--usx-spacing-xs);
  padding: var(--usx-spacing-sm);
  border-block-end: var(--usx-border-width) solid var(--usx-color-border);
  position: sticky;
  top: 0;
  z-index: 1;
  background: var(--usx-color-surface);
}

.docs-sidebar__filter {
  display: flex;
  align-items: center;
  gap: var(--usx-spacing-xs);
  flex: 1;
  min-width: 0;
  min-height: var(--usx-control-height);
  padding-inline: var(--usx-spacing-sm);
  border: 0;
  border-radius: var(--usx-radius-sm);
  background: var(--usx-color-background);
  color: var(--usx-color-on-surface-muted);
}

.docs-sidebar__filter :deep(.u-icon) {
  width: var(--usx-icon-size);
  height: var(--usx-icon-size);
  font-size: var(--usx-icon-size);
}

.docs-sidebar__filter input {
  inline-size: 100%;
  min-width: 0;
  height: var(--usx-control-height);
  margin: 0;
  padding: 0;
  border: 0;
  background: transparent;
  color: var(--usx-color-on-surface);
  font: inherit;
}

.docs-sidebar__filter input:focus-visible {
  outline: none;
}

.docs-sidebar__head .usx-btn {
  width: var(--usx-control-height);
  height: var(--usx-control-height);
}

.docs-sidebar__nav {
  padding: var(--usx-spacing-sm);
}

.docs-nav__home {
  display: flex;
  align-items: center;
  gap: var(--usx-spacing-xs);
  inline-size: 100%;
  min-height: var(--usx-touch-min);
  padding: var(--usx-spacing-xs) var(--usx-spacing-sm);
  border: 0;
  border-radius: var(--usx-radius-sm);
  background: transparent;
  color: var(--usx-color-on-surface);
  font: inherit;
  font-weight: var(--usx-font-weight-semibold);
  text-align: start;
  cursor: pointer;
}

.docs-nav__home:hover,
.docs-nav__home--active {
  background: var(--usx-color-surface-variant);
  color: var(--usx-color-primary);
}

.docs-sidebar__group {
  margin-block-start: var(--usx-spacing-md);
}

.docs-sidebar__group-title {
  margin: 0 0 var(--usx-spacing-xs);
  padding-inline: var(--usx-spacing-sm);
  color: var(--usx-color-on-surface-muted);
  font-size: var(--usx-font-size-xs);
  font-weight: var(--usx-font-weight-semibold);
  letter-spacing: var(--usx-letter-spacing-wide);
  text-transform: uppercase;
}

.docs-nav__list {
  list-style: none;
  margin: 0;
  padding: 0;
}

.docs-sidebar__empty {
  margin: var(--usx-spacing-sm);
  color: var(--usx-color-on-surface-muted);
  font-size: var(--usx-font-size-sm);
}

.docs-nav__link {
  display: flex;
  align-items: center;
  gap: var(--usx-spacing-xs);
  inline-size: 100%;
  min-height: var(--usx-touch-min);
  padding: var(--usx-spacing-xs) var(--usx-spacing-sm);
  border: 0;
  border-radius: var(--usx-radius-sm);
  background: transparent;
  color: var(--usx-color-on-surface);
  font: inherit;
  text-align: start;
  cursor: pointer;
}

.docs-nav__link:hover,
.docs-nav__link--active {
  background: var(--usx-color-surface-variant);
  color: var(--usx-color-primary);
}
</style>
