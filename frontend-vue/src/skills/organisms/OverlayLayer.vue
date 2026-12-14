<template>
  <ToastOverlay />
  <AlertOverlay />
  <PopupOverlay />
  <StoriesOverlay />
  <ChatBubble v-if="!hideChatBubble">
    <template #actions>
      <RouterLink class="usx-btn" :to="{ path: '/workflow', query: { tab: 'skills' } }" @click="shell.setChatMode('closed')">Browse skills</RouterLink>
      <RouterLink class="usx-btn" :to="{ path: '/system', query: { tab: 'skills' } }" @click="shell.setChatMode('closed')">Settings</RouterLink>
      <button class="usx-btn" type="button" @click="openFullAssistant">Open full assistant</button>
    </template>
    <template #above>
      <div v-if="showWelcome" class="chat-above-center">
        <div class="chat-above-icon">
          <UIcon name="auto_awesome" />
        </div>
        <h2 class="chat-above-title">{{ overlayWelcomeTitle }}</h2>
      </div>
    </template>

    <AssistantSurface
      :runtime="assistantRuntime"
      :toolkit="uflowToolkit"
      variant="overlay"
      placeholder="OK Assistant…"
      empty-text="Ask a question, draft something, or plan your next step with your local assistant."
      :context-system="overlayContextSystem"
    >
      <template #composer-actions>
        <div class="overlay-assistant-controls">
          <label v-if="cloudModels.length && !specialist" class="overlay-assistant-controls__select">
            <UIcon name="cloud" />
            <select v-model="cloudModel" aria-label="Assistant model">
              <option value="">Local Assistant</option>
              <option v-for="model in cloudModels" :key="model.id" :value="model.id">
                {{ model.name || model.id }}
              </option>
            </select>
          </label>
          <div class="overlay-assistant-controls__modes" role="tablist" aria-label="Assistant specialist">
            <button
              type="button"
              class="usx-btn"
              :class="{ 'overlay-assistant-controls__mode--active': !specialist }"
              role="tab"
              :aria-selected="!specialist ? 'true' : 'false'"
              @click="specialist = ''"
            >
              General
            </button>
            <button
              type="button"
              class="usx-btn"
              :class="{ 'overlay-assistant-controls__mode--active': specialist === 'format-smith' }"
              role="tab"
              :aria-selected="specialist === 'format-smith' ? 'true' : 'false'"
              @click="specialist = 'format-smith'"
            >
              Format Smith
            </button>
          </div>
          <span v-if="contextLabel" class="overlay-assistant-controls__context">
            <UIcon name="location_on" /> {{ contextLabel }}
          </span>
        </div>
      </template>
    </AssistantSurface>

    <template #below>
      <div v-if="showWelcome" class="chat-below-prompts">
        <button
          v-for="card in chatPromptCards"
          :key="card.label"
          class="chat-below-pill"
          @click="handlePromptClick(card)"
        >
          {{ card.label }}
        </button>
      </div>
    </template>
  </ChatBubble>
</template>

<script setup lang="ts">
import { ref, computed, watch } from "vue";
import { UCORE_BASE } from "../../api/base";
import { useIdentityStore } from "../../stores/identity";
import { useRoute, useRouter, RouterLink } from "vue-router";
import ToastOverlay from "../molecules/ToastOverlay.vue";
import AlertOverlay from "./AlertOverlay.vue";
import PopupOverlay from "./PopupOverlay.vue";
import StoriesOverlay from "./StoriesOverlay.vue";
import ChatBubble from "../molecules/ChatBubble.vue";
import AssistantSurface from "@/assistant-ui/AssistantSurface.vue";
import { useAssistantHost } from "@/assistant-ui/useAssistantHost";
import { uflowToolkit } from "@/assistant-ui/tools/uflow";
import UIcon from "../atoms/UIcon.vue";
import { useToast } from "../../composables/useToast";
import { useFeed } from "../../composables/useFeed";
import { useOverlay } from "../../composables/useOverlay";
import { useExtensionStore } from "../../stores/extensions";
import { useShellStore } from "../../stores/shell";
import { useWorkflowStore } from "../../stores/workflow";
import { useChatStore, type ModelOption } from "../../stores/chat";

const { toast } = useToast();
const { events } = useFeed();
const shell = useShellStore();
const route = useRoute();
const extStore = useExtensionStore();
const assistChat = useChatStore();

// Keep the global composer out of the full-page chat and isolated recipe.
const hideChatBubble = computed(() => route.name === "assistant" || route.name === "assistant-ui-recipe");

// ─── Context strip ───────────────────────────────────────────────
const contextLabel = computed(() => {
  const path = route.path;
  if (path.includes("/workflow")) return "Workflow";
  if (path.includes("/browserui")) return "Research";
  if (path.includes("/snackbar")) return "Snackbar";
  if (path.includes("/system")) return "Settings";
  if (path.includes("/documentation")) return "Knowledge";
  if (path.includes("/ucode")) return "uCode";
  return "Dashboard";
});

const currentTaskTitle = ref("");
const wf = useWorkflowStore();
watch(
  () => wf.selectedTask,
  (t) => {
    currentTaskTitle.value = (t as any)?.title ?? "";
  },
  { immediate: true },
);

// ─── Assistant (assistant-ui external-store runtime) ─────────────
const { runtime: assistantRuntime, cloudModel, specialist } = useAssistantHost();

interface PromptCard {
  label: string;
  prompt: string;
}

const chatPromptCards: PromptCard[] = [
  { label: "Explore a topic", prompt: "Explain what you know about " },
  { label: "Draft content", prompt: "Write a draft about " },
  { label: "Explain a concept", prompt: "Explain " },
  { label: "Plan a workflow", prompt: "Plan a workflow for " },
  { label: "Summarize text", prompt: "Summarize the following: " },
  { label: "Quick brainstorm", prompt: "Brainstorm ideas for " },
];

function handlePromptClick(card: PromptCard) {
  assistChat.input = card.prompt;
}

const router = useRouter();

function openFullAssistant() {
  shell.setChatMode("closed");
  void router.push({ path: "/assistant" });
}

const identity = useIdentityStore();
const cloudModels = ref<ModelOption[]>([]);
watch(() => shell.chatMode, async mode => {
  if (mode !== "floating") return;
  const profile = identity.activeProfileId;
  try {
    const result = await fetch(`${UCORE_BASE}/api/models/cloud`, { signal: AbortSignal.timeout(3000) });
    if (result.ok && profile === identity.activeProfileId) {
      cloudModels.value = (await result.json()).models ?? [];
    }
  } catch {
    // The local assistant remains usable while cloud inventory is unavailable.
  }
});
watch(() => identity.activeProfileId, () => {
  cloudModels.value = [];
});
const showWelcome = computed(() => !assistChat.input.trim());
const overlayWelcomeTitle = "OK Assistant";
const overlayContextSystem = computed(() => {
  const parts = [
    "You are the uDOS OK Assistant. Help with vaults, tasks, planning, and knowledge. Be concise and practical.",
    `Current surface: ${contextLabel.value}.`,
  ];
  if (currentTaskTitle.value) parts.push(`Current task: ${currentTaskTitle.value}.`);
  return parts.join(" ");
});

// ─── Feed event handlers ─────────────────────────────────────────
watch(
  () => events.value.at(-1),
  (event) => {
    if (!event) return;
    const overlay = useOverlay();

    switch (event.type) {
      // Skills
      case "skill_complete":
        toast(`✅ ${event.data.skill || "Skill"} completed`, "success", {
          duration: 4000,
        });
        break;
      case "skill_error":
        toast(
          `❌ ${event.data.skill || "Skill"} failed: ${event.data.error || ""}`,
          "error",
          { duration: 6000 },
        );
        break;

      // Extensions
      case "extension_online": {
        const id = event.data.id as string;
        extStore.markRunning(id, event.data.version as string | undefined);
        const name = event.data.name ?? id;
        toast(`${name} connected`, "info", { duration: 3000 });
        break;
      }
      case "extension_offline": {
        const id = event.data.id as string;
        extStore.markOffline(id);
        const name = event.data.name ?? id;
        toast(`${name} disconnected`, "warning", { duration: 4000 });
        break;
      }

      // Backend-initiated toasts
      case "toast": {
        const msg = event.data.message as string;
        if (msg) toast(msg, (event.data.type as any) || "info");
        break;
      }

      // Critical system alerts
      case "alert":
        overlay.showAlert({
          type: (event.data.level as any) || "warning",
          title: (event.data.title as string) || "System Alert",
          message: (event.data.message as string) || "",
        });
        break;
    }
  },
);
</script>

<style scoped>
.overlay-assistant-controls {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--usx-spacing-xs);
  max-width: 44rem;
  width: 100%;
  margin: 0 auto;
}
.overlay-assistant-controls__select {
  display: inline-flex;
  align-items: center;
  gap: var(--usx-spacing-xs);
  color: var(--usx-color-on-surface-muted);
  font-size: var(--usx-font-size-xs);
}
.overlay-assistant-controls__select select {
  background: var(--usx-color-surface);
  color: var(--usx-color-on-surface);
  border: var(--usx-border-width) solid var(--usx-color-border);
  border-radius: var(--usx-radius-sm);
  min-height: var(--usx-control-size-sm);
  padding: 0 var(--usx-spacing-xs);
  font-size: var(--usx-font-size-xs);
}
.overlay-assistant-controls__modes {
  display: inline-flex;
  gap: var(--usx-spacing-xs);
}
.overlay-assistant-controls__mode--active {
  background: color-mix(in srgb, var(--usx-color-primary) 14%, transparent);
  border-color: var(--usx-color-primary);
  color: var(--usx-color-primary);
}
.overlay-assistant-controls__context {
  display: inline-flex;
  align-items: center;
  gap: var(--usx-spacing-xs);
  color: var(--usx-color-on-surface-muted);
  font-size: var(--usx-font-size-xs);
  margin-left: auto;
}
</style>
