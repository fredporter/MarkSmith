import type { LocationQuery } from "vue-router";

// Only restore navigation context. Never replay commands, file paths or dialogs.
const key = (path: string) => "ucore.last-tab." + path;
const surfaces = ["/", "/documentation", "/workflow", "/system", "/ucode"];

function context(path: string, query: LocationQuery) {
  const result: Record<string, string> = {};
  if (typeof query.tab !== "string" || !/^[a-z][a-z0-9-]*$/.test(query.tab)) return result;
  result.tab = query.tab;
  if (path === "/workflow") {
    if (query.tab === "editor") result.tab = "tasks";
    for (const field of ["mission", "binder", "list"]) {
      const value = query[field];
      if (typeof value === "string" && value) result[field] = value;
    }
  }
  return result;
}

export function rememberSurface(path: string, query: LocationQuery) {
  if (!surfaces.includes(path)) return;
  try {
    localStorage.setItem(key(path), JSON.stringify(context(path, query)));
  } catch { /* Navigation remains available without storage. */ }
}

export function lastSurfaceQuery(path: string) {
  try {
    return context(path, JSON.parse(localStorage.getItem(key(path)) || "{}"));
  } catch { return {}; }
}

export function finishWorkflow(match: { mission: string } | { tab: string }) {
  const last = lastSurfaceQuery("/workflow");
  if ("mission" in match ? last.mission === match.mission : last.tab === match.tab) {
    rememberSurface("/workflow", {});
  }
}
