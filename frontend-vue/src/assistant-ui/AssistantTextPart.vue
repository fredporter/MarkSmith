<template>
  <article class="aui-text-part" v-html="html" />
</template>

<script setup lang="ts">
import DOMPurify from "dompurify";
import { computed } from "vue";
import { useAuiState } from "@assistant-ui/vue";
import { renderMarkdown } from "@/composables/useMarkdown";

const text = useAuiState((s) => (s.part.type === "text" ? s.part.text : ""));
const html = computed(() => DOMPurify.sanitize(renderMarkdown(text.value), {
  USE_PROFILES: { html: true },
}));
</script>

<style scoped>
.aui-text-part {
  margin: 0;
  padding: 0;
  background: transparent;
  border: 0;
  box-shadow: none;
  color: inherit;
  min-width: 0;
}
.aui-text-part :deep(ul), .aui-text-part :deep(ol) {
  margin-block: var(--usx-spacing-xs);
}
.aui-text-part :deep(li) {
  margin-block: 0;
}
.aui-text-part :deep(p) {
  margin: 0 0 var(--usx-spacing-xs);
}
.aui-text-part :deep(p:last-child) {
  margin-bottom: 0;
}
.aui-text-part :deep(pre) {
  overflow-x: auto;
  background: var(--usx-color-surface-hover);
  border-radius: var(--usx-radius-sm);
  padding: var(--usx-spacing-sm);
}
.aui-text-part :deep(code) {
  font-family: var(--usx-font-mono, monospace);
  font-size: var(--usx-font-size-sm);
}
</style>
