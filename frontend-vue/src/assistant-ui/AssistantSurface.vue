<template>
  <AuiProvider :config="config" :extends="null">
    <AssistantSurfaceInner
      :variant="variant"
      :placeholder="placeholder"
      :empty-text="emptyText"
      :context-system="contextSystem"
      :show-thread-list="showThreadList"
    >
      <template v-if="$slots.empty" #empty>
        <slot name="empty" />
      </template>
      <template v-if="$slots['composer-actions']" #composer-actions>
        <slot name="composer-actions" />
      </template>
    </AssistantSurfaceInner>
  </AuiProvider>
</template>

<script setup lang="ts">
/**
 * @component AssistantSurface
 * @description assistant-ui surface built from Vue primitives.
 *
 * One component, three mounts: the global overlay bubble, a full-page tab,
 * and the standalone uEngineering embed. Isolation comes from the runtime
 * and toolkit passed in — never share a provider between domains.
 *
 * This shell only builds the AuiConfig and mounts the provider; all
 * useAuiState/useAui calls live in AssistantSurfaceInner, a descendant of
 * the provider — hooks called here would run outside it and throw.
 */
import { AuiConfig, AuiProvider } from "@assistant-ui/vue";
import { RuntimeAdapter } from "@assistant-ui/core/store";
import { Tools } from "@assistant-ui/core/react";
import type { AssistantRuntime } from "@assistant-ui/core";
import type { Toolkit } from "@assistant-ui/core/store";
import AssistantSurfaceInner from "./AssistantSurfaceInner.vue";

const props = withDefaults(
  defineProps<{
    runtime: AssistantRuntime;
    toolkit?: Toolkit;
    variant?: "overlay" | "page" | "embed";
    placeholder?: string;
    emptyText?: string;
    contextSystem?: string;
    showThreadList?: boolean;
  }>(),
  {
    variant: "overlay",
    placeholder: "Message…",
    emptyText: "Ask a question, draft something, or plan your next step.",
    contextSystem: "",
    showThreadList: false,
  },
);

const config = AuiConfig({
  threads: RuntimeAdapter(props.runtime),
  ...(props.toolkit ? { tools: Tools({ toolkit: props.toolkit }) } : {}),
});
</script>

<!-- All surface styles live in AssistantSurfaceInner.vue (scoped styles do
     not cross component boundaries, so keeping them here would be dead). -->
