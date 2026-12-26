import { finishWorkflow } from "./surfaceHistory";
import { computed, ref, watch } from "vue";
import { defineStore } from "pinia";
import { SNACKBAR_BASE } from "../api/base";
import { useWorkflowStore, type WorkflowDefinition } from "./workflow";

export type LibraryChip = {
  id: string;
  number: string;
  title: string;
  hash: string;
  source: string;
  inputs: Array<{ name: string; type: string }>;
  kind?: string;
};

export type ScheduleStep = {
  title: string;
  use: string;
  at: string;
  container: string;
  kind: string;
  params?: Record<string, unknown>;
};

// Display numbers only. Execution and links always use the owner's workflow ID.
export function chipLibrary(definitions: WorkflowDefinition[]) {
  const used = new Set<number>();
  return definitions.filter(d => d.recipe_text && d.recipe_version_hash)
    .sort((a, b) => a.created_at.localeCompare(b.created_at) || a.id.localeCompare(b.id))
    .map(d => {
      let n = 0;
      for (const c of d.id) n = (Math.imul(n, 31) + c.charCodeAt(0)) >>> 0;
      n %= 100000000;
      while (used.has(n)) n = (n + 1) % 100000000;
      used.add(n);
      const inputs = Array.from(d.recipe_text!.matchAll(/^\s*INPUT\s+\$(\w+)\s+AS\s+(\S+)/gim),
        ([, name, type]) => ({ name, type }));
      return { id: d.id, number: String(n).padStart(8, "0"), title: d.name,
        hash: d.recipe_version_hash!, source: d.recipe_text!, inputs, kind: "recipe" };
    });
}

type Slot = { id: string; hash: string; dependencies: string[]; input: Record<string, string> };

export const useChipScheduler = defineStore("chipScheduler", () => {
  const wf = useWorkflowStore();
  const extraChips = ref<LibraryChip[]>([]);
  const scheduleSource = ref("");
  const scheduleSteps = ref<ScheduleStep[]>([]);
  const scheduleDevice = ref("");
  const scheduleNote = ref("");
  const peerSchedules = ref<Array<{ host: string; device: string; chips: Array<{ title: string; at: string }> }>>([]);
  const library = computed(() => [...chipLibrary(wf.workflowDefinitions), ...extraChips.value]);
  const sequence = ref<Slot[]>([]);
  const running = ref(false);
  const built = ref(false);
  const message = ref("");
  const problem = ref("");
  const states = ref<Record<string, string>>({});
  const current = ref("");
  const stopping = ref(false);
  const find = (id: string) => library.value.find(c => c.id === id);

  function reset() {
    built.value = false;
    message.value = problem.value = "";
    states.value = {};
  }
  watch(sequence, reset, { deep: true, flush: "sync" });
  function add(id: string) {
    const chip = find(id);
    if (!chip || running.value || sequence.value.some(s => s.id === id)) return;
    sequence.value.push({ id, hash: chip.hash, dependencies: [], input: {} });
  }
  function move(index: number, delta: number) {
    const to = index + delta;
    if (running.value || !sequence.value[to]) return;
    const [slot] = sequence.value.splice(index, 1);
    sequence.value.splice(to, 0, slot);
  }
  function remove(id: string) {
    if (running.value) return;
    sequence.value = sequence.value.filter(s => s.id !== id);
    for (const slot of sequence.value) slot.dependencies = slot.dependencies.filter(dep => dep !== id);
  }
  function check() {
    if (!sequence.value.length) return "Add a chip first.";
    const ready = new Set<string>();
    for (const slot of sequence.value) {
      const chip = find(slot.id);
      if (!chip || chip.hash !== slot.hash) return "A chip changed or is unavailable. Remove it and rebuild.";
      for (const dep of slot.dependencies) {
        if (!ready.has(dep)) return `Place ${find(dep)?.title || dep} before ${chip.title}. Check for circular links.`;
      }
      for (const field of chip.inputs) {
        if (!slot.input[field.name]?.trim()) return `Set $${field.name} for ${chip.title}.`;
      }
      ready.add(slot.id);
    }
    return "";
  }
  function build() {
    if (running.value) return;
    reset();
    problem.value = check();
    built.value = !problem.value;
    if (built.value) message.value = "Ready to run once.";
  }
  async function stop() {
    stopping.value = true;
    if (current.value) await wf.cancelRun(current.value);
  }
  async function run() {
    if (running.value || !built.value) return;
    build();
    if (!built.value) return;
    built.value = false;
    running.value = true;
    stopping.value = false;
    message.value = "";
    try {
      for (const slot of sequence.value) {
        if (stopping.value) break;
        const chip = find(slot.id);
        if (!chip || chip.hash !== slot.hash) throw new Error("Chip unavailable. Rebuild the sequence.");
        states.value[slot.id] = "Starting";
        const id = chip.kind === "snack" || chip.kind === "script"
          ? await runHostChip(slot.id)
          : await wf.runRecipeOnce(slot.id, slot.input);
        if (!id) {
          states.value[slot.id] = "Not started";
          throw new Error(wf.recipeError || "No run receipt. Check Workflow Queue.");
        }
        current.value = id;
        if (chip.kind === "snack" || chip.kind === "script") {
          states.value[slot.id] = "completed";
          current.value = "";
          continue;
        }
        if (stopping.value) await wf.cancelRun(id);
        const deadline = Date.now() + 300000;
        while (true) {
          const receipt = wf.workflowRuns.find(r => r.run_id === id);
          if (!receipt || Date.now() >= deadline) {
            states.value[slot.id] = "Check queue";
            throw new Error("Could not confirm completion. Check Workflow Queue before retrying.");
          }
          states.value[slot.id] = receipt.status;
          if (receipt.status === "completed") break;
          if (receipt.status !== "running" || stopping.value) {
            throw new Error(`${chip.title} · ${receipt.status}. No further chips started.`);
          }
          await new Promise(resolve => setTimeout(resolve, 1000));
          await wf.fetchWorkflowRuns();
        }
        current.value = "";
      }
      if (!stopping.value) finishWorkflow({ tab: "automation" });
      message.value = stopping.value ? "Sequence stopped." : "Sequence completed.";
    } catch (error) {
      problem.value = error instanceof Error ? error.message : "Sequence stopped.";
    } finally {
      running.value = false;
      current.value = "";
    }
  }
  async function runHostChip(chipId: string): Promise<string | null> {
    const res = await fetch(`${SNACKBAR_BASE}/api/host/chips/${encodeURIComponent(chipId)}/run`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: "{}",
      signal: AbortSignal.timeout(130000),
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok || data.success === false) {
      problem.value = data.error || "Chip did not run.";
      return null;
    }
    return chipId;
  }

  async function loadDeviceSchedule() {
    scheduleNote.value = "";
    try {
      const [chipsRes, scheduleRes, hostsRes] = await Promise.all([
        fetch(`${SNACKBAR_BASE}/api/host/chips`, { signal: AbortSignal.timeout(8000) }),
        fetch(`${SNACKBAR_BASE}/api/host/schedule-block`, { signal: AbortSignal.timeout(8000) }),
        fetch(`${SNACKBAR_BASE}/api/system/hosts`, { signal: AbortSignal.timeout(8000) }),
      ]);
      if (chipsRes.ok) {
        const data = await chipsRes.json();
        extraChips.value = (Array.isArray(data.chips) ? data.chips : []).map((chip: { id: string; title: string; source: string; kind: string }, index: number) => ({
          id: chip.id,
          number: String(index + 1).padStart(8, "0"),
          title: chip.title,
          hash: chip.id,
          source: chip.source,
          inputs: [],
          kind: chip.kind,
        }));
      }
      if (scheduleRes.ok) {
        const data = await scheduleRes.json();
        scheduleSource.value = String(data.source || "");
        scheduleSteps.value = Array.isArray(data.steps) ? data.steps : [];
        scheduleDevice.value = String(data.device || data.host_device || "");
        if (data.ok === false) scheduleNote.value = "This device schedule needs a fix before it can run.";
      }
      if (hostsRes.ok) {
        const data = await hostsRes.json();
        const rows = Array.isArray(data.hosts) ? data.hosts : [];
        peerSchedules.value = rows
          .filter((row: { state?: string; schedule?: { device?: string } }) => row.state && row.state !== "local")
          .map((row: { host: string; schedule?: { device?: string; chips?: Array<{ title: string; at: string }> } }) => ({
            host: row.host,
            device: row.schedule?.device || "",
            chips: row.schedule?.chips || [],
          }));
      }
    } catch {
      scheduleNote.value = "The device schedule is unavailable.";
    }
  }

  async function saveDeviceSchedule() {
    const res = await fetch(`${SNACKBAR_BASE}/api/host/schedule-block`, {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ source: scheduleSource.value }),
      signal: AbortSignal.timeout(15000),
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok || data.ok === false) {
      scheduleNote.value = data.diagnostics?.[0]?.message || data.error || "Schedule was not saved.";
      return false;
    }
    scheduleSteps.value = Array.isArray(data.steps) ? data.steps : scheduleSteps.value;
    scheduleNote.value = `${scheduleDevice.value || "This device"} schedule saved.`;
    return true;
  }

  function setStepTime(index: number, at: string) {
    const step = scheduleSteps.value[index];
    if (!step) return;
    step.at = at;
    scheduleSource.value = renderSchedule(scheduleDevice.value, scheduleSteps.value, scheduleSource.value);
  }

  return {
    library, sequence, states, running, stopping, built, message, problem, find, add, move, remove, build, run, stop,
    scheduleSource, scheduleSteps, scheduleDevice, scheduleNote, peerSchedules, loadDeviceSchedule, saveDeviceSchedule, setStepTime,
  };
});

function renderSchedule(device: string, steps: ScheduleStep[], previous: string) {
  const title = previous.match(/^RECIPE\s+"([^"]+)"/m)?.[1] || device || "schedule";
  const timezone = previous.match(/^TIMEZONE\s+(\S+)/m)?.[1] || "host";
  const lines = [`RECIPE "${title}"`, "VERSION 1", `DEVICE ${device || "wonderland"}`, `TIMEZONE ${timezone}`, ""];
  let container = "";
  for (const step of steps) {
    if (step.container !== container) {
      container = step.container;
      lines.push(`CONTAINER "${container}"`);
    }
    lines.push(`STEP "${step.title}"`, `  USE ${step.use}`, `  AT ${step.at}`);
    for (const [key, value] of Object.entries(step.params || {})) {
      const rendered = typeof value === "string" ? `"${value}"` : String(value);
      lines.push(`  WITH ${key} = ${rendered}`);
    }
    lines.push("");
  }
  return lines.join("\n");
}
