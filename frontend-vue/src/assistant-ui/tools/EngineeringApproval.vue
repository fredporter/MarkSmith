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
      <button type="button" class="usx-btn" :disabled="busy" @click="approve">Approve</button>
      <input
        v-model="reason"
        class="aui-tool-card__reason"
        type="text"
        placeholder="Reason to send back (required)"
        aria-label="Reason to send back"
      />
      <button type="button" class="usx-btn" :disabled="busy || reason.trim().length < 8" @click="sendBack">Send back</button>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, ref, type PropType } from "vue";
import type { ToolUIProps } from "@assistant-ui/vue";
import UIcon from "@/skills/atoms/UIcon.vue";
import { UCORE_BASE } from "@/api/base";
import type { EngineeringApprovalArgs as EngArgs } from "./engineering";

const props = defineProps({
  tool: { type: Object as PropType<ToolUIProps>, required: true },
});

const args = computed(() => props.tool.part.args as unknown as EngArgs);
const result = computed(() => props.tool.part.result as { approved: boolean; cardId?: string; notice?: string } | undefined);
const resultText = computed(() => {
  if (!result.value) return "";
  if (result.value.notice) return result.value.notice;
  return result.value.approved
    ? "Approved — uEngineering re-checked and recorded it."
    : "Sent back for more work.";
});
const isRunning = computed(() => props.tool.part.status?.type === "running" || props.tool.part.status?.type === "requires-action");
const busy = ref(false);
const reason = ref("");

async function decide(approved: boolean) {
  if (busy.value) return;
  busy.value = true;
  try {
    const response = await fetch(`${UCORE_BASE}/api/assistant/engineering/decide`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        board: args.value.board ?? "",
        card: args.value.cardId,
        revision: args.value.revision ?? 0,
        commit: args.value.commit ?? "",
        intent: approved ? "approve" : "park",
        reason: reason.value,
      }),
      signal: AbortSignal.timeout(30000),
    });
    if (!response.ok) {
      props.tool.addResult({
        approved: false,
        cardId: args.value.cardId,
        notice: (await response.text()).slice(0, 240) || "Decision rejected.",
      });
      return;
    }
    const data = (await response.json().catch(() => null)) as { ok?: boolean; notice?: string } | null;
    props.tool.addResult({
      approved: data?.ok === true && approved,
      cardId: args.value.cardId,
      notice: data?.ok === true ? undefined : data?.notice || "uEngineering refused the decision.",
    });
  } catch {
    props.tool.addResult({ approved: false, cardId: args.value.cardId, notice: "Could not reach uCore." });
  } finally {
    busy.value = false;
  }
}

function approve() {
  void decide(true);
}

function sendBack() {
  void decide(false);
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
  flex-wrap: wrap;
  align-items: center;
  gap: var(--usx-spacing-xs);
  margin-top: var(--usx-spacing-sm);
}
.aui-tool-card__reason {
  flex: 1;
  min-width: 10rem;
  border: var(--usx-border-width) solid var(--usx-color-border);
  border-radius: var(--usx-radius-sm);
  background: var(--usx-color-background);
  color: var(--usx-color-on-surface);
  padding: var(--usx-spacing-xs) var(--usx-spacing-sm);
  font-size: var(--usx-font-size-sm);
}
.aui-tool-card__result {
  margin-top: var(--usx-spacing-sm);
  color: var(--usx-color-on-surface-muted);
  font-size: var(--usx-font-size-sm);
}
</style>
