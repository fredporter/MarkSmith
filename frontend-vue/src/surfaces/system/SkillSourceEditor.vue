<template>
  <p v-if="loading" role="status">Loading skill…</p>
  <p v-else-if="error" role="alert">{{ error }}</p>
  <section v-else class="skill-source" aria-label="Python draft">
    <div class="usx-action-pair">
      <button class="usx-btn" type="button" :aria-pressed="!diff" @click="diff = false">Code</button>
      <button class="usx-btn" type="button" :aria-pressed="diff" @click="diff = true">Diff</button>
    </div>
    <p>Editing a copy of the registered class. Download it before leaving Skills. The installed skill stays unchanged.</p>
    <DiffEditorPanel v-if="diff" :original="original" v-model:modified="text"
      original-label="Installed class" modified-label="Draft" />
    <CodeEditorCore v-else v-model="text" :filename="filename" language="python" @save="download" />
    <footer class="usx-flex-between">
      <span>{{ text === original ? "Unchanged" : "Edited draft" }}</span>
      <button class="usx-btn usx-btn--primary" type="button" @click="download">
        <UIcon name="download" aria-hidden="true" /> Download .py
      </button>
    </footer>
  </section>
</template>

<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref } from "vue";
import { UCORE_BASE } from "../../api/base";
import UIcon from "../../skills/atoms/UIcon.vue";
import CodeEditorCore from "../../skills/molecules/editor/CodeEditorCore.vue";
import DiffEditorPanel from "../../skills/molecules/editor/DiffEditorPanel.vue";

const props = defineProps<{ skillId: string }>();
const draft = defineModel<string>();
const filename = computed(() => props.skillId + ".py");
const diff = ref(false);
const original = ref("");
const text = computed({
  get: () => draft.value ?? original.value,
  set: value => { draft.value = value === original.value ? undefined : value; },
});
const loading = ref(true);
const error = ref("");
const controller = new AbortController();
onUnmounted(() => controller.abort());
onMounted(async () => {
  try {
    const response = await fetch(`${UCORE_BASE}/api/skills/${encodeURIComponent(props.skillId)}/source`, {
      signal: AbortSignal.any([controller.signal, AbortSignal.timeout(8000)]),
    });
    if (!response.ok) throw new Error();
    const data = await response.json();
    if (data.skill_id !== props.skillId || data.language !== "python" || typeof data.source !== "string" || !data.source) throw new Error();
    original.value = data.source;
  } catch {
    error.value = "Python source is unavailable for this skill.";
  } finally {
    loading.value = false;
  }
});

function download() {
  const link = document.createElement("a");
  link.download = filename.value;
  link.href = URL.createObjectURL(new Blob([text.value], { type: "text/x-python" }));
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 1000);
}
</script>

<style scoped>
.skill-source {
  min-height: 0;
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  grid-template-rows: auto auto minmax(0, 1fr) auto;
  gap: var(--usx-spacing-sm);
}
.skill-source p { margin: 0; color: var(--usx-color-on-surface-muted); }
</style>
