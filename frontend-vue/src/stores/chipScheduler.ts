import { finishWorkflow } from "./surfaceHistory";
import { computed, ref, watch } from "vue";
import { defineStore } from "pinia";
import { useWorkflowStore, type WorkflowDefinition } from "./workflow";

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
        hash: d.recipe_version_hash!, source: d.recipe_text!, inputs };
    });
}

type Slot = { id: string; hash: string; dependencies: string[]; input: Record<string, string> };

export const useChipScheduler = defineStore("chipScheduler", () => {
  const wf = useWorkflowStore();
  const library = computed(() => chipLibrary(wf.workflowDefinitions));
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
        const id = await wf.runRecipeOnce(slot.id, slot.input);
        if (!id) {
          states.value[slot.id] = "Not started";
          throw new Error(wf.recipeError || "No run receipt. Check Workflow Queue.");
        }
        current.value = id;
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
  return { library, sequence, states, running, stopping, built, message, problem, find, add, move, remove, build, run, stop };
});
