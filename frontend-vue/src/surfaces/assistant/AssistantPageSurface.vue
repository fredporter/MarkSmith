<template>
  <div class="surface assistant-page">
    <div class="assistant-page__body">
      <AssistantSurface
        :runtime="runtime"
        :toolkit="uflowToolkit"
        variant="page"
        placeholder="Ask the assistant…"
        empty-text="Ask a question, draft something, or plan your next step with your local assistant."
        context-system="You are the uDOS assistant. Help with vaults, tasks, planning, and knowledge. Be concise and practical."
        show-thread-list
      />
    </div>
  </div>
</template>

<script setup lang="ts">
/**
 * @component AssistantPageSurface
 * @description Full-page assistant tab (/assistant). Shares the overlay's
 * runtime and thread list; GlobalToolbar provides navigation (no back bar).
 */
import AssistantSurface from "@/assistant-ui/AssistantSurface.vue";
import { useAssistantHost } from "@/assistant-ui/useAssistantHost";
import { uflowToolkit } from "@/assistant-ui/tools/uflow";

const { runtime } = useAssistantHost();
</script>

<style scoped>
.assistant-page {
  display: flex;
  flex-direction: column;
  height: 100%;
  min-height: 0;
}
.assistant-page__body {
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
}
</style>
