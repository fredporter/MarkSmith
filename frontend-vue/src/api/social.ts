import { UCORE_BASE } from "./base";

/** CogSend workspaces are FeedMaster-owned; snacks are SnackMachine-only. */
const WORKSPACES = `${UCORE_BASE}/api/feedmachine/social/workspaces`;

export interface SocialFeedSettings {
  title: string;
  description: string;
  language: string;
  tags: string[];
  cta: { label: string; url: string };
}

export interface SocialCapabilities {
  cogsend: { owner: string; rest: boolean; mcp: boolean; endpoint: string; secret: string | null };
  media_library: { owner: string; remote: boolean; local_sync: boolean; secret: string | null };
  feed: { owner: string; indexed: boolean; secret: string | null };
  scheduling: { owner: string; ready: boolean; secret: string | null };
}

export interface SocialSpaceSettings {
  slug: string;
  display_name: string;
  kind: string;
  drafts_only: boolean;
  timezone: string;
  channels: string[];
  handles: Record<string, string>;
  cloudflare: {
    account_label: string; profile: string; worker_name: string;
    worker_url: string; zone: string; tunnel_name: string;
    status: string; secret_refs: string[];
  };
  feed: { title: string; format: string; path: string; public_url: string;
          publish_enabled?: boolean };
  media: {
    library_path: string; staging: string; sync_rule: string;
    r2_binding: string;
  };
  social_accounts: { channel: string; handle: string; status: string }[];
}

export interface SocialWorkspace {
  name: string;
  slug?: string;
  display_name?: string;
  kind?: string;
  drafts_only?: boolean;
  timezone?: string;
  channels?: string[];
  handles?: Record<string, string>;
  cloudflare?: SocialSpaceSettings["cloudflare"];
  media?: SocialSpaceSettings["media"];
  settings?: SocialSpaceSettings;
  pending?: string[];
  setup_steps?: string[];
  account_id: string;
  worker: string;
  url: string;
  profile: string;
  has_key: boolean;
  has_api_key: boolean;
  vault: string;
  feed: SocialFeedSettings;
  feed_url: string;
  capabilities?: SocialCapabilities;
  /** True once each secret lives in snackbar/feedmachine/<workspace>/*. */
  secret_migration?: { encryption_key: boolean; cogsend_api_key: boolean };
  has_cloudflare_token?: boolean;
  scheduling_enabled?: boolean;
  wizard?: SocialWizard;
}

export interface SocialWizard {
  cloudflare_template_url: string;
  cloudflare_permissions: string[];
  provision_plan: Record<string, unknown>;
  accounts_url: string;
  platforms: { id: string; channel: string; label: string; app: string;
               redirect_uri: string; connect_url: string }[];
  feed: { publish_enabled: boolean; preview_json: string;
          json_url: string; rss_url: string; note: string };
  agent_prompt: string;
}

export interface SnackAttachment {
  space: string; snack: string; version: string; title: string;
  enabled: boolean; config: Record<string, string>;
  schedule: { kind: string; time?: string; expr?: string } | null;
  health: string; last_run: string; last_status: string; retries: number;
  secrets: Record<string, boolean>; outputs: string[]; boundary: string;
}

const DATA = `${UCORE_BASE}/api/feedmachine/data`;

export async function getSpaceSnacks(slug: string): Promise<SnackAttachment[]> {
  const report = await request<{ attachments: SnackAttachment[] }>(
    `${DATA}/spaces/${encodeURIComponent(slug)}/snacks`);
  return report.attachments;
}

export async function configureSnack(
  slug: string, snack: string,
  body: { enabled?: boolean; config?: Record<string, string>;
          schedule?: SnackAttachment["schedule"] },
): Promise<SnackAttachment> {
  return request(`${DATA}/spaces/${encodeURIComponent(slug)}/snacks/${snack}`, {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
}

export async function runSnack(
  slug: string, snack: string,
): Promise<{ status: string; binder_path: string }> {
  return request(
    `${DATA}/spaces/${encodeURIComponent(slug)}/snacks/${snack}/run`,
    { method: "POST", headers: { "Content-Type": "application/json" },
      body: "{}" });
}

export async function getDailySpendSales(slug: string): Promise<unknown> {
  return request(`${DATA}/spaces/${encodeURIComponent(slug)}/daily`);
}

export interface SocialMediaItem {
  id: string;
  title: string;
  source: "cogsend" | "local";
  mime: string;
  size: number;
  width?: number;
  height?: number;
  alt_text?: string;
  preview_url?: string;
  path?: string;
  area?: string;
  sha256?: string;
  r2_key?: string;
  storage_key?: string;
  last_used_at?: string;
  synced: boolean;
}

export type SocialSetupKind = "workspace" | "media";

export interface SocialReadiness {
  workspace: boolean;
  feedTitle: boolean;
  feedDescription: boolean;
  encryptionKey: boolean;
  apiKey: boolean;
  vault: boolean;
  url: boolean;
  /** Required items still missing for the requested story. */
  remaining: number;
  complete: boolean;
}

/**
 * The single readiness model for every workspace. Dashboard, Settings and
 * the Setup Story all read from here so fredporter and fitzroysttheatre
 * behave identically.
 */
export function socialReadiness(
  workspace: SocialWorkspace,
  kind: SocialSetupKind = "workspace",
): SocialReadiness {
  const checks = {
    workspace: Boolean(workspace.name && workspace.worker && workspace.account_id),
    feedTitle: Boolean(workspace.feed.title.trim()),
    feedDescription: Boolean(workspace.feed.description.trim()),
    encryptionKey: workspace.has_key,
    apiKey: workspace.has_api_key,
    vault: Boolean(workspace.vault.trim()),
    url: Boolean(workspace.url.trim()),
  };
  const required =
    kind === "media"
      ? [checks.apiKey, checks.vault, checks.url]
      : [checks.workspace, checks.feedTitle, checks.feedDescription, checks.encryptionKey, checks.url];
  const remaining = required.filter((value) => !value).length;
  return { ...checks, remaining, complete: remaining === 0 };
}

export type SocialSlotKind = "image" | "video" | "audio" | "any";

export interface SocialSlotPointer {
  source: "cogsend" | "local";
  id: string;
  title: string;
  mime: string;
  path: string;
  sha256: string;
  r2_key: string;
  preview_url: string;
}

export type SocialSlotAspect = "variable" | "1:1" | "9:16" | "16:9" | "4:3" | "3:4" | "2:3";

export interface SocialSlot {
  id: string;
  label: string;
  kind: SocialSlotKind;
  aspect: SocialSlotAspect;
  recipe: string;
  sort: number;
  current: SocialSlotPointer | null;
  updated_at: string | null;
  history_count: number;
}

export function slotFamily(slot: SocialSlot): string {
  if (slot.id.startsWith("social-photo")) return "Social photos";
  if (slot.id.startsWith("social-tile")) return "Social tiles";
  if (slot.id.startsWith("video-vox")) return "Video vox";
  if (slot.id.startsWith("video-trailer")) return "Video trailers";
  return "Other slots";
}

export function slotAspectCss(slot: SocialSlot): string {
  return slot.aspect === "variable" ? "16 / 9" : slot.aspect.replace(":", " / ");
}

export function slotAccepts(slot: SocialSlot, mime: string): boolean {
  return slot.kind === "any" || mime.startsWith(`${slot.kind}/`);
}

export function slotMediaRef(slot: SocialSlot): string {
  return slot.current?.r2_key || slot.current?.path || "";
}

export interface SocialFeedItem {
  id: string;
  path: string;
  title: string;
  meta_description: string;
  tags: string[];
  cta: { label: string; url: string };
  status: "draft" | "ready" | "scheduled" | "published";
  body: string;
  media: string[];
  date_published?: string | null;
}

async function request<T>(url: string, options?: RequestInit): Promise<T> {
  const response = await fetch(url, options);
  if (!response.ok) throw new Error((await response.text()).slice(0, 500));
  return response.json();
}

export async function listSocialWorkspaces(): Promise<SocialWorkspace[]> {
  const report = await request<{ workspaces: SocialWorkspace[] }>(WORKSPACES);
  return report.workspaces;
}

export async function getSocialMedia(name: string): Promise<{
  items: SocialMediaItem[];
  warning: string;
}> {
  return request(`${WORKSPACES}/${encodeURIComponent(name)}/media`);
}

export interface SocialUploadResult {
  uploaded: { path: string; filename: string; size: number; sha256: string; mime: string }[];
  items: SocialMediaItem[];
}

export async function uploadSocialMedia(name: string, files: FileList | File[]): Promise<SocialUploadResult> {
  const form = new FormData();
  for (const file of files) form.append("files", file, file.name);
  return request(`${WORKSPACES}/${encodeURIComponent(name)}/media/upload`, {
    method: "POST",
    body: form,
  });
}

export async function getSocialFeed(name: string): Promise<{
  workspace: SocialWorkspace;
  feed: SocialFeedSettings;
  items: SocialFeedItem[];
  slots?: SocialSlot[];
}> {
  return request(`${WORKSPACES}/${encodeURIComponent(name)}/feed`);
}

export async function getSocialSlots(name: string): Promise<{ slots: SocialSlot[] }> {
  return request(`${WORKSPACES}/${encodeURIComponent(name)}/slots`);
}

export interface SocialConnection {
  id: string;
  platform?: string;
  handle?: string;
  status?: string;
}

export async function getSocialConnections(name: string): Promise<SocialConnection[]> {
  const report = await request<{ connections?: SocialConnection[] }>(
    `${WORKSPACES}/${encodeURIComponent(name)}/connections`,
  );
  return report.connections || [];
}

export interface SocialDraft {
  id: string;
  title?: string;
  status?: string;
  updatedAt?: string;
  scheduledAt?: string | null;
  [key: string]: unknown;
}

export interface SocialQueueItem {
  id: string;
  draftId?: string;
  status?: string;
  runAt?: string;
  scheduledFor?: string;
  scheduled_for?: string;
  connectionId?: string;
  [key: string]: unknown;
}

function rows<T>(payload: unknown, key: string): T[] {
  if (Array.isArray(payload)) return payload as T[];
  const value = (payload as Record<string, unknown>)?.[key];
  return Array.isArray(value) ? (value as T[]) : [];
}

export async function getSocialDrafts(name: string): Promise<SocialDraft[]> {
  return rows(await request(`${WORKSPACES}/${encodeURIComponent(name)}/drafts`), "drafts");
}

export async function getSocialQueue(name: string): Promise<SocialQueueItem[]> {
  return rows(await request(`${WORKSPACES}/${encodeURIComponent(name)}/queue`), "targets");
}

/** Direct FeedMaster scheduling — never a SnackMachine snack. */
export async function scheduleFeedItem(body: {
  workspace: string;
  feed_id: string;
  run_at: string;
  connection_ids: string[];
  task_id?: string;
}): Promise<{ draft_id?: string; run_at?: string }> {
  return socialAction(body.workspace, "feed-schedule", {
    feed_id: body.feed_id,
    run_at: body.run_at,
    connection_ids: body.connection_ids,
    task_id: body.task_id || "",
  });
}

export interface SetupStoryStatus {
  id: string;
  title: string;
  workspace: string;
  missingSteps: string[];
}

export async function getSetupStories(): Promise<SetupStoryStatus[]> {
  const report = await request<{ outstanding: SetupStoryStatus[] }>(
    `${UCORE_BASE}/api/setup-stories`,
  );
  return report.outstanding || [];
}

export async function socialAction<T = SocialWorkspace>(
  name: string,
  action: string,
  body: Record<string, unknown> = {},
): Promise<T> {
  return request(`${WORKSPACES}/${encodeURIComponent(name)}/${action}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
}

export interface CreateSocialSpaceBody {
  slug: string;
  display_name: string;
  timezone: string;
  channels: string[];
  handles: Record<string, string>;
  social_accounts: { channel: string; handle: string }[];
  cloudflare: Record<string, string>;
  feed: { title: string; format: string; publish_enabled?: boolean };
  media: { library_path: string };
  integrations?: Record<string, string>;
  /** Values go to the SnackMachine Secret Store only; never returned. */
  secrets: Record<string, string>;
}

/** Setup Story: create a social space on everland (drafts only). */
export async function createSocialSpace(
  body: CreateSocialSpaceBody,
): Promise<SocialWorkspace> {
  return request(WORKSPACES, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
}
