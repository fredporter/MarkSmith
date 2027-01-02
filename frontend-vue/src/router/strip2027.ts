/**
 * 2027 strip: disposed MarkSmith surfaces redirect home.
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
  "/p",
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
