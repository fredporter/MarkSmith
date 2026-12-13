<template>
  <div
    class="formatted-html-preview"
    data-testid="formatted-html-preview"
    v-html="sanitizedHtml"
  ></div>
</template>

<script setup lang="ts">
/**
 * @component FormattedHtmlPreview
 * @description Read-only preview of scraped HTML. The markup is always
 * passed through the shared DOMPurify sanitiser (markdownRenderer.sanitize)
 * before reaching v-html, so scripts, event handlers and javascript: URLs
 * from an arbitrary page can never execute in the shell.
 */
import { computed } from "vue";
import { sanitize } from "../../../utils/markdownRenderer";

interface Props {
  html?: string;
}

const props = withDefaults(defineProps<Props>(), { html: "" });

const sanitizedHtml = computed(() => sanitize(props.html ?? ""));
</script>

<style scoped>
.formatted-html-preview {
  overflow: auto;
  line-height: 1.6;
  color: var(--usx-color-on-surface);
  font-family: var(--usx-font-family-sans);
}

.formatted-html-preview :deep(img) {
  max-width: 100%;
  height: auto;
}

.formatted-html-preview :deep(table) {
  border-collapse: collapse;
}

.formatted-html-preview :deep(th),
.formatted-html-preview :deep(td) {
  padding: var(--usx-spacing-xs) var(--usx-spacing-sm);
  border: 1px solid var(--usx-color-border);
}

.formatted-html-preview :deep(pre) {
  overflow: auto;
  padding: var(--usx-spacing-sm);
  background: var(--usx-color-surface-2, var(--usx-color-surface));
  border-radius: var(--usx-radius-sm);
}

.formatted-html-preview :deep(a) {
  color: var(--usx-color-primary);
}
</style>
