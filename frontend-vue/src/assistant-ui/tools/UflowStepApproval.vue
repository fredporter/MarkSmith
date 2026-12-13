<template>
  <div class="aui-tool-card">
    <div class="aui-tool-card__head">
      <UIcon name="checklist" />
      <span>Approve step</span>
    </div>
    <p class="aui-tool-card__title">{{ args.title || "…" }}</p>
    <div v-if="result" class="aui-tool-card__result">
      {{ resultText }}
    </div>
    <div v-else-if="isRunning" class="aui-tool-card__actions">
      <button type="button" class="usx-btn" @click="approve">Approve</button>
      <button type="button" class="usx-btn" @click="decline">Not yet</button>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, type PropType } from "vue";
import type { ToolUIProps } from "@assistant-ui/vue";
import UIcon from "@/skills/atoms/UIcon.vue";
import type { UflowStepApprovalArgs } from "./uflow";

const props = defineProps({
  tool: { type: Object as PropType<ToolUIProps>, required: true },
});

const args = computed(() => props.tool.part.args as unknown as UflowStepApprovalArgs);
const result = computed(() => props.tool.part.result as { approved: boolean } | undefined);
const resultText = computed(() => (result.value?.approved ? "Approved." : "Not approved."));
const isRunning = computed(() => props.tool.part.status?.type === "running" || props.tool.part.status?.type === "requires-action");

function approve() {
  props.tool.addResult({ approved: true, taskId: args.value.taskId, stepId: args.value.stepId });
}

function decline() {
  props.tool.addResult({ approved: false, taskId: args.value.taskId, stepId: args.value.stepId });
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
</style>
