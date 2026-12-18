import { describe, expect, it } from "vitest";
import { modeFor, skillLane, workflowTabLabel } from "./mode";

describe("Developer Mode swap", () => {
  it("off is User Workflow + Workflow Skills", () => {
    expect(modeFor(false)).toMatchObject({ roleLabel: "User", skillsLabel: "Workflow Skills", workflowLabel: "User Workflow" });
    expect(workflowTabLabel("skills", "Skills", false)).toBe("Skills");
  });
  it("on swaps Wizard role, Dev Skills and Dev Flow", () => {
    expect(modeFor(true)).toMatchObject({ roleLabel: "Wizard", workspace: "wizard", skillsLane: "dev", skillsLabel: "Dev Skills", workflowLabel: "Dev Flow" });
    expect(workflowTabLabel("mission-control", "Control", true)).toBe("Dev Flow");
    expect(workflowTabLabel("skills", "Skills", true)).toBe("Dev Skills");
    expect(workflowTabLabel("kanban", "Tasks", true)).toBe("Dev Tasks");
  });
  it("Device Skills stay device in both modes", () => {
    expect(skillLane("device_research")).toBe("device");
    expect(skillLane("snackbar_clipboard")).toBe("device");
    expect(skillLane("usx-recipe")).toBe("dev");
    expect(skillLane("knowledge-curation")).toBe("workflow");
  });
});
