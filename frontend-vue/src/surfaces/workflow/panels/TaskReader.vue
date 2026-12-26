<template>
  <dialog ref="drawer" class="usx-side-sheet task-reader" :class="{ 'usx-side-sheet--wide': editing }"
    aria-label="Task Prose Reader" @close="$emit('close')" @keydown.esc.stop.prevent="!saving && drawer?.close()">
    <header class="usx-flex-between">
      <h3>{{ task.title }}</h3>
      <div class="task-reader__actions">
        <button type="button" class="usx-btn" :disabled="saving" :aria-pressed="editing"
          :aria-label="editing ? 'Collapse to reader' : 'Edit task'" :title="editing ? 'Collapse to reader' : 'Edit task'"
          @click="toggleEdit">
          <UIcon :name="editing ? 'right_panel_close' : 'edit'" aria-hidden="true" />
        </button>
        <button v-if="editing" type="button" class="usx-btn usx-btn--primary" :disabled="saving || !dirty" @click="save">Save</button>
        <button type="button" class="usx-btn" aria-label="Close reader" :disabled="saving" @click="drawer?.close()">
          <UIcon name="close" aria-hidden="true" />
        </button>
      </div>
    </header>
    <div class="task-reader__details">
      <UBadge pill size="sm" :type="task.status === 'completed' ? 'success' : 'neutral'">{{ task.status === "completed" ? "Completed" : task.status.replaceAll("_", " ") }}</UBadge>
      <UBadge type="neutral" pill size="sm">{{ task.priority.charAt(0).toUpperCase() + task.priority.slice(1) }} priority</UBadge>
      <span v-if="task.due">Due {{ task.due }}</span>
      <span v-if="task.tags.length">{{ task.tags.join(" · ") }}</span>
      <span role="status">{{ status || (dirty ? "Unsaved draft" : "") }}</span>
    </div>
    <MarkdownFormatBar v-if="editing" v-model="text" :editor="editor" :disabled="saving" />
    <div class="task-reader__body" :class="{ 'task-reader__body--editing': editing }">
      <label v-if="editing" class="task-reader__pane">Editor
        <textarea placeholder="Add task details…" ref="editor" v-model="text" class="usx-input" aria-label="Task text"
        :readonly="saving" @keydown.ctrl.enter.prevent="save" @keydown.meta.enter.prevent="save" />
      </label>
      <div role="region" class="task-reader__pane" aria-label="Task details">
        <span>{{ editing ? "Preview" : "Details" }}</span>
        <DocumentRenderer v-if="text.trim()" :content="text" format="prose" />
        <p v-else class="task-reader__empty">{{ editing ? "Your preview will appear here." : "No details yet. Select Edit task to add them." }}</p>
      </div>
    </div>
  </dialog>
</template>

<script setup lang="ts">
import { computed, nextTick, onMounted, ref } from "vue";
import MarkdownFormatBar from "../../../skills/molecules/editor/MarkdownFormatBar.vue";
import UBadge from "../../../skills/atoms/UBadge.vue";
import UIcon from "../../../skills/atoms/UIcon.vue";
import DocumentRenderer from "../../../skills/organisms/DocumentRenderer.vue";
import { useWorkflowStore, type WorkflowTask } from "../../../stores/workflow";

const props = defineProps<{ task: WorkflowTask }>();
defineEmits<{ close: [] }>();
const wf = useWorkflowStore();
const drawer = ref<HTMLDialogElement>();
const editor = ref<HTMLTextAreaElement>();
const editing = ref(false);
const saving = ref(false);
const status = ref("");
const key = `task:${props.task.id}`;
const original = computed(() => props.task.description || props.task.summary || "");
const dirty = computed(() => wf.editorDrafts[key] !== undefined);
const text = computed({
  get: () => wf.editorDrafts[key] ?? original.value,
  set: value => {
    status.value = "";
    if (value === original.value) delete wf.editorDrafts[key];
    else wf.editorDrafts[key] = value;
  },
});

onMounted(() => drawer.value?.show());
async function toggleEdit() {
  editing.value = !editing.value;
  await nextTick();
  editor.value?.focus();
}
async function save() {
  if (saving.value || !dirty.value) return;
  saving.value = true;
  status.value = "Saving…";
  try {
    await wf.patchTask(props.task.id, { body: text.value });
    status.value = "Saved";
  } catch {
    status.value = "Save failed. Your draft is still available.";
  } finally {
    saving.value = false;
  }
}
</script>

<style scoped>
dialog.task-reader[open] {
  position: absolute;
  z-index: 1;
  block-size: 100%;
  max-block-size: 100%;
  padding: clamp(1rem, 3vw, 3rem);
  gap: var(--usx-spacing-md);
  overflow: auto;
  grid-template-rows: max-content max-content minmax(calc(4 * var(--usx-control-size-md)), 1fr);
  align-items: stretch;
}
dialog.task-reader.usx-side-sheet--wide[open] {
  grid-template-rows: max-content max-content max-content minmax(calc(4 * var(--usx-control-size-md)), 1fr);
  /* Keep a usable edit sheet. Reserve the catalogue only when the remaining
     width can still hold the editor and preview side by side. */
  inline-size: min(100%, max(28rem, calc(100% - 16rem)));
  max-inline-size: min(100%, max(28rem, calc(100% - 16rem)));
}
.task-reader .markdown-format-bar { margin: 0; min-height: var(--usx-control-size-sm); }
.task-reader__body textarea.usx-input:focus {
  outline: var(--usx-border-width-thick) solid var(--usx-color-primary);
  outline-offset: calc(-1 * var(--usx-border-width-thick));
  border-color: transparent;
  box-shadow: none;
}
.task-reader header, .task-reader__details { display: flex; flex-wrap: wrap; align-items: center; gap: var(--usx-spacing-sm); }
.task-reader__details, .task-reader__pane { font-size: var(--usx-font-size-sm); color: var(--usx-color-on-surface-muted); }
.task-reader__pane {
  display: grid;
  grid-template-rows: auto minmax(0, 1fr);
  grid-template-columns: minmax(0, 1fr);
  gap: var(--usx-spacing-sm);
  min-height: 0;
  margin: 0;
}
.task-reader__pane > :last-child { box-sizing: border-box; width: 100%; min-height: 0; overflow: auto; color: var(--usx-color-on-surface); }
.task-reader__empty { padding: var(--usx-spacing-md); background: var(--usx-color-background); border-radius: var(--usx-radius-sm); }
.task-reader h3, .task-reader p { margin: 0; }
.task-reader h3 { min-width: 0; font-size: var(--usx-font-size-lg); }
.task-reader p { color: var(--usx-color-on-surface-muted); }
.task-reader__actions { display: flex; gap: var(--usx-spacing-xs); }
.task-reader__actions .usx-btn:focus { outline: none; box-shadow: none; }
.task-reader__actions .usx-btn:focus-visible {
  outline: var(--usx-border-width-thick) solid var(--usx-color-primary);
  outline-offset: calc(-1 * var(--usx-border-width-thick));
  box-shadow: none;
}
.task-reader__body { display: grid; grid-template-columns: minmax(0, 1fr); min-height: 0; }
.task-reader__body--editing {
  grid-template-columns: repeat(auto-fit, minmax(min(100%, calc(4 * var(--usx-control-size-md))), 1fr));
  grid-auto-rows: minmax(0, 1fr);
  gap: var(--usx-spacing-md);
}
.task-reader__body textarea {
  min-height: 0;
  margin: 0;
  height: 100%;
  resize: none;
  font-family: var(--usx-font-family-mono);
  line-height: var(--usx-line-height-code);
}
</style>
