<template>
  <div class="aui-text-part" v-html="html" />
</template>

<script setup lang="ts">
import { computed } from "vue";
import { useAuiState } from "@assistant-ui/vue";
import { renderMarkdown } from "@/composables/useMarkdown";

const text = useAuiState((s) => (s.part.type === "text" ? s.part.text : ""));
const html = computed(() => renderMarkdown(text.value));
</script>

<style scoped>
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
