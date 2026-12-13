<template>
  <AuiProvider :config="config" :extends="null">
    <div class="aui-surface" :class="`aui-surface--${variant}`">
      <div v-if="showThreadList" class="aui-surface__threads">
        <ThreadListPrimitiveRoot>
          <ThreadListPrimitiveNew class="usx-btn aui-surface__new-thread">
            <UIcon name="add" /> New conversation
          </ThreadListPrimitiveNew>
          <ThreadListPrimitiveItems>
            <template #default>
              <ThreadListItemPrimitiveRoot class="aui-surface__thread-item">
                <ThreadListItemPrimitiveTrigger class="aui-surface__thread-trigger">
                  <ThreadListItemPrimitiveTitle />
                </ThreadListItemPrimitiveTrigger>
                <ThreadListItemPrimitiveDelete
                  class="usx-btn aui-surface__thread-delete"
                  title="Delete conversation"
                  aria-label="Delete conversation"
                >
                  <UIcon name="delete" />
                </ThreadListItemPrimitiveDelete>
              </ThreadListItemPrimitiveRoot>
            </template>
          </ThreadListPrimitiveItems>
        </ThreadListPrimitiveRoot>
      </div>

      <ThreadPrimitiveRoot class="aui-surface__thread">
        <ThreadPrimitiveViewport class="aui-surface__viewport">
          <div v-if="isEmpty" class="aui-surface__empty">
            <slot name="empty">
              <p>{{ emptyText }}</p>
            </slot>
          </div>
          <ThreadPrimitiveMessages>
            <template #default>
              <MessagePrimitiveRoot class="aui-surface__message" :class="`aui-surface__message--${messageRole}`">
                <div class="aui-surface__message-body">
                  <MessagePrimitiveParts>
                    <template #text="{ part }">
                      <div class="aui-surface__text" v-html="renderText(part.text)" />
                    </template>
                  </MessagePrimitiveParts>
                </div>
                <div v-if="messageRole === 'assistant'" class="aui-surface__message-actions">
                  <ActionBarPrimitiveCopy class="usx-btn aui-surface__action" title="Copy" aria-label="Copy message">
                    <UIcon name="content_copy" />
                  </ActionBarPrimitiveCopy>
                  <ActionBarPrimitiveReload class="usx-btn aui-surface__action" title="Regenerate" aria-label="Regenerate response">
                    <UIcon name="refresh" />
                  </ActionBarPrimitiveReload>
                  <ActionBarPrimitiveEdit class="usx-btn aui-surface__action" title="Edit" aria-label="Edit message">
                    <UIcon name="edit" />
                  </ActionBarPrimitiveEdit>
                </div>
              </MessagePrimitiveRoot>
            </template>
          </ThreadPrimitiveMessages>

          <ThreadPrimitiveSuggestions v-if="suggestions.length" class="aui-surface__suggestions">
            <template #default>
              <SuggestionByIndexProvider :index="suggestionIndex">
                <SuggestionPrimitiveTrigger send class="usx-btn aui-surface__suggestion">
                  <SuggestionPrimitiveTitle />
                </SuggestionPrimitiveTrigger>
              </SuggestionByIndexProvider>
            </template>
          </ThreadPrimitiveSuggestions>

          <ThreadPrimitiveViewportFooter class="aui-surface__footer">
            <ThreadPrimitiveScrollToBottom class="usx-btn aui-surface__scroll-bottom" title="Scroll to bottom" aria-label="Scroll to bottom">
              <UIcon name="arrow_downward" />
            </ThreadPrimitiveScrollToBottom>
            <div class="aui-surface__composer">
              <ComposerPrimitiveInput
                class="aui-surface__input"
                :placeholder="placeholder"
                :aria-label="placeholder"
              />
              <ComposerPrimitiveCancel v-if="isRunning" class="usx-btn aui-surface__send" title="Stop" aria-label="Stop generating">
                <UIcon name="stop" />
              </ComposerPrimitiveCancel>
              <ComposerPrimitiveSend v-else class="usx-btn aui-surface__send" title="Send (Enter)" aria-label="Send message">
                <UIcon name="send" />
              </ComposerPrimitiveSend>
            </div>
            <slot name="composer-actions" />
          </ThreadPrimitiveViewportFooter>
        </ThreadPrimitiveViewport>
      </ThreadPrimitiveRoot>
    </div>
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
 */
import { computed, onScopeDispose, watch } from "vue";
import {
  AuiConfig,
  AuiProvider,
  ActionBarPrimitiveCopy,
  ActionBarPrimitiveEdit,
  ActionBarPrimitiveReload,
  ComposerPrimitiveCancel,
  ComposerPrimitiveInput,
  ComposerPrimitiveSend,
  MessagePrimitiveParts,
  MessagePrimitiveRoot,
  SuggestionByIndexProvider,
  SuggestionPrimitiveTitle,
  SuggestionPrimitiveTrigger,
  ThreadListItemByIndexProvider,
  ThreadListItemPrimitiveDelete,
  ThreadListItemPrimitiveRoot,
  ThreadListItemPrimitiveTitle,
  ThreadListItemPrimitiveTrigger,
  ThreadListPrimitiveItems,
  ThreadListPrimitiveMessages,
  ThreadListPrimitiveNew,
  ThreadListPrimitiveRoot,
  ThreadPrimitiveMessages,
  ThreadPrimitiveRoot,
  ThreadPrimitiveScrollToBottom,
  ThreadPrimitiveSuggestions,
  ThreadPrimitiveViewport,
  ThreadPrimitiveViewportFooter,
  useAui,
  useAuiState,
} from "@assistant-ui/vue";
import { RuntimeAdapter, Tools } from "@assistant-ui/core/store";
import type { AssistantRuntime } from "@assistant-ui/core";
import type { Toolkit } from "@assistant-ui/core/store";
import { renderMarkdown } from "@/composables/useMarkdown";
import UIcon from "@/skills/atoms/UIcon.vue";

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

const isRunning = useAuiState((s) => s.thread.isRunning);
const messageCount = useAuiState((s) => s.thread.messages.length);
const isEmpty = computed(() => messageCount.value === 0);
const messageRole = useAuiState((s) => s.message.role);
const threadIndex = useAuiState((s) => s.threadListItem.index);
const suggestionIndex = useAuiState((s) => s.suggestion.index);
const suggestions = useAuiState((s) => s.thread.suggestions);

function renderText(text: string): string {
  return renderMarkdown(text);
}

// Per-surface model context: system instructions scoped to this mount.
const aui = useAui();
if (props.contextSystem) {
  const unregister = aui.modelContext.register({
    getModelContext: () => ({ system: props.contextSystem }),
  });
  onScopeDispose(unregister);
}
watch(
  () => props.contextSystem,
  () => {
    // getModelContext reads the prop through the closure above on each request.
  },
);
</script>

<style scoped>
.aui-surface {
  display: flex;
  flex-direction: column;
  height: 100%;
  min-height: 0;
  background: transparent;
  color: var(--usx-color-on-surface);
}
.aui-surface--page {
  background: var(--usx-color-background);
}
.aui-surface__threads {
  flex-shrink: 0;
  border-bottom: var(--usx-border-width) solid var(--usx-color-border);
  padding: var(--usx-spacing-xs) var(--usx-spacing-sm);
  max-height: 10rem;
  overflow-y: auto;
}
.aui-surface__new-thread {
  display: inline-flex;
  align-items: center;
  gap: var(--usx-spacing-xs);
  margin-bottom: var(--usx-spacing-xs);
}
.aui-surface__thread-item {
  display: flex;
  align-items: center;
  gap: var(--usx-spacing-xs);
}
.aui-surface__thread-trigger {
  flex: 1;
  min-width: 0;
  text-align: left;
  background: transparent;
  border: 0;
  color: var(--usx-color-on-surface);
  cursor: pointer;
  padding: var(--usx-spacing-xs) var(--usx-spacing-sm);
  border-radius: var(--usx-radius-sm);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.aui-surface__thread-trigger:hover {
  background: var(--usx-color-surface-hover);
}
.aui-surface__thread-delete {
  display: inline-grid;
  place-items: center;
  width: var(--usx-control-size-sm);
  height: var(--usx-control-size-sm);
  min-height: var(--usx-control-size-sm);
  padding: 0;
}
.aui-surface__thread {
  display: flex;
  flex-direction: column;
  flex: 1;
  min-height: 0;
}
.aui-surface__viewport {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  padding: var(--usx-spacing-sm) var(--usx-spacing-md);
  display: flex;
  flex-direction: column;
  gap: var(--usx-spacing-sm);
}
.aui-surface__empty {
  color: var(--usx-color-on-surface-muted);
  text-align: center;
  padding: var(--usx-spacing-lg) var(--usx-spacing-md);
}
.aui-surface__message {
  max-width: 44rem;
  width: 100%;
  margin: 0 auto;
}
.aui-surface__message--user {
  align-self: flex-end;
}
.aui-surface__message-body {
  border: var(--usx-border-width) solid var(--usx-color-border);
  border-radius: var(--usx-radius-md);
  background: var(--usx-color-surface);
  padding: var(--usx-spacing-sm) var(--usx-spacing-md);
  line-height: var(--usx-line-height-normal);
  overflow-wrap: anywhere;
}
.aui-surface__message--user .aui-surface__message-body {
  background: color-mix(in srgb, var(--usx-color-primary) 12%, var(--usx-color-surface));
}
.aui-surface__text :deep(p) {
  margin: 0 0 var(--usx-spacing-xs);
}
.aui-surface__text :deep(p:last-child) {
  margin-bottom: 0;
}
.aui-surface__text :deep(pre) {
  overflow-x: auto;
  background: var(--usx-color-surface-hover);
  border-radius: var(--usx-radius-sm);
  padding: var(--usx-spacing-sm);
}
.aui-surface__text :deep(code) {
  font-family: var(--usx-font-mono, monospace);
  font-size: var(--usx-font-size-sm);
}
.aui-surface__message-actions {
  display: flex;
  gap: var(--usx-spacing-xs);
  margin-top: var(--usx-spacing-xs);
  opacity: 0;
  transition: opacity var(--usx-transition-fast);
}
.aui-surface__message:hover .aui-surface__message-actions,
.aui-surface__message:focus-within .aui-surface__message-actions {
  opacity: 1;
}
.aui-surface__action {
  display: inline-grid;
  place-items: center;
  width: var(--usx-control-size-sm);
  height: var(--usx-control-size-sm);
  min-height: var(--usx-control-size-sm);
  padding: 0;
}
.aui-surface__suggestions {
  display: flex;
  flex-wrap: wrap;
  gap: var(--usx-spacing-xs);
  max-width: 44rem;
  width: 100%;
  margin: 0 auto;
}
.aui-surface__footer {
  flex-shrink: 0;
  padding: var(--usx-spacing-sm) var(--usx-spacing-md);
  border-top: var(--usx-border-width) solid var(--usx-color-border);
  background: var(--usx-color-surface);
  display: flex;
  flex-direction: column;
  gap: var(--usx-spacing-xs);
}
.aui-surface__scroll-bottom {
  align-self: center;
  display: inline-grid;
  place-items: center;
  width: var(--usx-control-size-sm);
  height: var(--usx-control-size-sm);
  min-height: var(--usx-control-size-sm);
  padding: 0;
}
.aui-surface__composer {
  display: flex;
  align-items: flex-end;
  gap: var(--usx-spacing-xs);
  max-width: 44rem;
  width: 100%;
  margin: 0 auto;
}
.aui-surface__input {
  flex: 1;
  min-width: 0;
  border: var(--usx-border-width) solid var(--usx-color-border);
  border-radius: var(--usx-radius-md);
  background: var(--usx-color-background);
  color: var(--usx-color-on-surface);
  padding: var(--usx-spacing-sm);
  font: inherit;
  font-size: var(--usx-font-size-base);
  resize: vertical;
  min-height: var(--usx-control-size-md, 2.5rem);
  max-height: 10rem;
}
.aui-surface__input:focus-visible {
  outline: 2px solid var(--usx-color-primary);
  outline-offset: 1px;
}
.aui-surface__send {
  display: inline-grid;
  place-items: center;
  width: var(--usx-control-size-md, 2.5rem);
  height: var(--usx-control-size-md, 2.5rem);
  min-height: var(--usx-control-size-md, 2.5rem);
  padding: 0;
  flex-shrink: 0;
}
</style>
