/**
 * @module assistant-ui/runtime
 * @description External-store runtime for @assistant-ui/vue.
 *
 * Owns thread/message state for one assistant domain (uFlow user workflows
 * by default) and drives the Vue primitives through RuntimeAdapter. Replies
 * stream from the existing uCore endpoints — POST /api/assistant/chat for the
 * local assistant, the Snackbar chat stream for a selected cloud model — so
 * profile capabilities, Ollama fallback, and history persistence stay with
 * the backend and the Pinia chat store's history API.
 */
import type {
  AppendMessage,
  ExternalStoreAdapter,
  ThreadMessageLike,
} from "@assistant-ui/core";
import {
  AssistantRuntimeImpl,
  ExternalStoreRuntimeCore,
} from "@assistant-ui/core/internal";
import { UCORE_BASE } from "@/api/base";
import { streamChat } from "@/stores/chat";

export interface AssistantMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  createdAt: string;
}

export interface AssistantThread {
  id: string;
  title: string;
  messages: AssistantMessage[];
  createdAt: string;
  updatedAt: string;
}

export interface AssistantRuntimeOptions {
  /** Domain label used in generated ids and thread titles. */
  domain?: string;
  /** Cloud model id streamed via the Snackbar endpoint; empty = local assistant. */
  getCloudModel?: () => string;
  /** Specialist forwarded to /api/assistant/chat (e.g. "format-smith"). */
  getSpecialist?: () => string;
  /**
   * Custom reply transport. When supplied it replaces the built-in uCore
   * chat calls; `onChunk` receives streamed text. Used by the uEngineering
   * embed, whose backend contract differs from /api/assistant/chat.
   */
  replyTransport?: (
    text: string,
    history: { role: string; content: string }[],
    onChunk: (chunk: string) => void,
  ) => Promise<void>;
  /** Called after every mutation so the host can persist history. */
  onChange?: (threads: AssistantThread[], activeThreadId: string) => void;
  /** Initial threads (e.g. restored history). A fresh thread is added if empty. */
  initialThreads?: AssistantThread[];
  initialThreadId?: string;
}

let counter = 0;
function freshId(prefix: string): string {
  counter += 1;
  return `${prefix}-${Date.now().toString(36)}-${counter.toString(36)}`;
}

function messageText(message: AppendMessage): string {
  return message.content
    .map((part) => (part.type === "text" ? part.text : ""))
    .join("");
}

export function convertAssistantMessage(
  message: AssistantMessage,
): ThreadMessageLike {
  return {
    id: message.id,
    role: message.role,
    createdAt: new Date(message.createdAt),
    content: [{ type: "text", text: message.content }],
    ...(message.role === "assistant"
      ? { status: { type: "complete" as const, reason: "stop" as const } }
      : {}),
  };
}

export function createAssistantRuntime(options: AssistantRuntimeOptions = {}) {
  const domain = options.domain ?? "uflow";
  const now = () => new Date().toISOString();

  let threads: AssistantThread[] = [...(options.initialThreads ?? [])];
  if (!threads.length) {
    threads = [
      { id: freshId(`${domain}-thread`), title: "", messages: [], createdAt: now(), updatedAt: now() },
    ];
  }
  let currentId =
    options.initialThreadId && threads.some((t) => t.id === options.initialThreadId)
      ? options.initialThreadId
      : threads[0]!.id;
  let isRunning = false;
  let cancelled = false;
  let runSeq = 0;

  const current = (): AssistantThread =>
    threads.find((t) => t.id === currentId) ?? threads[0]!;
  const updateCurrent = (updater: (thread: AssistantThread) => AssistantThread) => {
    threads = threads.map((t) => (t.id === currentId ? updater(t) : t));
  };
  const emitChange = () => options.onChange?.(threads, currentId);

  const makeAdapter = (): ExternalStoreAdapter<AssistantMessage> => ({
    messages: current().messages,
    isRunning,
    convertMessage: convertAssistantMessage,
    setMessages: (next) => {
      updateCurrent((thread) => ({ ...thread, messages: [...next], updatedAt: now() }));
      sync();
      emitChange();
    },
    onNew: async (message) => {
      const text = messageText(message).trim();
      if (!text) return;
      appendUser(text);
      await reply(text);
    },
    onEdit: async (message) => {
      const text = messageText(message).trim();
      if (!text) return;
      const thread = current();
      const sourceIndex = thread.messages.findIndex((m) => m.id === message.sourceId);
      const parentIndex = message.parentId
        ? thread.messages.findIndex((m) => m.id === message.parentId)
        : -1;
      const cut = sourceIndex >= 0 ? sourceIndex : parentIndex >= 0 ? parentIndex + 1 : 0;
      updateCurrent((t) => ({ ...t, messages: t.messages.slice(0, cut) }));
      appendUser(text);
      await reply(text);
    },
    onReload: async (parentId) => {
      const thread = current();
      const parentIndex = parentId
        ? thread.messages.findIndex((m) => m.id === parentId)
        : thread.messages.length - 1;
      const sliced = thread.messages.slice(0, Math.max(parentIndex + 1, 0));
      const lastUser = [...sliced].reverse().find((m) => m.role === "user");
      updateCurrent((t) => ({ ...t, messages: sliced }));
      sync();
      if (lastUser) await reply(lastUser.content);
    },
    onCancel: async () => {
      cancelled = true;
      isRunning = false;
      sync();
    },
    adapters: {
      threadList: {
        threadId: currentId,
        threads: threads.map((t) => ({
          status: "regular" as const,
          id: t.id,
          title: t.title || "New conversation",
        })),
        onSwitchToThread: (threadId) => {
          if (!threads.some((t) => t.id === threadId)) return;
          cancelled = true;
          isRunning = false;
          currentId = threadId;
          sync();
          emitChange();
        },
        onSwitchToNewThread: () => {
          cancelled = true;
          isRunning = false;
          const thread: AssistantThread = {
            id: freshId(`${domain}-thread`),
            title: "",
            messages: [],
            createdAt: now(),
            updatedAt: now(),
          };
          threads = [...threads, thread];
          currentId = thread.id;
          sync();
          emitChange();
        },
        onRename: (threadId, newTitle) => {
          threads = threads.map((t) =>
            t.id === threadId ? { ...t, title: newTitle } : t,
          );
          sync();
          emitChange();
        },
        onDelete: (threadId) => {
          threads = threads.filter((t) => t.id !== threadId);
          if (!threads.length) {
            threads = [
              { id: freshId(`${domain}-thread`), title: "", messages: [], createdAt: now(), updatedAt: now() },
            ];
          }
          if (currentId === threadId) currentId = threads[0]!.id;
          sync();
          emitChange();
        },
      },
    },
  });

  const core = new ExternalStoreRuntimeCore(makeAdapter());
  const sync = () => core.setAdapter(makeAdapter());

  function appendUser(text: string) {
    updateCurrent((thread) => ({
      ...thread,
      title: thread.title || text.slice(0, 60),
      updatedAt: now(),
      messages: [
        ...thread.messages,
        { id: freshId("user"), role: "user", content: text, createdAt: now() },
      ],
    }));
    sync();
    emitChange();
  }

  function appendAssistantPlaceholder(): string {
    const id = freshId("assistant");
    updateCurrent((thread) => ({
      ...thread,
      updatedAt: now(),
      messages: [
        ...thread.messages,
        { id, role: "assistant", content: "", createdAt: now() },
      ],
    }));
    sync();
    return id;
  }

  function setAssistantText(id: string, text: string) {
    updateCurrent((thread) => ({
      ...thread,
      messages: thread.messages.map((m) =>
        m.id === id ? { ...m, content: text } : m,
      ),
    }));
    sync();
  }

  async function reply(text: string): Promise<void> {
    const runId = ++runSeq;
    const replyThreadId = currentId;
    cancelled = false;
    isRunning = true;
    sync();
    const assistantId = appendAssistantPlaceholder();
    let accumulated = "";
    const alive = () => !cancelled && runSeq === runId && currentId === replyThreadId;
    try {
      if (options.replyTransport) {
        const history = current()
          .messages.filter((m) => m.id !== assistantId)
          .map(({ role, content }) => ({ role, content }));
        await options.replyTransport(text, history, (chunk) => {
          if (!alive()) return;
          accumulated += chunk;
          setAssistantText(assistantId, accumulated);
        });
      } else if ((options.getCloudModel?.() ?? "")) {
        const history = current()
          .messages.filter((m) => m.id !== assistantId)
          .map(({ role, content }) => ({ role, content }));
        await streamChat(text, options.getCloudModel?.() ?? "", history, (chunk) => {
          if (!alive()) return;
          accumulated += chunk;
          setAssistantText(assistantId, accumulated);
        });
      } else {
        const history = current()
          .messages.filter((m) => m.id !== assistantId)
          .map(({ role, content }) => ({ role, content }));
        const payload: { messages: { role: string; content: string }[]; specialist?: string } =
          { messages: history };
        const specialist = options.getSpecialist?.() ?? "";
        if (specialist) payload.specialist = specialist;
        const response = await fetch(`${UCORE_BASE}/api/assistant/chat`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload),
          signal: AbortSignal.timeout(100000),
        });
        if (!response.ok) {
          if (response.status === 401) throw new Error("Choose a local profile to use the assistant.");
          if (response.status === 404) throw new Error("Restart uCore to load assistant chat.");
          if (response.status === 504) throw new Error("The local model timed out. Check the Ollama service.");
          throw new Error((await response.text()).slice(0, 240) || "Assistant is unavailable.");
        }
        const data = await response.json();
        accumulated = String(data.content ?? "");
        if (alive()) setAssistantText(assistantId, accumulated);
      }
      if (!accumulated && alive()) {
        setAssistantText(assistantId, "No response received.");
      }
    } catch (error) {
      if (alive()) {
        const message =
          error instanceof TypeError
            ? "Could not reach uCore."
            : error instanceof Error
              ? error.message
              : "Assistant is unavailable.";
        setAssistantText(assistantId, accumulated ? `${accumulated}\n\n${message}` : message);
      }
    } finally {
      if (runSeq === runId) {
        isRunning = false;
        sync();
        emitChange();
      }
    }
  }

  const runtime = new AssistantRuntimeImpl(core);
  return {
    runtime,
    getThreads: () => threads,
    getActiveThreadId: () => currentId,
    sync,
  };
}

export type AssistantRuntimeHandle = ReturnType<typeof createAssistantRuntime>;
