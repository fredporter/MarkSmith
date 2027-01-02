import { normaliseSystemQuery } from "./workspaceRoutes";
import {
  STRIP_2027_HIDDEN_SYSTEM_TABS,
  isStrip2027HiddenPath,
} from "./strip2027";
/**
 * @module router
 * @description Vue Router 4 — canonical surface routes.
 * Mirrors the React Router config from the legacy frontend.
 * Enhanced with Dev Mode guard that watches for toggle changes.
 */
import {
  createRouter,
  createWebHistory,
  type RouteRecordRaw,
} from "vue-router";
import DashboardSurface from "../surfaces/dashboard/DashboardSurface.vue";
import WorkflowSurface from "../surfaces/workflow/WorkflowSurface.vue";
import RecoverySurface from "../surfaces/recovery/RecoverySurface.vue";

const routes: RouteRecordRaw[] = [
  { path: "/setup", name: "user-setup", component: () => import("../surfaces/system/UserSetupSurface.vue"), meta: { title: "User Setup", layout: "standalone" } },
  {
    path: "/",
    name: "dashboard",
    component: DashboardSurface,
    meta: { title: "Mission Control", icon: "home" },
  },
  { path: "/social/setup", redirect: "/" },
  {
    path: "/assistui/:pathMatch(.*)*",
    redirect: (to) => {
      const tab = String(to.query.tab || "chat");
      if (tab === "history") return "/server?tab=logs";
      return "/";
    },
  },
  { path: "/intelligence/:pathMatch(.*)*", redirect: "/" },
  { path: "/ucode/:pathMatch(.*)*", redirect: "/" },
  { path: "/snackbar/:pathMatch(.*)*", redirect: "/" },
  {
    path: "/server/:pathMatch(.*)*",
    component: () => import("../surfaces/server/ServerSurface.vue"),
    meta: { title: "Server", icon: "dns" },
  },
  {
    path: "/developer/:pathMatch(.*)*",
    redirect: to => ({ path: "/", query: to.query, hash: to.hash }),
  },
  {
    path: "/library",
    name: "reference-library",
    component: () => import("../surfaces/workflow/panels/ReferenceLibraryPanel.vue"),
    meta: { title: "Library & Binders", icon: "book" },
  },
  {
    path: "/assistant/:pathMatch(.*)*",
    name: "assistant",
    redirect: "/",
    meta: { title: "Assistant", icon: "auto_awesome" },
  },
  {
    path: "/workflow/:pathMatch(.*)*",
    name: "workflow",
    component: WorkflowSurface,
    meta: { title: "Workflow", icon: "workflow" },
  },
  {
    path: "/p/:token",
    redirect: "/",
  },
  {
    path: "/system/:pageId(s\\d{3}|p\\d{3})",
    name: "systempage",
    component: () => import("../surfaces/system/SystemPage.vue"),
    meta: { title: "System Page" },
  },
  {
    path: "/system/:pathMatch(.*)*",
    name: "system",
    component: () => import("../surfaces/system/SystemSurface.vue"),
    meta: { title: "Settings", icon: "settings" },
  },
  {
    path: "/vault",
    name: "vault-records",
    component: () => import("../surfaces/system/VaultRecordsSurface.vue"),
    meta: { title: "Vault", icon: "folder" },
  },
  {
    path: "/publish",
    name: "publish",
    component: () => import("../surfaces/publish/PublishSurface.vue"),
    meta: { title: "Publish", icon: "publish" },
  },
  {
    path: "/snackmachine/:pathMatch(.*)*",
    redirect: (to) => {
      const tab = String(to.query.tab || "snacks");
      if (tab === "workflows") return "/publish";
      if (tab === "vault") return "/workflow?tab=binder";
      if (tab === "mcp") return "/";
      if (tab === "variables") return "/system?tab=preferences";
      if (tab === "scheduler") return "/";
      if (tab === "skills") return "/workflow?tab=skills";
      return "/";
    },
  },
  {
    // WordPress has no in-app surface yet: home WP runs as a Depot/Docker
    // service and wp-operations is manual-only. Land on the System failure
    // page (S340 Dependency Unavailable) with remedy, never a bare 404.
    path: "/wordpress/:pathMatch(.*)*",
    alias: "/wp/:pathMatch(.*)*",
    redirect: (to) => ({
      path: "/system/s340",
      query: { from: to.path, service: "WordPress" },
      hash: to.hash,
      replace: true,
    }),
  },
  {
    path: "/browserui/:pathMatch(.*)*",
    redirect: (to) => {
      const { tab, research, ...query } = to.query;
      return { path: "/workflow", query: { ...query, tab: tab === "dashboard" ? "queue" : "research" }, hash: to.hash };
    },
  },
  {
    path: "/google/studio/:pathMatch(.*)*",
    redirect: "/",
  },
  { path: "/google-studio/:pathMatch(.*)*", redirect: "/" },
  { path: "/google/:pathMatch(.*)*", redirect: "/" },
  {
    path: "/apple/:pathMatch(.*)*",
    name: "apple",
    component: () => import("../surfaces/workspace/WorkspaceSurface.vue"),
    props: { provider: "apple" },
    meta: { title: "Apple Workspace", icon: "computer" },
  },
  {
    path: "/linux/:pathMatch(.*)*",
    name: "linux",
    component: () => import("../surfaces/workspace/WorkspaceSurface.vue"),
    props: { provider: "linux" },
    meta: { title: "Linux Workspace", icon: "terminal" },
  },
  {
    path: "/ucode-plus/:pathMatch(.*)*", redirect: "/",
  },
  { path:"/ucode2/:pathMatch(.*)*",redirect:"/" },
  { path:"/banana/:pathMatch(.*)*",redirect:"/" },
  { path:"/vector/:pathMatch(.*)*",redirect:"/" },
  { path: "/docs/:pathMatch(.*)*", redirect: to => ({ path: "/documentation", query: to.query, hash: to.hash }) },
  {
    path: "/documentation/:pathMatch(.*)*",
    name: "documentation",
    component: () =>
      import("../surfaces/documentation/DocumentationSurface.vue"),
    meta: { title: "Documentation", icon: "help" },
  },
  {
    path: "/surfaces/:pathMatch(.*)*",
    redirect: "/",
  },
  {
    path: "/teletext/:pathMatch(.*)*",
    redirect: "/",
  },
  {
    path: "/terminal/:pathMatch(.*)*",
    redirect: "/",
  },
  // Legacy redirects
  {
    path: "/gridui/:pathMatch(.*)*",
    redirect: "/",
  },
  {
    path: "/userver/:pathMatch(.*)*",
    redirect: (to) => `/server${to.path.replace("/userver", "")}`,
  },
  { path: "/feeds/:pathMatch(.*)*", redirect: "/" },
  { path: "/feedmachine/:pathMatch(.*)*", redirect: "/" },
  { path: "/social", redirect: "/" },
  // Legacy direct shortcuts
  {
    path: "/:pathMatch(s\\d{3}|p\\d{3})",
    redirect: (to) =>
      `/system/${String(to.params.pathMatch || "").toLowerCase()}`,
  },
  {
    path: "/embedded/editor",
    name: "embedded-editor",
    component: () => import("../surfaces/embedded/EmbeddedDocEditor.vue"),
    meta: { title: "Document Editor", layout: "standalone" },
  },
  {
    path: "/embedded/assistant",
    name: "embedded-assistant",
    redirect: "/",
    meta: { title: "Engineering Assistant", layout: "standalone" },
  },
  {
    path: "/decisions/:pathMatch(.*)*",
    name: "decisions",
    component: () => import("../surfaces/binders/DecisionSurface.vue"),
    meta: { title: "Decisions", icon: "balance", userOnly: true },
  },
  {
    path: "/meals/:pathMatch(.*)*",
    name: "meals",
    component: () => import("../surfaces/binders/MealSurface.vue"),
    meta: { title: "Meals", icon: "restaurant", userOnly: true },
  },
  {
    path: "/:pathMatch(.*)*",
    name: "not-found",
    component: RecoverySurface,
    meta: { title: "Page not found" },
  },
];

export const router = createRouter({
  history: createWebHistory(),
  routes,
});

/** Unclaimed paths land on S100. Hub cards are gone in the 2027 strip. */
router.beforeEach((to) => {
  if (isStrip2027HiddenPath(to.path)) {
    return { path: "/", replace: true };
  }
  if (
    to.path === "/system" &&
    STRIP_2027_HIDDEN_SYSTEM_TABS.has(String(to.query.tab || ""))
  ) {
    return { path: "/system", query: { tab: "preferences" }, replace: true };
  }
});

router.beforeEach((to) => {
  if (to.name !== "not-found") return;
  // 2027 strip phase 1: hub cards API is hidden. Unclaimed paths land on S100.
  return {
    path: "/system/s100",
    query: { from: to.path },
    hash: to.hash,
    replace: true,
  };
});

router.beforeEach((to) => {
  if (to.name === "dashboard" && to.query.tab === "social") {
    return { path: "/", replace: true };
  }
  if (to.name === "workflow" && to.query.tab === "feeds") {
    return { path: "/workflow", query: { tab: "tasks" }, replace: true };
  }
  if (to.name === "workflow" && to.query.tab === "publish") {
    return { path: "/publish", replace: true };
  }
  if (to.name === "workflow") {
    if (typeof to.query.list === "string" && ["dev", "developer", "engineering", "uengineering"].includes(to.query.list.toLowerCase())) {
      return { name: "workflow", query: { tab: "tasks" }, replace: true };
    }
    if (to.query.tab === "lists") {
      return { name: "workflow", query: { tab: "tasks" }, replace: true };
    }
    if (to.query.tab === "research" || (to.query.tab === "binder" && to.query.view === "research")) {
      return { name: "workflow", query: { ...to.query, tab: "mission-control", view: undefined, intake: "quick" }, replace: true };
    }
    if (to.query.tab === "ai") {
      return { path: "/", replace: true };
    }
  }

  if (to.name === "system" && ["social-connect", "workspace-settings", "workspace"].includes(String(to.query.tab))) {
    return { path: "/system", query: { ...to.query, tab: "preferences" }, hash: to.hash, replace: true };
  }
  if (to.name === "system" && ["interests", "feeds"].includes(String(to.query.tab))) {
    return { path: "/system", query: { tab: "preferences" }, hash: to.hash, replace: true };
  }
  if (to.name === "system" && to.query.tab === "skills") {
    return { path: "/workflow", query: { tab: "skills" }, hash: to.hash, replace: true };
  }
  if (to.name === "system" && to.query.tab === "pages") {
    return { path: "/server", query: { tab: "pages" }, hash: to.hash, replace: true };
  }
  if (to.name === "system" && ["configuration", "variables", "secrets", "global-settings"].includes(String(to.query.tab))) {
    return { name: "system", query: { ...to.query, tab: "preferences" }, hash: to.hash, replace: true };
  }

  if (to.name === "system" && (
    to.query.tab === "github" || (to.query.tab === "connections" && to.query.provider === "github")
  )) {
    return {
      name: "system",
      query: { ...to.query, tab: "preferences", provider: "github" },
      hash: to.hash,
      replace: true,
    };
  }

  const workspaceRedirect = normaliseSystemQuery(to.query);
  if (to.name === "system" && workspaceRedirect) {
    return {
      path: workspaceRedirect.path,
      query: workspaceRedirect.query,
      hash: to.hash,
      replace: true,
    };
  }

  if (to.name === "documentation" && ["developer", "advanced"].includes(String(to.query.tab))) {
    const query = { ...to.query };
    delete query.tab;
    return { name: "documentation", query: { ...query, tab: "udos" }, hash: to.hash, replace: true };
  }

  if (to.name === "workflow" && to.query.tab === "research" && to.query.research) {
    const { research, ...query } = to.query;
    if (research === "studio") return { path: "/workflow", query: { tab: "queue" }, replace: true };
    return { path: to.path, query: { ...query, tab: research === "dashboard" ? "queue" : "research" }, hash: to.hash, replace: true };
  }

});

// Only the home entry opens first-run setup; direct links remain usable.
router.beforeEach(async to => {
  if (to.path !== '/') return;
  try {
    const response = await fetch('/api/connections', {signal:AbortSignal.timeout(3000)});
    if (!response.ok) return;
    const state = await response.json();
    if (!state.setup.completed && !state.setup.deferred) return {path:'/setup'};
  } catch { /* The ordinary dashboard can still explain an unavailable backend. */ }
});

const DYNAMIC_IMPORT_RELOAD_KEY = "ucore.router.dynamic-import-reload";
const RUNTIME_WARNING_KEY = "ucore.runtime.warning";

function publishRuntimeWarning(message: string) {
  if (typeof window === "undefined") return;
  window.sessionStorage.setItem(RUNTIME_WARNING_KEY, message);
  window.dispatchEvent(
    new CustomEvent("ucore:runtime-warning", {
      detail: { message },
    }),
  );
}

router.onError((error, to) => {
  const message = String((error as any)?.message || "");
  const isDynamicImportFailure =
    /Failed to fetch dynamically imported module/i.test(message) ||
    /Outdated Optimize Dep/i.test(message) ||
    /Importing a module script failed/i.test(message) ||
    /Loading chunk [\d]+ failed/i.test(message);

  if (!isDynamicImportFailure || typeof window === "undefined") {
    return;
  }

  const target =
    to?.fullPath ||
    `${window.location.pathname}${window.location.search}${window.location.hash}`;
  const lastReloadTarget = window.sessionStorage.getItem(
    DYNAMIC_IMPORT_RELOAD_KEY,
  );

  // Prevent infinite reload loops on persistent failures.
  if (lastReloadTarget === target) {
    window.sessionStorage.removeItem(DYNAMIC_IMPORT_RELOAD_KEY);
    publishRuntimeWarning(
      "A surface failed to load. Reload the page to retry. If the error continues, restart the MarkSmith frontend and open the page again.",
    );
    return;
  }

  window.sessionStorage.setItem(DYNAMIC_IMPORT_RELOAD_KEY, target);
  window.location.assign(target);
});

// Update document title after each successful navigation.
router.afterEach((to, _from, failure) => {
  if (failure) return;
  if (typeof window !== "undefined") {
    window.sessionStorage.removeItem(DYNAMIC_IMPORT_RELOAD_KEY);
    // A surface loaded successfully: clear any stale failure warning so it
    // does not persist across every page for the rest of the session.
    if (window.sessionStorage.getItem(RUNTIME_WARNING_KEY)) {
      window.sessionStorage.removeItem(RUNTIME_WARNING_KEY);
      window.dispatchEvent(new CustomEvent("ucore:runtime-warning", { detail: { message: "" } }));
    }
  }

  const title = to.meta.title as string | undefined;
  document.title = title ? title + " - MarkSmith" : "MarkSmith";
});
