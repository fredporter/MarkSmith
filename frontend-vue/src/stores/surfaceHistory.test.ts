// @vitest-environment jsdom
import { beforeEach, expect, it } from "vitest";
import { finishWorkflow, lastSurfaceQuery, rememberSurface } from "./surfaceHistory";

beforeEach(() => localStorage.clear());

it("resumes the current list without replaying transient actions", () => {
  rememberSurface("/workflow", { tab: "tasks", binder: "hello", mission: "a", intake: "quick", file: "private" });
  rememberSurface("/documentation", { tab: "learning" });
  expect(lastSurfaceQuery("/workflow")).toEqual({ tab: "tasks", binder: "hello", mission: "a" });
  finishWorkflow({ mission: "a" });
  expect(lastSurfaceQuery("/workflow")).toEqual({});
  expect(lastSurfaceQuery("/documentation")).toEqual({ tab: "learning" });
});

it("a completed run resets Builder only if the user has not moved to another tab", () => {
  rememberSurface("/workflow", { tab: "queue" });
  finishWorkflow({ tab: "automation" });
  expect(lastSurfaceQuery("/workflow")).toEqual({ tab: "queue" });
  rememberSurface("/workflow", { tab: "automation" });
  finishWorkflow({ tab: "automation" });
  expect(lastSurfaceQuery("/workflow")).toEqual({});
});
