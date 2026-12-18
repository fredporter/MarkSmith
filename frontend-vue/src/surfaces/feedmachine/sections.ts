/**
 * Feedmachine surface sections.
 *
 * One canonical home for the section vocabulary so deep links written by
 * older surfaces keep landing in the right place: interests and
 * workspace-settings arrive from Settings, social-connect from the old
 * uSocial picker, and tab=social from the retired uiHub dashboard tab.
 */
export type FeedmachineSection =
  | "feeds"
  | "interests"
  | "workspaces"
  | "social"
  | "dispatch";

export const FEEDMACHINE_TABS: Array<{
  id: FeedmachineSection;
  label: string;
  icon: string;
}> = [
  { id: "feeds", label: "Feeds", icon: "rss_feed" },
  { id: "interests", label: "Interests", icon: "interests" },
  { id: "workspaces", label: "Workspaces", icon: "workspaces" },
  { id: "social", label: "Social", icon: "share" },
  { id: "dispatch", label: "Dispatch", icon: "send" },
];

const SECTION_ALIASES: Record<string, FeedmachineSection> = {
  feeds: "feeds",
  feed: "feeds",
  interests: "interests",
  interest: "interests",
  workspaces: "workspaces",
  workspace: "workspaces",
  "workspace-settings": "workspaces",
  "social-connect": "workspaces",
  social: "social",
  carousel: "social",
  dispatch: "dispatch",
  dispatches: "dispatch",
};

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

/** Feedmachine workspaces: two User workspaces, wizard is Developer Mode. */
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
