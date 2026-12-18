<template>
  <div class="markdown-format-bar" role="group" aria-label="Text formatting">
    <ToolbarButton class="tb-btn" v-for="item in commands" :key="item.action" :icon="item.icon" :label="item.label"
      :disabled="disabled" @activate="applyFormat(item.action)" />
  </div>
</template>

<script setup lang="ts">
import { nextTick } from "vue";
import ToolbarButton from "./ToolbarButton.vue";

const props = defineProps<{ editor?: HTMLTextAreaElement | null; disabled?: boolean }>();
const emit = defineEmits<{ prepare: []; formatted: [] }>();
const documentContent = defineModel<string>({ required: true });
const commands = [
  { label: "Bold", action: "bold", icon: "format_bold" },
  { label: "Italic", action: "italic", icon: "format_italic" },
  { label: "Code snippet", action: "code", icon: "code" },
  { label: "Heading 1", action: "h1", icon: "format_h1" },
  { label: "Heading 2", action: "h2", icon: "format_h2" },
  { label: "Bullet List", action: "bullet", icon: "format_list_bulleted" },
  { label: "Blockquote", action: "quote", icon: "format_quote" },
] as const;

async function applyFormat(action: typeof commands[number]["action"]) {
  emit("prepare");
  await nextTick();
  const textarea = props.editor;
  if (!textarea || props.disabled) return;
  const start = textarea.selectionStart ?? documentContent.value.length
  const end = textarea.selectionEnd ?? start
  const selected = documentContent.value.slice(start, end)
  const snippets: Record<typeof action, { prefix: string; suffix: string; placeholder: string }> = {
    bold: { prefix: '**', suffix: '**', placeholder: 'bold text' },
    italic: { prefix: '*', suffix: '*', placeholder: 'italic text' },
    code: { prefix: '```\n', suffix: '\n```', placeholder: 'code' },
    h1: { prefix: '# ', suffix: '', placeholder: 'Heading 1' },
    h2: { prefix: '## ', suffix: '', placeholder: 'Heading 2' },
    bullet: { prefix: '- ', suffix: '', placeholder: 'List item' },
    quote: { prefix: '> ', suffix: '', placeholder: 'Blockquote' },
  }
  const snippet = snippets[action]
  const replacement = `${snippet.prefix}${selected || snippet.placeholder}${snippet.suffix}`
  documentContent.value =
    documentContent.value.slice(0, start) + replacement + documentContent.value.slice(end)
  await nextTick()
  textarea.focus()
  textarea.setSelectionRange(start, start + replacement.length)
  emit("formatted");
}
</script>

<style scoped>
.markdown-format-bar {
  display: flex;
  align-items: center;
  gap: var(--usx-spacing-xs);
  overflow-x: auto;
  min-width: 0;
}
</style>
