import { describe, expect, it } from "vitest";
import { entryVisibleInMode, isDeveloperEntry, modeFor, skillLane, workflowTabLabel } from "./mode";

describe("Developer Mode swap", () => {
  it("off is User Workflow + Workflow Skills", () => {
    expect(modeFor(false)).toMatchObject({ roleLabel: "User", skillsLabel: "Workflow Skills", workflowLabel: "User Workflow" });
    expect(workflowTabLabel("skills", "Skills", false)).toBe("Skills");
  });
  it("on swaps Wizard role, Developer Skills and Developer", () => {
    expect(modeFor(true)).toMatchObject({ roleLabel: "Wizard", workspace: "wizard", skillsLane: "dev", skillsLabel: "Developer Skills", workflowLabel: "Developer" });
    expect(workflowTabLabel("mission-control", "Control", true)).toBe("Developer");
    expect(workflowTabLabel("skills", "Skills", true)).toBe("Skills");
    expect(workflowTabLabel("kanban", "Tasks", true)).toBe("Tasks");
  });
  it("Device Skills stay device in both modes", () => {
    expect(skillLane("device_research")).toBe("device");
    expect(skillLane("snackbar_clipboard")).toBe("device");
    expect(skillLane("usx-recipe")).toBe("dev");
    expect(skillLane("knowledge-curation")).toBe("workflow");
  });
});

describe("mutually hidden user/developer lanes", () => {
  it("classifies developer tasks, boards and system queue jobs as developer", () => {
    expect(isDeveloperEntry({ title: "Fix MarkSmith queue", board: "inbox" })).toBe(true);
    expect(isDeveloperEntry({ board: "dev" })).toBe(true);
    expect(isDeveloperEntry({ binder: "wizard" })).toBe(true);
    expect(isDeveloperEntry({ workflowType: "developer", title: "Anything" })).toBe(true);
    expect(isDeveloperEntry({ kind: "sync", title: "vault_sync", source_id: "vault_sync" })).toBe(true);
    expect(isDeveloperEntry({ kind: "model-download", title: "Download m:1b" })).toBe(true);
    expect(isDeveloperEntry({ workflow_id: "marksmith-nightly", schedule_id: "sched-1" })).toBe(true);
  });
  it("classifies neutral show/mission work as user", () => {
    expect(isDeveloperEntry({ title: "Book venue", board: "inbox", binder: "baby-shark-live" })).toBe(false);
    expect(isDeveloperEntry({ kind: "research", title: "https://example.com", mission_id: "mission-1" })).toBe(false);
    expect(isDeveloperEntry({ workflow_id: "archive", workflow_name: "Archive" })).toBe(false);
  });
  it("shows each entry only in its own mode", () => {
    const user = { title: "Book venue", binder: "fst" };
    const dev = { title: "Fix SnackMachine queue", binder: "wizard" };
    expect(entryVisibleInMode(user, false)).toBe(true);
    expect(entryVisibleInMode(user, true)).toBe(false);
    expect(entryVisibleInMode(dev, true)).toBe(true);
    expect(entryVisibleInMode(dev, false)).toBe(false);
  });
});
