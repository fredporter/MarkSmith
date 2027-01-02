<template>
  <aside
    ref="drawer"
    class="doc-sidepanel"
    :class="{ 'doc-sidepanel--fullscreen': fullscreen, 'doc-sidepanel--inline': inline }"
    role="region"
    aria-label="Reading view"
  >
    <div class="doc-sidepanel__bar">
      <button class="usx-btn" aria-label="Return to library" @click="emit('close')">
        <UIcon name="library_books" />
      </button>
      <span class="doc-sidepanel__title">{{ doc.title }}</span>
      <ReaderToolbar
        v-if="!doc.listing && doc.format !== 'code'"
        :mode="readerMode"
        :slide-index="slideIndexValue"
        :slide-count="readerSlides.length"
        @update:mode="setReaderMode"
        @update:slide-index="setSlideIndex"
      />
      <button
        v-if="hasProperties && readerMode !== 'slides'"
        class="usx-btn"
        :aria-pressed="showProperties"
        aria-label="Document properties"
        title="Show or hide document properties"
        @click="showProperties = !showProperties"
      >
        <UIcon name="label" />
      </button>
      <button
        v-if="hasContents && readerMode !== 'slides'"
        class="usx-btn"
        :aria-pressed="showContents"
        aria-label="Table of contents"
        title="Show or hide table of contents"
        @click="showContents = !showContents"
      >
        <UIcon name="format_list_bulleted" />
      </button>
      <button
        v-if="canEdit"
        class="usx-btn"
        aria-label="Open in Editor"
        title="Open in Editor"
        @click="emit('edit')"
      >
        <UIcon name="edit_note" />
      </button>
      <button
        ref="fullscreenButton"
        class="usx-btn"
        :aria-label="fullscreen ? 'Exit full screen' : 'Full screen'"
        :aria-pressed="fullscreen"
        @click="fullscreen = !fullscreen"
      >
        <UIcon :name="fullscreen ? 'fullscreen_exit' : 'fullscreen'" />
      </button>
      <button class="usx-btn doc-sidepanel__close" aria-label="Close" title="Close" @click="emit('close')">
        <UIcon name="close" />
      </button>
    </div>

    <nav v-if="fullscreen && queue.length && readerMode !== 'slides'" class="doc-sidepanel__library" aria-label="Library">
      <button
        v-for="(item, index) in queue"
        :key="`${item.source || ''}:${item.path}`"
        type="button"
        class="usx-btn"
        :aria-current="index === position ? 'page' : undefined"
        @click="emit('navigate', index - position)"
      >
        {{ item.title || item.name }}
      </button>
    </nav>

    <nav class="reading-location" aria-label="Reading location">
      <span>{{ sourceLabel }} / {{ doc.path }}</span>
      <div v-if="readerMode !== 'slides'">
        <button
          class="usx-btn"
          aria-label="Previous document"
          :disabled="position <= 0 || loading"
          @click="emit('navigate', -1)"
        >
          <UIcon name="chevron_left" />
        </button>
        <span v-if="position >= 0">{{ position + 1 }} of {{ queue.length }}</span>
        <button
          class="usx-btn"
          aria-label="Next document"
          :disabled="position < 0 || position >= queue.length - 1 || loading"
          @click="emit('navigate', 1)"
        >
          <UIcon name="chevron_right" />
        </button>
        <button
          v-if="parentPath && allowFolderNavigation"
          class="usx-btn"
          @click="emit('openItem', { name: 'Contents', path: parentPath, is_dir: true })"
        >
          Up one folder
        </button>
      </div>
    </nav>

    <div ref="readerBody" class="doc-sidepanel__body">
      <div v-if="loading" class="doc-loading">
        <UIcon name="sync" /> Loading...
      </div>
      <div v-else-if="doc.listing" class="doc-sidepanel__listing">
        <div
          v-for="item in doc.listing"
          :key="item.path"
          class="doc-sidepanel__row"
          role="button"
          tabindex="0"
          @click="emit('openItem', item)"
          @keydown.enter="emit('openItem', item)"
        >
          <UIcon :name="item.is_dir ? 'folder' : 'description'" />
          <span class="doc-sidepanel__row-name">{{ item.name }}</span>
        </div>
        <div v-if="doc.listing.length === 0" class="doc-empty">Empty folder.</div>
      </div>
      <div v-else-if="doc.format === 'code'" class="doc-sidepanel__source usx-prose usx-prose--full">
        <pre><code :data-language="doc.language">{{ doc.content }}</code></pre>
      </div>
      <DocumentRenderer
        v-else
        ref="renderer"
        :content="doc.content"
        :filename="doc.path"
        :extract-headings="true"
        :neutralize-external-links="true"
        :hydrate-diagrams="true"
        :fullscreen="fullscreen"
        :reader-mode="readerMode"
        :slide-index="slideIndexValue"
        @navigate="onOpenRelative"
      >
        <template #header="{ frontmatter }">
          <DocumentProperties v-if="showProperties && Object.keys(frontmatter).length" :frontmatter="frontmatter" />
          <nav v-if="showContents && contents.length > 2" class="reading-contents" aria-label="Document contents">
            <button
              v-for="heading in contents"
              :key="heading.id"
              class="usx-btn"
              :class="`reading-contents__item--l${heading.level}`"
              @click="renderer?.scrollToHeading(heading.id)"
            >
              {{ heading.text }}
            </button>
          </nav>
        </template>
      </DocumentRenderer>
    </div>
  </aside>
</template>

<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from "vue";
import DocumentRenderer from "../organisms/DocumentRenderer.vue";
import DocumentProperties from "./DocumentProperties.vue";
import UIcon from "../atoms/UIcon.vue";
import type {
  ReaderDocument,
  ReaderListingItem,
  ReaderReference,
} from "./readerDocument";
import { containReaderKeys, parseReadingDocument } from "../../utils/readingDocument";
import ReaderToolbar from "./ReaderToolbar.vue";
import { clampSlideIndex, parseReaderControls, splitReaderSlides, type ReaderMode } from "../../utils/readerSlides";

const props = withDefaults(
  defineProps<{
    doc: ReaderDocument;
    queue?: ReaderReference[];
    position?: number;
    sourceLabel?: string;
    loading?: boolean;
    allowFolderNavigation?: boolean;
    canEdit?: boolean;
    /** Inline = the LHS reader pane beside a sidebar index, not a
        fixed right drawer (docs/USX-READER-MODES.md). */
    inline?: boolean;
    mode?: ReaderMode;
    slideIndex?: number;
  }>(),
  {
    queue: () => [],
    position: -1,
    sourceLabel: "",
    loading: false,
    allowFolderNavigation: true,
    canEdit: false,
    inline: false,
    mode: undefined,
    slideIndex: undefined,
  },
);

const emit = defineEmits<{
  (event: "close"): void;
  (event: "navigate", offset: number): void;
  (event: "openItem", item: ReaderListingItem): void;
  (event: "openRelative", href: string): void;
  (event: "edit"): void;
  (event: "update:mode", mode: ReaderMode): void;
  (event: "update:slideIndex", index: number): void;
  (event: "slides", slides: { title: string }[]): void;
}>();

const drawer = ref<HTMLElement | null>(null);
const readerBody = ref<HTMLElement | null>(null);
const fullscreenButton = ref<HTMLElement | null>(null);
const renderer = ref<InstanceType<typeof DocumentRenderer> | null>(null);
const fullscreen = ref(false);
const internalMode = ref<ReaderMode>("document");
const internalSlide = ref(0);
const readerMode = computed(() => props.mode ?? internalMode.value);
const readerSlides = computed(() =>
  splitReaderSlides(parseReadingDocument(props.doc.content || "").body.replace(/^\s*#\s+[^\r\n]+/, ""), props.doc.title, parseReaderControls(props.doc.content || "")),
);
const slideIndexValue = computed(() =>
  clampSlideIndex(props.slideIndex ?? internalSlide.value, readerSlides.value.length),
);
function setReaderMode(mode: ReaderMode) {
  internalMode.value = mode;
  if (mode === "slides") setSlideIndex(0);
  emit("update:mode", mode);
}
function setSlideIndex(index: number) {
  const clamped = clampSlideIndex(index, readerSlides.value.length);
  internalSlide.value = clamped;
  emit("update:slideIndex", clamped);
}
watch(readerSlides, (slides) => emit("slides", slides.map(({ title }) => ({ title }))), { immediate: true });
watch(() => props.doc.path, () => { internalSlide.value = 0; emit("update:slideIndex", 0); });
const showProperties = ref(false), showContents = ref(false);
const hasProperties = computed(() => Object.keys(renderer.value?.parsed?.frontmatter ?? {}).length > 0);
const hasContents = computed(() => (renderer.value?.headings?.length ?? 0) > 2);
const contents = computed(() => renderer.value?.headings ?? []);
const queue = computed(() => props.queue ?? []);
const position = computed(() => props.position ?? -1);
const parentPath = computed(() =>
  props.doc.path.includes("/")
    ? props.doc.path.slice(0, props.doc.path.lastIndexOf("/"))
    : "",
);

function onKeydown(event: KeyboardEvent) {
  containReaderKeys(event, drawer.value, fullscreen.value, () => {
    fullscreen.value = false;
    fullscreenButton.value?.focus();
  });
}

function onOpenRelative(href: string) {
  emit("openRelative", href);
}

watch(fullscreen, async () => {
  await nextTick();
  fullscreenButton.value?.focus();
});

watch(
  () => [props.doc.path, props.doc.title],
  async () => {
    await nextTick();
    readerBody.value?.scrollTo?.({ top: 0 });
  },
);

onMounted(() => document.addEventListener("keydown", onKeydown));
onBeforeUnmount(() => document.removeEventListener("keydown", onKeydown));
</script>

<style scoped>
.doc-sidepanel {
  position: fixed;
  top: var(--usx-topbar-height);
  right: 0;
  bottom: 0;
  width: min(480px, 100vw);
  display: flex;
  flex-direction: column;
  background: var(--usx-color-surface);
  border-left: var(--usx-border-width) solid var(--usx-color-border);
  box-shadow: var(--usx-shadow-lg);
  z-index: 1000;
}

.doc-sidepanel--inline {
  position: static;
  flex: 1;
  inline-size: auto;
  min-inline-size: 0;
  min-block-size: 0;
  border-left: 0;
  box-shadow: none;
}

.doc-sidepanel--fullscreen {
  inset: 0;
  width: 100%;
  max-width: none;
  border: 0;
}

.doc-sidepanel--fullscreen .doc-sidepanel__library {
  display: grid;
  align-content: start;
  gap: var(--usx-spacing-xs);
  padding: var(--usx-spacing-sm);
  border-bottom: var(--usx-border-width) solid var(--usx-color-border);
  max-block-size: 30vh;
  overflow: auto;
}

.doc-sidepanel__library .usx-btn {
  justify-content: flex-start;
  width: 100%;
  height: auto;
  min-height: var(--usx-control-height-sm);
  padding: var(--usx-spacing-xs) var(--usx-spacing-sm);
  text-align: start;
  white-space: normal;
}

@media (min-width: 48rem) {
  .doc-sidepanel--fullscreen {
    display: grid;
    grid-template-columns: var(--usx-reader-sidebar-width) minmax(0, 1fr);
    grid-template-rows: auto auto minmax(0, 1fr);
  }
  .doc-sidepanel--fullscreen .doc-sidepanel__bar,
  .doc-sidepanel--fullscreen .reading-location {
    grid-column: 1 / -1;
  }
  .doc-sidepanel--fullscreen .doc-sidepanel__library {
    grid-row: 3;
    max-block-size: none;
    border-bottom: 0;
    border-right: var(--usx-border-width) solid var(--usx-color-border);
  }
  .doc-sidepanel--fullscreen .doc-sidepanel__body {
    grid-row: 3;
  }
}

.doc-sidepanel__bar {
  display: flex;
  align-items: center;
  box-sizing: border-box;
  min-height: var(--usx-control-height);
  padding: var(--usx-toolbar-padding);
  gap: var(--usx-toolbar-gap);
  flex-wrap: wrap;
  flex-shrink: 0;
  border-bottom: var(--usx-border-width) solid var(--usx-color-border);
  font-family: var(--usx-font-family-sans);
}

.doc-sidepanel__bar button.usx-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  box-sizing: border-box;
  flex: 0 0 var(--usx-control-height);
  width: var(--usx-control-height);
  height: var(--usx-control-height);
  min-height: var(--usx-control-height);
  margin: 0;
  padding: 0;
  border: 0;
  box-shadow: none;
  background: transparent;
  color: var(--usx-color-on-surface-muted);
  border-radius: var(--usx-radius-sm);
}

.doc-sidepanel__bar button.usx-btn:hover {
  background: var(--usx-color-surface-variant);
  color: var(--usx-color-on-surface);
}

.doc-sidepanel__bar button.usx-btn:focus-visible {
  outline: var(--usx-border-width-thick) solid var(--usx-color-primary);
  outline-offset: 1px;
}

.doc-sidepanel__bar :deep(.u-icon) {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: var(--usx-icon-size);
  height: var(--usx-icon-size);
  font-size: var(--usx-icon-size);
  line-height: 1;
}

.doc-sidepanel__title {
  flex: 1;
  min-width: 0;
  overflow: hidden;
  white-space: nowrap;
  text-overflow: ellipsis;
  font-size: var(--usx-font-size-base);
  font-weight: var(--usx-font-weight-semibold);
  color: var(--usx-color-on-surface);
  line-height: var(--usx-line-height-tight);
}

.doc-sidepanel__close {
  color: var(--usx-color-on-surface-muted);
}

.reading-location {
  padding: var(--usx-spacing-xs) var(--usx-reader-padding-inline);
  border-bottom: var(--usx-border-width) solid var(--usx-color-border);
  font-family: var(--usx-font-family-sans);
  font-size: var(--usx-font-size-sm);
  overflow-wrap: anywhere;
}

.reading-location > div {
  display: flex;
  align-items: center;
  gap: var(--usx-spacing-xs);
}

.reading-location .usx-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  height: var(--usx-control-height-sm);
  min-height: var(--usx-control-height-sm);
  padding: 0 6px;
  margin: 0;
  border: 0;
  background: transparent;
  line-height: 1;
}

.doc-sidepanel__body {
  flex: 1;
  overflow-y: auto;
  padding: var(--usx-reader-padding-block) var(--usx-reader-padding-inline);
}

.doc-sidepanel__listing {
  display: flex;
  flex-direction: column;
  gap: var(--usx-spacing-xs);
}

.doc-sidepanel__row {
  display: flex;
  align-items: center;
  gap: var(--usx-spacing-sm);
  padding: var(--usx-spacing-sm) var(--usx-spacing-md);
  border-radius: var(--usx-radius-sm);
  font-size: var(--usx-font-size-sm);
  color: var(--usx-color-on-surface);
  cursor: pointer;
  min-height: var(--usx-touch-min);
}

.doc-sidepanel__row:hover {
  background: var(--usx-color-surface-variant);
}

.doc-sidepanel__row-name {
  flex: 1;
}

.doc-sidepanel__source {
  max-inline-size: none;
  margin: 0;
}

.doc-sidepanel__source pre {
  margin: 0;
  white-space: pre;
}

.doc-loading {
  display: flex;
  align-items: center;
  gap: var(--usx-spacing-sm);
  padding: var(--usx-spacing-md);
  color: var(--usx-color-on-surface-muted);
  font-size: var(--usx-font-size-sm);
}

.reading-contents {
  display: grid;
  justify-items: start;
  gap: var(--usx-spacing-xs);
  margin-bottom: var(--usx-spacing-lg);
  font-family: var(--usx-font-family-sans);
}

.reading-contents .usx-btn {
  text-align: left;
  padding: 0;
  border: 0;
  background: transparent;
  box-shadow: none;
  white-space: normal;
}

.reading-contents__item--l2 { padding-inline-start: var(--usx-spacing-md); }
.reading-contents__item--l3 { padding-inline-start: var(--usx-spacing-lg); }

.doc-empty {
  padding: var(--usx-spacing-xl);
  text-align: center;
  color: var(--usx-color-on-surface-muted);
  font-size: var(--usx-font-size-sm);
}
</style>
