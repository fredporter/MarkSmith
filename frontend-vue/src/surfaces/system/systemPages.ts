export interface SystemPageMeta {
  id: string;
  title: string;
  icon: string;
}

/** Fallback/system pages served at /system/<code>, browsed from Server. */
export const SYSTEM_PAGES: SystemPageMeta[] = [
  { id: "S100", title: "Page Not Found", icon: "search_off" },
  { id: "S101", title: "Server Offline", icon: "cloud_off" },
  { id: "S102", title: "Workspace Not Found", icon: "workspaces" },
  { id: "S103", title: "Feed Unavailable", icon: "rss_feed" },
  { id: "S104", title: "Secret Missing", icon: "key_off" },
  { id: "S105", title: "Device Offline", icon: "devices_off" },
  { id: "S300", title: "Internal Server Error", icon: "error" },
  { id: "S310", title: "Clipboard Full History", icon: "content_paste" },
  { id: "S320", title: "Access Restricted", icon: "lock" },
  { id: "S330", title: "Configuration Missing", icon: "settings" },
  { id: "S340", title: "Dependency Unavailable", icon: "link_off" },
  { id: "S500", title: "Service Crash Recovery", icon: "bug_report" },
  { id: "S600", title: "Help and Recovery", icon: "help" },
];
