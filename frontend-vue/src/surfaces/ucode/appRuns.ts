/**
 * @module surfaces/ucode/appRuns
 * @description Read-only client logic for the isolated app executor (A02/C05
 * step 3). uCode observes runs through the same server-owned API Snackbar
 * uses (`/api/catalogue/{id}/runs...`) but never starts, cancels or retries
 * them: run initiation stays with Snackbar until A03 adopts reading packs.
 * All functions are pure over raw JSON so the panel and its tests share one
 * normalisation. Log streaming uses the server's `offset`+`wait` follow
 * contract — no WebSocket, uCode needs no Docker.
 */
import { UCORE_API } from "../../api/base";

export const APP_RUN_TERMINAL = new Set(["completed", "failed", "cancelled", "timed_out"]);

export interface AppRunSummary {
  id: string;
  appId: string;
  title: string;
  state: string;
  error: string | null;
  exitCode: number | null;
  attempts: number;
  missionId: string | null;
  created: string;
  outputs: { path: string; bytes: number }[];
}

export interface AppRunLogPage {
  lines: string[];
  totalLines: number;
  nextOffset: number;
  state: string;
  truncated: boolean;
}

/** Normalise one raw run record (API list/get shape) into a summary. */
export function normalizeRun(raw: unknown): AppRunSummary | null {
  if (!raw || typeof raw !== "object") return null;
  const row = raw as Record<string, unknown>;
  const id = String(row.id ?? row.run_id ?? "");
  if (!id) return null;
  const outputs = Array.isArray(row.outputs)
    ? row.outputs
        .map((output) => {
          const item = output as Record<string, unknown> | null;
          return { path: String(item?.path ?? ""), bytes: Number(item?.bytes ?? 0) };
        })
        .filter((output) => output.path)
    : [];
  return {
    id,
    appId: String(row.app_id ?? ""),
    title: String(row.title ?? row.app_id ?? id),
    state: String(row.state ?? ""),
    error: row.error ? String(row.error) : null,
    exitCode: typeof row.exit_code === "number" ? row.exit_code : null,
    attempts: Number(row.attempts ?? 0),
    missionId: row.mission_id ? String(row.mission_id) : null,
    created: String(row.created ?? ""),
    outputs,
  };
}

/** Normalise a raw logs/follow page, defaulting the resume offset sanely. */
export function normalizeLogPage(raw: unknown, offset: number): AppRunLogPage {
  const page = (raw && typeof raw === "object" ? raw : {}) as Record<string, unknown>;
  const lines = Array.isArray(page.lines) ? page.lines.map(String) : [];
  const totalLines = Number(page.total_lines ?? offset + lines.length);
  const nextOffset = Number(page.next_offset ?? page.total_lines ?? totalLines);
  return {
    lines,
    totalLines,
    nextOffset: Number.isFinite(nextOffset) ? nextOffset : totalLines,
    state: String(page.state ?? ""),
    truncated: page.truncated === true,
  };
}

export function isTerminalRun(run: Pick<AppRunSummary, "state"> | null | undefined): boolean {
  return !!run && APP_RUN_TERMINAL.has(run.state);
}

/** One-line human status for a run row. */
export function describeRun(run: AppRunSummary): string {
  const parts = [run.state || "unknown"];
  if (run.exitCode !== null) parts.push(`exit ${run.exitCode}`);
  if (run.error) parts.push(run.error);
  return parts.join(" · ");
}

type FetchFn = typeof fetch;

async function readJson(response: Response): Promise<unknown> {
  try {
    return await response.json();
  } catch {
    return null;
  }
}

/** GET /api/catalogue/{id}/runs — newest first, normalised, non-runs dropped. */
export async function fetchAppRuns(appId: string, fetchFn: FetchFn = fetch): Promise<AppRunSummary[]> {
  const response = await fetchFn(`${UCORE_API}/api/catalogue/${encodeURIComponent(appId)}/runs?limit=20`, {
    cache: "no-store",
    signal: AbortSignal.timeout(10000),
  });
  if (!response.ok) throw new Error("run list unavailable");
  const data = (await readJson(response)) as { runs?: unknown } | null;
  const rows = Array.isArray(data?.runs) ? data.runs : [];
  return rows.map(normalizeRun).filter((run): run is AppRunSummary => run !== null);
}

/** GET one run by id (same catalogue-scoped route the API exposes). */
export async function fetchAppRun(appId: string, runId: string, fetchFn: FetchFn = fetch): Promise<AppRunSummary | null> {
  const response = await fetchFn(
    `${UCORE_API}/api/catalogue/${encodeURIComponent(appId)}/runs/${encodeURIComponent(runId)}`,
    { cache: "no-store", signal: AbortSignal.timeout(10000) },
  );
  if (!response.ok) throw new Error("run unavailable");
  return normalizeRun(await readJson(response));
}

/**
 * One follow step: long-poll for lines after ``offset`` (server ``wait``).
 * Returns the page plus the resume offset; never throws on HTTP errors —
 * callers decide whether a failure is fatal or just a retry tick.
 */
export async function followAppRunLogs(
  appId: string,
  runId: string,
  offset: number,
  waitSeconds = 10,
  fetchFn: FetchFn = fetch,
): Promise<AppRunLogPage> {
  const url = `${UCORE_API}/api/catalogue/${encodeURIComponent(appId)}/runs/${encodeURIComponent(runId)}/logs?offset=${offset}&wait=${waitSeconds}`;
  const response = await fetchFn(url, {
    cache: "no-store",
    signal: AbortSignal.timeout((waitSeconds + 5) * 1000),
  });
  if (!response.ok) throw new Error("run logs unavailable");
  return normalizeLogPage(await readJson(response), offset);
}
