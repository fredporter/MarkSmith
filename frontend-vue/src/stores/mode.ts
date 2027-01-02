/**
 * Developer Mode swap (Fred, 2026-12-18).
 * Developer Mode on: the same user profile stays signed in, but the
 * Wizard role/workspace swaps in — Workflow Skills are replaced by
 * Dev Skills and User Workflow by the Dev flow/roadmap/tasks.
 * Device Skills stay device-owned (SnackMachine) in both modes.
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

export interface ModeEntry {
  id?: string | null;
  title?: string | null;
  name?: string | null;
  binder?: string | null;
  board?: string | null;
  mission?: string | null;
  mission_id?: string | null;
  workspace?: string | null;
  workflowType?: string | null;
  workflow_type?: string | null;
  tags?: string[] | null;
  kind?: string | null;
  source_id?: string | null;
  workflow_id?: string | null;
  workflow_name?: string | null;
  schedule_id?: string | null;
  result_ref?: Record<string, unknown> | null;
}

/** Queue kinds that are system/developer work, never User Workflow work. */
const DEVELOPER_QUEUE_KINDS = new Set(["sync", "model-download", "app", "app-run"]);
const DEVELOPER_TEXT =
  /(wizard|developer|dev-board|dev-tasks|marksmith|snackbar|feedmachine|publishsmith|ucode|uengineering|sonic-?screwdriver)|(^|[^a-z])(dev|engineering)([^a-z]|$)/;

/**
 * Developer entries: wizard workspace / dev boards / MarkSmith-family work /
 * system queue jobs. Everything else is User Workflow work. The two lanes
 * are mutually hidden (Fred): Developer Mode on shows developer entries
 * only, off shows user entries only — see entryVisibleInMode.
 */
export function isDeveloperEntry(entry: ModeEntry): boolean {
  const workflowType = String(entry.workflowType || entry.workflow_type || "").toLowerCase();
  if (workflowType === "developer" || workflowType === "system") return true;
  if (entry.kind && DEVELOPER_QUEUE_KINDS.has(entry.kind)) return true;
  const tags = (entry.tags || []).map((tag) => String(tag).toLowerCase());
  if (tags.some((tag) => ["developer", "dev", "wizard", "engineering", "uengineering"].includes(tag))) return true;
  const ref = entry.result_ref || {};
  const n = [
    entry.id, entry.title, entry.name, entry.binder, entry.board,
    entry.mission, entry.mission_id, entry.workspace, entry.source_id,
    entry.workflow_id, entry.workflow_name, entry.schedule_id,
    typeof ref.binder === "string" ? ref.binder : "",
    typeof ref.workflow_id === "string" ? ref.workflow_id : "",
  ].join(" ").toLowerCase();
  return DEVELOPER_TEXT.test(n);
}

/** Mutually hidden lanes: an entry shows only in its own mode. */
export function entryVisibleInMode(entry: ModeEntry, developer: boolean): boolean {
  return isDeveloperEntry(entry) === developer;
}
