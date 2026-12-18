import { beforeEach, expect, it, vi } from "vitest";
import { createPinia, setActivePinia } from "pinia";
import { useChipScheduler } from "./chipScheduler";
import { useWorkflowStore, type WorkflowRun } from "./workflow";

beforeEach(() => setActivePinia(createPinia()));

function fixture() {
  const wf = useWorkflowStore();
  wf.workflowDefinitions = ["a", "b"].map(id => ({
    id, name: id, description: "", schedule: "manual", steps: [], created_at: id, updated_at: id,
    recipe_version_hash: id, recipe_text: 'RECIPE "' + id + '"\nINPUT $FILE AS inbox.item',
  }));
  const plan = useChipScheduler();
  for (const chip of plan.library) plan.add(chip.id);
  return { wf, plan };
}

it("requires inputs and invalidates a build on changes", () => {
  const { plan } = fixture();
  plan.build();
  expect(plan.problem).toContain("$FILE");
  for (const slot of plan.sequence) slot.input.FILE = "document";
  plan.build();
  expect(plan.built).toBe(true);
  plan.sequence[0].input.FILE = "another";
  expect(plan.built).toBe(false);
  plan.sequence[0].dependencies.push("b");
  plan.sequence[1].dependencies.push("a");
  plan.build();
  expect(plan.built).toBe(false);
});

it("waits for completion and stops after a failed chip", async () => {
  vi.useFakeTimers();
  try {
    const { wf, plan } = fixture();
    for (const slot of plan.sequence) slot.input.FILE = "document";
    const start = vi.spyOn(wf, "runRecipeOnce").mockResolvedValue("run-a");
    wf.workflowRuns = [{ run_id: "run-a", status: "running" } as WorkflowRun];
    vi.spyOn(wf, "fetchWorkflowRuns").mockImplementation(async () => {
      wf.workflowRuns[0].status = "failed";
    });
    plan.build();
    const run = plan.run();
    await plan.run();
    expect(start).toHaveBeenCalledTimes(1);
    await vi.advanceTimersByTimeAsync(1000);
    await run;
    expect(start).toHaveBeenCalledTimes(1);
    expect(plan.problem).toContain("failed");
    expect(plan.built).toBe(false);
  } finally { vi.useRealTimers(); }
});
