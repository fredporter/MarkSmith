<template>
  <div class="aui-tool-card">
    <div class="aui-tool-card__head">
      <UIcon name="verified" />
      <span>uEngineering review</span>
    </div>
    <p class="aui-tool-card__title">{{ args.title || "…" }}</p>
    <p v-if="args.summary" class="aui-tool-card__body">{{ args.summary }}</p>
    <div v-if="result" class="aui-tool-card__result">
      {{ resultText }}
    </div>
    <div v-else-if="isRunning" class="aui-tool-card__actions">
      <button type="button" class="usx-btn" @click="approve">Approve</button>
      <button type="button" class="usx-btn" @click="sendBack">Send back</button>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, type PropType } from "vue";
import type { ToolUIProps } from "@assistant-ui/vue";
import UIcon from "@/skills/atoms/UIcon.vue";
import type { EngineeringApprovalArgs as EngArgs } from "./engineering";

const props = defineProps({
  tool: { type: Object as PropType<ToolUIProps>, required: true },
});

const args = computed(() => props.tool.part.args as unknown as EngArgs);
const result = computed(() => props.tool.part.result as { approved: boolean; cardId?: string } | undefined);
const resultText = computed(() => (result.value?.approved ? "Approved — uEngineering will re-check before archiving." : "Sent back for more work."));
const isRunning = computed(() => props.tool.part.status?.type === "running" || props.tool.part.status?.type === "requires-action");

function approve() {
  props.tool.addResult({ approved: true, cardId: args.value.cardId });
}

function sendBack() {
  props.tool.addResult({ approved: false, cardId: args.value.cardId });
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
</style>
