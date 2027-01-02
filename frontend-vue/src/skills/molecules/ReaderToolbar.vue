<template>
  <!-- The one reader mode control (docs/USX-READER-MODES.md): Document
       and Slides, aligned identically in every reader toolbar. Slide
       pagination and the page count live here and nowhere else; the
       sidebar carries the index only. -->
  <div class="reader-toolbar" role="group" aria-label="Reader mode">
    <div class="reader-toolbar__modes">
      <button
        type="button"
        class="usx-btn reader-toolbar__mode"
        :aria-pressed="mode === 'document'"
        @click="emit('update:mode', 'document')"
      >
        <UIcon name="description" aria-hidden="true" />
        <span>Document</span>
      </button>
      <button
        type="button"
        class="usx-btn reader-toolbar__mode"
        :aria-pressed="mode === 'slides'"
        @click="emit('update:mode', 'slides')"
      >
        <UIcon name="slideshow" aria-hidden="true" />
        <span>Slides</span>
      </button>
    </div>
    <nav v-if="mode === 'slides'" class="reader-toolbar__pages" aria-label="Slide pagination">
      <button
        type="button"
        class="usx-btn reader-toolbar__page-btn"
        aria-label="Previous slide"
        :disabled="slideIndex <= 0"
        @click="emit('update:slideIndex', slideIndex - 1)"
      >
        <UIcon name="chevron_left" aria-hidden="true" />
      </button>
      <span class="reader-toolbar__count" aria-live="polite">
        Slide {{ slideCount ? slideIndex + 1 : 0 }} of {{ slideCount }}
      </span>
      <button
        type="button"
        class="usx-btn reader-toolbar__page-btn"
        aria-label="Next slide"
        :disabled="slideIndex >= slideCount - 1"
        @click="emit('update:slideIndex', slideIndex + 1)"
      >
        <UIcon name="chevron_right" aria-hidden="true" />
      </button>
    </nav>
  </div>
</template>

<script setup lang="ts">
import UIcon from "../atoms/UIcon.vue";
import type { ReaderMode } from "../../utils/readerSlides";

withDefaults(
  defineProps<{ mode: ReaderMode; slideIndex?: number; slideCount?: number }>(),
  { slideIndex: 0, slideCount: 0 },
);
const emit = defineEmits<{
  "update:mode": [mode: ReaderMode];
  "update:slideIndex": [index: number];
}>();
</script>

<style scoped>
.reader-toolbar {
  flex: 0 0 auto;
  inline-size: fit-content;
  display: inline-flex;
  align-items: center;
  flex-wrap: wrap;
  gap: var(--usx-toolbar-gap);
  min-inline-size: 0;
  font-family: var(--usx-font-family-sans);
}
.reader-toolbar__modes {
  flex: 0 0 auto;
  display: inline-flex;
  border: var(--usx-border-width) solid var(--usx-color-border);
  border-radius: var(--usx-radius-sm);
  overflow: hidden;
}
.reader-toolbar .reader-toolbar__mode.usx-btn {
  flex: 0 0 auto;
  inline-size: auto;
  white-space: nowrap;
  display: inline-flex;
  align-items: center;
  gap: var(--usx-spacing-xs);
  min-height: var(--usx-control-height-sm);
  margin: 0;
  padding: var(--usx-spacing-xs) var(--usx-spacing-sm);
  border: 0;
  border-radius: 0;
  background: transparent;
  color: var(--usx-color-on-surface-muted);
  font-size: var(--usx-font-size-sm);
  box-shadow: none;
}
.reader-toolbar__mode[aria-pressed="true"] {
  background: var(--usx-color-surface-variant);
  color: var(--usx-color-primary);
  font-weight: var(--usx-font-weight-semibold);
}
.reader-toolbar__pages {
  flex: 0 0 auto;
  display: inline-flex;
  align-items: center;
  gap: var(--usx-spacing-xs);
}
.reader-toolbar .reader-toolbar__page-btn.usx-btn {
  flex: 0 0 var(--usx-control-height-sm);
  display: inline-flex;
  align-items: center;
  justify-content: center;
  inline-size: var(--usx-control-height-sm);
  min-height: var(--usx-control-height-sm);
  margin: 0;
  padding: 0;
  border: 0;
  background: transparent;
  box-shadow: none;
}
.reader-toolbar__count {
  font-size: var(--usx-font-size-sm);
  color: var(--usx-color-on-surface-muted);
  font-variant-numeric: tabular-nums;
  white-space: nowrap;
}
</style>
