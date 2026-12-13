/**
 * @module assistant-ui/useAssistantHost
 * @description Hosts one assistant-ui runtime for the uFlow domain.
 *
 * Created once by OverlayLayer (the global mount) and reused by the
 * full-page /assistant route, so overlay and page share one thread list.
 * History persists through the existing chat-history API, keyed by profile.
 */
import { onBeforeUnmount, ref, watch } from "vue";
import { useChatStore } from "@/stores/chat";
import { useIdentityStore } from "@/stores/identity";
import {
  createAssistantRuntime,
  type AssistantRuntimeHandle,
  type AssistantThread,
} from "./runtime";

let shared: AssistantRuntimeHandle | null = null;
let sharedCloudModel: string | null = null;
let sharedSpecialist: string | null = null;

function toThreads(conversations: unknown): AssistantThread[] {
  if (!Array.isArray(conversations)) return [];
  return conversations
    .filter((c): c is Record<string, unknown> => !!c && typeof c === "object")
    .map((c) => ({
      id: String(c.id ?? ""),
      title: String(c.title ?? ""),
      createdAt: String(c.createdAt ?? new Date().toISOString()),
      updatedAt: String(c.updatedAt ?? c.createdAt ?? new Date().toISOString()),
      messages: Array.isArray(c.messages)
        ? (c.messages as Record<string, unknown>[])
            .filter((m) => m && typeof m === "object")
            .map((m) => ({
              id: String(m.id ?? ""),
              role: (m.role === "assistant" ? "assistant" : "user") as "user" | "assistant",
              content: String(m.content ?? ""),
              createdAt: String(m.timestamp ?? m.createdAt ?? new Date().toISOString()),
            }))
        : [],
    }))
    .filter((t) => t.id);
}

export function useAssistantHost() {
  const chatStore = useChatStore();
  const identity = useIdentityStore();
  const cloudModel = ref("");
  const specialist = ref<"" | "format-smith">("");

  if (!shared) {
    sharedCloudModel = "";
    sharedSpecialist = "";
    shared = createAssistantRuntime({
      domain: "uflow",
      getCloudModel: () => sharedCloudModel ?? "",
      getSpecialist: () => sharedSpecialist ?? "",
      initialThreads: toThreads(chatStore.conversations),
      initialThreadId: chatStore.activeConversation ?? undefined,
      onChange: (threads, activeThreadId) => {
        chatStore.conversations = threads.map((t) => ({
          id: t.id,
          title: t.title || "New conversation",
          model: chatStore.selectedModel,
          createdAt: t.createdAt,
          updatedAt: t.updatedAt,
          messages: t.messages.map((m) => ({
            id: m.id,
            role: m.role,
            content: m.content,
            timestamp: new Date(m.createdAt),
          })),
        }));
        chatStore.activeConversation = activeThreadId;
        void chatStore.persistHistory();
      },
    });
  }

  watch(cloudModel, (v) => {
    sharedCloudModel = v;
  });
  watch(specialist, (v) => {
    sharedSpecialist = v;
  });
  watch(
    () => identity.activeProfileId,
    () => {
      cloudModel.value = "";
      specialist.value = "";
    },
  );

  onBeforeUnmount(() => {
    // The shared runtime intentionally outlives individual mounts so the
    // overlay and the /assistant page keep one conversation list.
  });

  return {
    runtime: shared.runtime,
    cloudModel,
    specialist,
  };
}
