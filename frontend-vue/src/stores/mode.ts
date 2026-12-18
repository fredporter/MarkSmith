/**
 * Developer Mode swap (Fred, 2026-12-18).
 * Developer Mode on: the same user profile stays signed in, but the
 * Wizard role/workspace swaps in — Workflow Skills are replaced by
 * Dev Skills and User Workflow by the Dev flow/roadmap/tasks.
 * Device Skills stay device-owned (Snackbar) in both modes.
 * This is presentation/workspace selection only; server capability
 * still comes from the profile role, never from this toggle.
 */
export type SkillLane = "device" | "workflow" | "dev";

export interface ModeView {
  developer: boolean;
  roleLabel: string;
  workspace: string;
  skillsLane: SkillLane;
  skillsLabel: string;
  workflowLabel: string;
}

export function modeFor(developer: boolean): ModeView {
  return developer
    ? { developer: true, roleLabel: "Wizard", workspace: "wizard",
        skillsLane: "dev", skillsLabel: "Developer Skills", workflowLabel: "Developer" }
    : { developer: false, roleLabel: "User", workspace: "user",
        skillsLane: "workflow", skillsLabel: "Workflow Skills", workflowLabel: "User Workflow" };
}

const DEV_TAB_LABELS: Record<string, string> = {
  "mission-control": "Developer",
  kanban: "Tasks",
  skills: "Skills",
  queue: "Queue",
  editor: "Editor",
};

export function workflowTabLabel(id: string, fallback: string, developer: boolean): string {
  return developer ? (DEV_TAB_LABELS[id] ?? fallback) : fallback;
}

/** Classify a skill/tool id into its lane; Device stays device. */
export function skillLane(id: string): SkillLane {
  const n = id.toLowerCase();
  if (/(device|snackbar|apple|clipboard|popcorn|sonic|bitchat)/.test(n)) return "device";
  if (/(usx|gridcore|wizard|git|lint|code|engineering|dev)/.test(n)) return "dev";
  return "workflow";
}

/** Developer entries: wizard workspace / dev boards. User mission binders never mix in. */
export function isDeveloperEntry(entry: { id?: string; title?: string; binder?: string; board?: string }): boolean {
  const n = [entry.id, entry.title, entry.binder, entry.board].join(" ").toLowerCase();
  return /(wizard|developer|dev-board|dev-tasks|marksmith|snackbar|feedmachine|publishsmith|ucode)/.test(n);
}
