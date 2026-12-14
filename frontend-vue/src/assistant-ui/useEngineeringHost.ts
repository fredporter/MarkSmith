/**
 * @module assistant-ui/useEngineeringHost
 * @description Hosts the uEngineering-domain assistant runtime for the
 * standalone embed mount (?embed=uengineering).
 *
 * Isolation: this runtime, its threads, and the engineering.* toolkit are
 * fully separate from the uFlow overlay/page runtime. Replies go through
 * uCore's /api/assistant/chat with an engineering system context prepended
 * as a user/assistant pair (the backend accepts text messages only).
 * Approved card decisions are forwarded to uEngineering via the uCore
 * proxy (POST /api/assistant/engineering/decide), which re-validates.
 */
import { onBeforeUnmount, onMounted, ref } from "vue";
import { UCORE_BASE } from "@/api/base";
import { createAssistantRuntime, type AssistantRuntimeHandle } from "./runtime";

export interface EngineeringContext {
  board: string;
  card: string;
  title: string;
  revision: number;
  commit: string;
}

const ENGINEERING_SYSTEM =
  "You are the uEngineering review assistant inside uDOS. Help the operator review cards in Review: summarise the work, check evidence, and propose approve or send-back decisions. You never approve anything yourself — the operator confirms in the thread, and uEngineering re-checks revision, commit, and CI before recording a decision. Be concise.";

let shared: AssistantRuntimeHandle | null = null;

export function useEngineeringHost() {
  const context = ref<EngineeringContext | null>(null);

  if (!shared) {
    shared = createAssistantRuntime({
      domain: "engineering",
      replyTransport: async (text, history, onChunk) => {
        const messages = [
          { role: "user", content: ENGINEERING_SYSTEM },
          { role: "assistant", content: "Understood. I will help review cards and propose decisions for your confirmation." },
          ...history.slice(-6),
        ];
        const response = await fetch(`${UCORE_BASE}/api/assistant/chat`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ messages }),
          signal: AbortSignal.timeout(100000),
        });
        if (!response.ok) {
          throw new Error((await response.text()).slice(0, 240) || "Assistant is unavailable.");
        }
        const data = await response.json();
        onChunk(String(data.content ?? ""));
      },
    });
  }

  function onMessage(event: MessageEvent): void {
    if (event.source !== window.parent) return;
    const data = (event.data ?? {}) as { type?: string } & Partial<EngineeringContext>;
    if (data.type !== "udoc:engineering-context") return;
    if (typeof data.board === "string" && typeof data.card === "string") {
      context.value = {
        board: data.board,
        card: data.card,
        title: typeof data.title === "string" ? data.title : "",
        revision: typeof data.revision === "number" ? data.revision : 0,
        commit: typeof data.commit === "string" ? data.commit : "",
      };
    }
  }

  onMounted(() => {
    window.addEventListener("message", onMessage);
    window.parent.postMessage({ type: "udoc:engineering-ready" }, "*");
  });
  onBeforeUnmount(() => {
    window.removeEventListener("message", onMessage);
  });

  /** Forwards an approved decision to uEngineering via the uCore proxy. */
  async function forwardDecision(
    decision: { approved: boolean; reason?: string },
  ): Promise<{ ok: boolean; notice: string }> {
    const ctx = context.value;
    if (!ctx) return { ok: false, notice: "No engineering card context." };
    const response = await fetch(`${UCORE_BASE}/api/assistant/engineering/decide`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        board: ctx.board,
        card: ctx.card,
        revision: ctx.revision,
        commit: ctx.commit,
        intent: decision.approved ? "approve" : "park",
        reason: decision.reason ?? "",
      }),
      signal: AbortSignal.timeout(30000),
    });
    if (!response.ok) {
      return { ok: false, notice: (await response.text()).slice(0, 240) || "Decision rejected." };
    }
    const data = (await response.json().catch(() => null)) as { ok?: boolean; notice?: string } | null;
    return { ok: data?.ok === true, notice: data?.notice ?? "" };
  }

  return {
    runtime: shared.runtime,
    context,
    forwardDecision,
  };
}
