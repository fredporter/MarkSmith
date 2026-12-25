/**
 * @module surfaces/sonic/desktopCompiler
 * @description Types + pure helpers for the Sonic Desktop Compiler panel.
 * Prose -> $VARIABLE config sheet -> chips -> dry-run capsule -> guarded
 * dry-run reflash. No device is ever touched from the browser.
 */
import { UCORE_BASE } from "../../api/base";

export interface DesktopChip {
  name: string; // "$DESKTOP_STYLE"
  key: string;
  group: string;
  label: string;
  kind: "enum" | "int" | "bool" | "string" | "color" | "list";
  value: string | number | boolean | string[];
  choices: string[];
  bounds: number[];
}

export interface SheetResult {
  ok: boolean;
  sheet?: string;
  notes?: string[];
  errors?: string[];
  warnings?: string[];
  variables?: Record<string, unknown>;
  chips?: DesktopChip[];
}

export interface CapsuleResult {
  ok: boolean;
  dry_run?: boolean;
  capsule_id?: string;
  sha256?: string;
  style?: string;
  manifest?: { path: string; source: string; bytes?: number }[];
  note?: string;
  errors?: string[];
  error?: string;
}

async function post<T>(path: string, body: unknown): Promise<T> {
  const res = await fetch(`${UCORE_BASE}${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  return (await res.json()) as T;
}

export const desktopApi = {
  prose: (prose: string) => post<SheetResult>("/api/sonic/desktop/prose", { prose }),
  validate: (sheet: string) => post<SheetResult>("/api/sonic/desktop/validate", { sheet }),
  compile: (sheet: string) =>
    post<CapsuleResult>("/api/sonic/desktop/compile", { sheet, dry_run: true }),
  reflashDryRun: (capsuleId: string, targetSerial: string, confirmSerial: string) =>
    post<CapsuleResult & { plan?: string[]; executed?: boolean }>(
      "/api/sonic/desktop/reflash",
      { capsule_id: capsuleId, target_serial: targetSerial, confirm_serial: confirmSerial, dry_run: true },
    ),
  async defaultSheet(style: string): Promise<SheetResult> {
    const res = await fetch(
      `${UCORE_BASE}/api/sonic/desktop/default-sheet?style=${encodeURIComponent(style)}`,
    );
    return (await res.json()) as SheetResult;
  },
};

/** Rewrite one variable line in the editable sheet (chip -> code sync). */
export function replaceVariableInSheet(
  sheet: string,
  key: string,
  value: string | number | boolean | string[],
): string {
  const rendered =
    typeof value === "boolean" ? String(value)
    : typeof value === "number" ? String(value)
    : Array.isArray(value) ? `[${value.map((v) => JSON.stringify(v)).join(", ")}]`
    : JSON.stringify(value);
  const line = new RegExp(`^${key}\\s*=.*$`, "m");
  return line.test(sheet)
    ? sheet.replace(line, `${key} = ${rendered}`)
    : sheet.replace("[variables]", `[variables]\n${key} = ${rendered}`);
}

export function groupChips(chips: DesktopChip[]): [string, DesktopChip[]][] {
  const groups = new Map<string, DesktopChip[]>();
  for (const chip of chips) {
    const list = groups.get(chip.group) ?? [];
    list.push(chip);
    groups.set(chip.group, list);
  }
  return [...groups.entries()];
}

/** Reflash (dry-run) unlocks only with a capsule + exact serial typed twice. */
export function canReflashDryRun(
  capsuleId: string,
  targetSerial: string,
  confirmSerial: string,
): boolean {
  return Boolean(capsuleId && targetSerial.trim() && targetSerial === confirmSerial);
}
