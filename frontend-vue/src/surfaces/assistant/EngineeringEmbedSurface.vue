<template>
  <div class="engineering-embed">
    <AssistantSurface
      :runtime="runtime"
      :toolkit="engineeringToolkit"
      variant="embed"
      placeholder="Ask about this card…"
      empty-text="Review assistant for this card. Decisions you confirm here are re-checked by uEngineering before anything is recorded."
      :context-system="contextSystem"
    />
  </div>
</template>

<script setup lang="ts">
/**
 * @component EngineeringEmbedSurface
 * @description Standalone uEngineering embed mount (?embed=uengineering).
 *
 * Rendered without the AppShell toolbar (standalone layout). Receives
 * board/card context from the uEngineering host over postMessage and
 * forwards confirmed decisions through the uCore proxy.
 */
import { computed } from "vue";
import AssistantSurface from "@/assistant-ui/AssistantSurface.vue";
import { useEngineeringHost } from "@/assistant-ui/useEngineeringHost";
import { engineeringToolkit } from "@/assistant-ui/tools/engineering";

const { runtime, context } = useEngineeringHost();

const contextSystem = computed(() => {
  const ctx = context.value;
  if (!ctx) {
    return "You are the uEngineering review assistant. No card context has been provided yet; ask the operator to open a card.";
  }
  return [
    "You are the uEngineering review assistant.",
    `Current card: ${ctx.title || ctx.card} (board ${ctx.board}, card ${ctx.card}).`,
    ctx.commit ? `Review commit: ${ctx.commit}.` : "No review commit is attached yet.",
    "Propose approve or send-back decisions with the engineering.approve_card tool; the operator confirms.",
  ].join(" ");
});
</script>

<style scoped>
.engineering-embed {
  display: flex;
  flex-direction: column;
  height: 100dvh;
  min-height: 0;
  background: var(--usx-color-background);
}
</style>
