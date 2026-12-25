/**
 * Feedmachine surface sections.
 *
 * One canonical home for the section vocabulary so deep links written by
 * older surfaces keep landing in the right place: interests arrive from
 * Settings and tab=social from the retired uiHub dashboard tab.
 *
 * Workspace settings are NOT a Feedmachine section any more (Fred,
 * 2026-12-25, entry 55): they render in place under System > Workspace,
 * and the old Feedmachine workspace links redirect there — one settings
 * surface, never a duplicate. `isWorkspaceSettingsLink` names those
 * legacy links for the router guard.
 */
export type FeedmachineSection =
  | "feeds"
  | "interests"
  | "social"
  | "dispatch";

export const FEEDMACHINE_TABS: Array<{
  id: FeedmachineSection;
  label: string;
  icon: string;
}> = [
  { id: "feeds", label: "Feeds", icon: "rss_feed" },
  { id: "interests", label: "Interests", icon: "interests" },
  { id: "social", label: "Social", icon: "share" },
  { id: "dispatch", label: "Dispatch", icon: "send" },
];

const SECTION_ALIASES: Record<string, FeedmachineSection> = {
  feeds: "feeds",
  feed: "feeds",
  interests: "interests",
  interest: "interests",
  social: "social",
  carousel: "social",
  dispatch: "dispatch",
  dispatches: "dispatch",
};

/** Legacy Feedmachine workspace-settings links; the router sends these
 * to /system?tab=workspace, where the settings now live. */
const WORKSPACE_SETTINGS_ALIASES = new Set([
  "workspaces",
  "workspace",
  "workspace-settings",
  "social-connect",
]);

export function isWorkspaceSettingsLink(
  section: unknown,
  tab?: unknown,
): boolean {
  return [section, tab].some(
    (value) =>
      typeof value === "string" &&
      WORKSPACE_SETTINGS_ALIASES.has(value.trim().toLowerCase()),
  );
}

export function resolveFeedmachineSection(
  section: unknown,
  tab?: unknown,
): FeedmachineSection {
  for (const value of [section, tab]) {
    if (typeof value === "string") {
      const resolved = SECTION_ALIASES[value.trim().toLowerCase()];
      if (resolved) return resolved;
    }
  }
  return "feeds";
}

/** Feedmachine workspaces: two User workspaces, wizard is Developer Mode.
 * Settings render under System > Workspace; wizard only in Developer Mode. */
export const FEEDMACHINE_WORKSPACES = [
  {
    name: "fredporter",
    mode: "User",
    note: "Personal social workspace, owned by Feedmachine.",
  },
  {
    name: "fitzroysttheatre",
    mode: "User",
    note: "Fitzroy Street Theatre social workspace, owned by Feedmachine.",
  },
  {
    name: "wizard",
    mode: "Developer Mode",
    note: "Advanced and dev workspace; user and workspace secrets stay in separate lists.",
  },
] as const;

/** Social carousels keep their authored order, capped at twelve slides. */
export const CAROUSEL_MAX_SLIDES = 12;

export function orderedCarouselSlides<T>(media: readonly T[]): T[] {
  return media
    .filter((item) => item !== null && item !== undefined && item !== "")
    .slice(0, CAROUSEL_MAX_SLIDES);
}
