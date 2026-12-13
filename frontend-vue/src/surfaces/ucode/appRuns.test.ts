import { describe, expect, it, vi } from "vitest";
import {
  describeRun,
  fetchAppRun,
  fetchAppRuns,
  followAppRunLogs,
  isTerminalRun,
  normalizeLogPage,
  normalizeRun,
} from "./appRuns";

const RUN = {
  id: "run-1",
  app_id: "demo-app",
  title: "Run Demo App",
  state: "running",
  error: null,
  exit_code: null,
  attempts: 1,
  mission_id: "b03bbc72-3588-413c-a398-4d2da1efaa2c",
  created: "2026-12-13T00:00:00+00:00",
  outputs: [{ path: "result.txt", bytes: 12 }],
};

function jsonResponse(body: unknown, ok = true): Response {
  return { ok, json: async () => body } as Response;
}

describe("app run normalisation", () => {
  it("normalises a run record, keeping mission and outputs verbatim", () => {
    const run = normalizeRun(RUN);
    expect(run).toMatchObject({
      id: "run-1",
      appId: "demo-app",
      state: "running",
      attempts: 1,
      missionId: "b03bbc72-3588-413c-a398-4d2da1efaa2c",
    });
    expect(run?.outputs).toEqual([{ path: "result.txt", bytes: 12 }]);
  });

  it("drops unusable rows and empty-output noise", () => {
    expect(normalizeRun(null)).toBeNull();
    expect(normalizeRun({ state: "queued" })).toBeNull();
    expect(normalizeRun({ ...RUN, outputs: [{ path: "", bytes: 1 }, null] })?.outputs).toEqual([]);
  });

  it("describes terminal and live states honestly", () => {
    expect(describeRun(normalizeRun({ ...RUN, state: "completed", exit_code: 0 })!)).toBe("completed · exit 0");
    expect(describeRun(normalizeRun({ ...RUN, state: "failed", error: "boom" })!)).toBe("failed · boom");
    expect(isTerminalRun({ state: "timed_out" })).toBe(true);
    expect(isTerminalRun({ state: "running" })).toBe(false);
    expect(isTerminalRun(null)).toBe(false);
  });

  it("normalises log pages with a sane resume offset", () => {
    expect(normalizeLogPage({ lines: ["a"], total_lines: 5, next_offset: 5, state: "running" }, 4)).toEqual({
      lines: ["a"],
      totalLines: 5,
      nextOffset: 5,
      state: "running",
      truncated: false,
    });
    expect(normalizeLogPage({ lines: ["x"] }, 2).nextOffset).toBe(3);
    expect(normalizeLogPage(null, 0).lines).toEqual([]);
  });
});

describe("app run reads (read-only client)", () => {
  it("fetches and normalises the run list for one app", async () => {
    const fetchFn = vi.fn(async () => jsonResponse({ runs: [RUN, { nope: true }] })) as unknown as typeof fetch;
    const runs = await fetchAppRuns("demo-app", fetchFn);
    expect(runs).toHaveLength(1);
    expect(runs[0].id).toBe("run-1");
    const url = String((fetchFn as unknown as ReturnType<typeof vi.fn>).mock.calls[0][0]);
    expect(url).toContain("/api/catalogue/demo-app/runs");
  });

  it("rejects when the server refuses the read", async () => {
    const fetchFn = vi.fn(async () => jsonResponse({ error: "no" }, false)) as unknown as typeof fetch;
    await expect(fetchAppRuns("demo-app", fetchFn)).rejects.toThrow("run list unavailable");
  });

  it("follows logs by offset+wait and returns the resume offset", async () => {
    const fetchFn = vi.fn(async () =>
      jsonResponse({ lines: ["two"], total_lines: 2, next_offset: 2, state: "completed" }),
    ) as unknown as typeof fetch;
    const page = await followAppRunLogs("demo-app", "run-1", 1, 10, fetchFn);
    expect(page.lines).toEqual(["two"]);
    expect(page.nextOffset).toBe(2);
    expect(page.state).toBe("completed");
    const url = String((fetchFn as unknown as ReturnType<typeof vi.fn>).mock.calls[0][0]);
    expect(url).toContain("offset=1");
    expect(url).toContain("wait=10");
    expect(url).toContain("/runs/run-1/logs");
  });

  it("reads a single run for status refresh", async () => {
    const fetchFn = vi.fn(async () => jsonResponse({ ...RUN, state: "completed", exit_code: 0 })) as unknown as typeof fetch;
    const run = await fetchAppRun("demo-app", "run-1", fetchFn);
    expect(run?.state).toBe("completed");
    expect(run?.exitCode).toBe(0);
  });
});
