<template>
  <div class="aui-surface__message" :class="`aui-surface__message--${messageRole}`">
    <div class="aui-surface__message-body">
      <MessagePrimitiveParts>
        <template #text>
          <AssistantTextPart />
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
  </div>
</template>

<script setup lang="ts">
/**
 * @component AssistantMessageRow
 * @description One message row, rendered by ThreadPrimitiveMessages.
 *
 * Message state (`s.message`) only exists in message scope — ThreadPrimitiveMessages
 * provides it via MessageByIdProvider around this component. Reading it from
 * AssistantSurfaceInner (thread scope) throws "The current scope does not
 * have a message property" as soon as any message exists.
 */
import {
  ActionBarPrimitiveCopy,
  ActionBarPrimitiveEdit,
  ActionBarPrimitiveReload,
  MessagePrimitiveParts,
  useAuiState,
} from "@assistant-ui/vue";
import AssistantTextPart from "./AssistantTextPart.vue";
import UIcon from "@/skills/atoms/UIcon.vue";

const messageRole = useAuiState((s) => s.message.role);
</script>

<style scoped>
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
</style>
