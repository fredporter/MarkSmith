/**
 * Feedmachine surface sections.
 *
 * One canonical home for the section vocabulary so deep links written by
 * older surfaces keep landing in the right place: interests arrive from
 * Settings and tab=social from the retired uiHub dashboard tab.
 *
 * Space settings are NOT a Feedmachine section any more (Fred,
 * 2026-12-25, entry 55): they render in place under System > Space,
 * and the old Feedmachine workspace links redirect there — one settings
 * surface, never a duplicate. `isSpaceSettingsLink` names those
 * legacy links for the router guard. Workspace became Space the same
 * day, with Space names wonderland / agentdigital / everland.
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
 * to /system?tab=space, where the settings now live. */
const SPACE_SETTINGS_ALIASES = new Set([
  "workspaces",
  "workspace",
  "workspace-settings",
  "social-connect",
  "space",
  "space-settings",
]);

export function isSpaceSettingsLink(
  section: unknown,
  tab?: unknown,
): boolean {
  return [section, tab].some(
    (value) =>
      typeof value === "string" &&
      SPACE_SETTINGS_ALIASES.has(value.trim().toLowerCase()),
  );
}

/** @deprecated Renamed with Workspace -> Space; kept for old imports. */
export const isWorkspaceSettingsLink = isSpaceSettingsLink;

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

/** Spaces (Fred, 2026-12-25): wonderland = fredporter,
 * agentdigital = fitzroysttheatre, everland = wizard. `id` is the
 * stable internal id (data + secret namespaces keep it); `name` is
 * the user-visible Space name. everland shows only in Developer Mode.
 * Settings render under System > Space. */
export const SPACES = [
  {
    id: "fredporter",
    name: "wonderland",
    mode: "User",
    note: "Personal social Space, owned by Feedmachine.",
  },
  {
    id: "fitzroysttheatre",
    name: "agentdigital",
    mode: "User",
    note: "Fitzroy Street Theatre social Space, owned by Feedmachine.",
  },
  {
    id: "wizard",
    name: "everland",
    mode: "Developer Mode",
    note: "Advanced and dev Space; user and Space secrets stay in separate lists.",
  },
] as const;

export type SpaceId = (typeof SPACES)[number]["id"];

/** Resolve a Space by stable id or display name (legacy aliases too). */
export function resolveSpace(value: string | null | undefined) {
  if (!value) return undefined;
  const wanted = value.trim().toLowerCase();
  return SPACES.find((space) => space.id === wanted || space.name === wanted);
}

export function spaceDisplayName(value: string | null | undefined): string {
  return resolveSpace(value)?.name ?? value ?? "";
}

/** @deprecated Renamed with Workspace -> Space; kept for old imports. */
export const FEEDMACHINE_WORKSPACES = SPACES;

/** Social carousels keep their authored order, capped at twelve slides. */
export const CAROUSEL_MAX_SLIDES = 12;

export function orderedCarouselSlides<T>(media: readonly T[]): T[] {
  return media
    .filter((item) => item !== null && item !== undefined && item !== "")
    .slice(0, CAROUSEL_MAX_SLIDES);
}
