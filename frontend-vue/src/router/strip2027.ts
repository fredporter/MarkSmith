/**
 * 2027 strip, phase 1: disposed MarkSmith surfaces stay in the tree
 * but are unreachable. Keep paths redirect home.
 */
export const STRIP_2027_HIDDEN_PREFIXES = [
  "/feeds",
  "/feedmachine",
  "/social",
  "/google",
  "/google-studio",
  "/dreamscape",
  "/bitchat",
  "/groovebox",
  "/homenook",
  "/homenest",
  "/sonic",
  "/ucode",
  "/ucode-plus",
  "/ucode2",
  "/banana",
  "/vector",
  "/media",
  "/teletext",
  "/terminal",
  "/gridui",
  "/snackbar",
  "/snackmachine",
  "/intelligence",
  "/assistui",
  "/assistant",
] as const;

export function isStrip2027HiddenPath(path: string): boolean {
  return STRIP_2027_HIDDEN_PREFIXES.some(
    (prefix) => path === prefix || path.startsWith(`${prefix}/`),
  );
}

export const STRIP_2027_HIDDEN_SYSTEM_TABS = new Set([
  "space",
  "social-connect",
  "workspace",
  "workspace-settings",
]);
