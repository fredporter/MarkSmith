import { UCORE_BASE } from "./base";

export interface OllamaModel { name: string; size_gb?: number; running?: boolean }
export interface OllamaStatus {
  eligible: boolean; requirement: string; platform: string; chip: string | null;
  online: boolean; installed: boolean; models: OllamaModel[];
  default_model: string; reason: string | null;
  bridge: { route: string; host: string; endpoint: string };
}
export async function fetchOllamaStatus(): Promise<OllamaStatus | null> {
  try {
    const r = await fetch(`${UCORE_BASE}/api/ollama/status`, { signal: AbortSignal.timeout(4000) });
    if (!r.ok) return null;
    return await r.json() as OllamaStatus;
  } catch { return null; }
}
