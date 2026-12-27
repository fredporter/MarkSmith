<template>
  <div class="usx-prose-frame">
  <DocumentRenderer
    ref="renderer"
    :content="content"
    :extract-headings="true"
    :neutralize-external-links="true"
    :hydrate-diagrams="true"
    :reader-mode="readerMode"
    :slide-index="slideIndex"
    @navigate="onNavigate"
  >
    <template #header="{ frontmatter, title }">
      <details v-if="readerMode !== 'slides' && Object.keys(frontmatter).length" class="reading-properties">
        <summary>Document properties</summary>
        <DocumentProperties :frontmatter="frontmatter" />
      </details>
      <!-- No Contents block here: the sidebar is the one index
           (docs/USX-READER-MODES.md); duplicating it in the prose
           column was the double-control fault. -->
    </template>
  </DocumentRenderer>
  </div>
</template>

<script setup lang="ts">
import { ref } from "vue";
import DocumentRenderer from "../organisms/DocumentRenderer.vue";
import DocumentProperties from "./DocumentProperties.vue";
import type { ReaderMode } from "../../utils/readerSlides";

const props = withDefaults(
  defineProps<{ content: string; readerMode?: ReaderMode; slideIndex?: number }>(),
  { readerMode: "document", slideIndex: 0 },
);
const emit = defineEmits<{ navigate: [path: string] }>();

const renderer = ref<InstanceType<typeof DocumentRenderer> | null>(null);

function onNavigate(path: string) {
  emit("navigate", path);
}

</script>

<style scoped>
.reading-contents {
  font-family: var(--usx-font-family-sans);
  margin-bottom: var(--usx-spacing-lg);
}
.reading-contents nav {
  display: grid;
  justify-items: start;
}
.reading-contents .usx-btn {
  text-align: left;
}
</style>
