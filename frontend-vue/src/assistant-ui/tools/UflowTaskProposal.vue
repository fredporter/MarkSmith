<template>
  <div class="aui-tool-card">
    <div class="aui-tool-card__head">
      <UIcon name="task_alt" />
      <span>Proposed task</span>
    </div>
    <p class="aui-tool-card__title">{{ args.title || "…" }}</p>
    <p v-if="args.description" class="aui-tool-card__body">{{ args.description }}</p>
    <div v-if="result" class="aui-tool-card__result" :class="{ 'aui-tool-card__result--error': resultError }">
      {{ resultText }}
    </div>
    <div v-else-if="isRunning" class="aui-tool-card__actions">
      <button type="button" class="usx-btn" @click="confirm">Create task</button>
      <button type="button" class="usx-btn" @click="decline">Not now</button>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, ref, type PropType } from "vue";
import type { ToolUIProps } from "@assistant-ui/vue";
import UIcon from "@/skills/atoms/UIcon.vue";
import { executeUflowTaskProposal, type UflowTaskProposalArgs } from "./uflow";

const props = defineProps({
  tool: { type: Object as PropType<ToolUIProps>, required: true },
});

const args = computed(() => props.tool.part.args as unknown as UflowTaskProposalArgs);
const result = computed(() => props.tool.part.result as { ok: boolean; taskId?: string; error?: string } | undefined);
const resultError = computed(() => result.value?.ok === false);
const resultText = computed(() =>
  result.value?.ok ? "Task created." : result.value?.error ?? "Task was not created.",
);
const isRunning = computed(() => props.tool.part.status?.type === "running" || props.tool.part.status?.type === "requires-action");
const busy = ref(false);

async function confirm() {
  if (busy.value) return;
  busy.value = true;
  try {
    const outcome = await executeUflowTaskProposal(args.value);
    props.tool.addResult(outcome);
  } catch {
    props.tool.addResult({ ok: false, error: "Could not reach uCore." });
  } finally {
    busy.value = false;
  }
}

function decline() {
  props.tool.addResult({ ok: false, error: "Declined by user." });
}
</script>

<style scoped>
.aui-tool-card {
  border: var(--usx-border-width) solid var(--usx-color-border);
  border-radius: var(--usx-radius-md);
  background: var(--usx-color-surface);
  padding: var(--usx-spacing-sm) var(--usx-spacing-md);
  margin: var(--usx-spacing-xs) 0;
  max-width: 36rem;
}
.aui-tool-card__head {
  display: flex;
  align-items: center;
  gap: var(--usx-spacing-xs);
  color: var(--usx-color-on-surface-muted);
  font-size: var(--usx-font-size-xs);
  font-weight: var(--usx-font-weight-medium);
}
.aui-tool-card__title {
  margin: var(--usx-spacing-xs) 0 0;
  color: var(--usx-color-on-surface);
  font-weight: var(--usx-font-weight-medium);
}
.aui-tool-card__body {
  margin: var(--usx-spacing-xs) 0 0;
  color: var(--usx-color-on-surface-muted);
  font-size: var(--usx-font-size-sm);
  white-space: pre-wrap;
}
.aui-tool-card__actions {
  display: flex;
  gap: var(--usx-spacing-xs);
  margin-top: var(--usx-spacing-sm);
}
.aui-tool-card__result {
  margin-top: var(--usx-spacing-sm);
  color: var(--usx-color-on-surface-muted);
  font-size: var(--usx-font-size-sm);
}
.aui-tool-card__result--error {
  color: var(--usx-color-error);
}
</style>
