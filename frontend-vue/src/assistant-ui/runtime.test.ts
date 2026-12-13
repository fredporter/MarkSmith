// @vitest-environment jsdom
import { beforeEach, describe, expect, it, vi } from "vitest";
import {
  convertAssistantMessage,
  createAssistantRuntime,
  type AssistantMessage,
} from "./runtime";

function msg(overrides: Partial<AssistantMessage> = {}): AssistantMessage {
  return {
    id: "m1",
    role: "user",
    content: "hello",
    createdAt: "2026-01-01T00:00:00.000Z",
    ...overrides,
  };
}

describe("convertAssistantMessage", () => {
  it("maps a user message to a text part with stable id", () => {
    const like = convertAssistantMessage(msg());
    expect(like.id).toBe("m1");
    expect(like.role).toBe("user");
    expect(like.content).toEqual([{ type: "text", text: "hello" }]);
    expect(like.status).toBeUndefined();
  });

  it("marks assistant messages complete with a stop reason", () => {
    const like = convertAssistantMessage(msg({ role: "assistant", content: "hi" }));
    expect(like.status).toEqual({ type: "complete", reason: "stop" });
  });
});

describe("createAssistantRuntime reply flow", () => {
  beforeEach(() => {
    vi.unstubAllGlobals();
  });

  it("appends the user message and the local assistant reply", async () => {
    const fetchMock = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({ content: "local reply" }),
    });
    vi.stubGlobal("fetch", fetchMock);
    const changes: string[] = [];
    const handle = createAssistantRuntime({
      onChange: (_threads, activeId) => changes.push(activeId),
    });

    handle.runtime.thread.append("hello there");
    // append is fire-and-forget in the runtime; wait for the fetch round-trip.
    await vi.waitFor(() => {
      const threads = handle.getThreads();
      const active = threads.find((t) => t.id === handle.getActiveThreadId());
      expect(active?.messages.some((m) => m.content === "local reply")).toBe(true);
    });
    const active = handle.getThreads().find((t) => t.id === handle.getActiveThreadId());
    expect(active?.messages.map((m) => m.role)).toEqual(["user", "assistant"]);
    expect(fetchMock).toHaveBeenCalledWith(
      expect.stringContaining("/api/assistant/chat"),
      expect.objectContaining({ method: "POST" }),
    );
    expect(changes.length).toBeGreaterThan(0);
  });

  it("surfaces a backend error as an assistant message instead of hanging", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue({
        ok: false,
        status: 503,
        text: async () => "down",
      }),
    );
    const handle = createAssistantRuntime({});
    handle.runtime.thread.append("ping");
    await vi.waitFor(() => {
      const active = handle.getThreads().find((t) => t.id === handle.getActiveThreadId());
      expect(active?.messages.at(-1)?.content).toContain("down");
    });
  });
});
