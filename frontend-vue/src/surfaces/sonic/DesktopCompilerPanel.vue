<template>
  <section class="compiler" aria-label="Sonic Desktop Compiler">
    <header class="compiler__head">
      <div>
        <h2>Sonic Desktop Compiler</h2>
        <p>Describe the desktop in prose, edit the $VARIABLE config sheet or its chips, compile a capsule, then plan a guarded USB reflash. Compile and reflash here are dry-run only — no device is touched.</p>
      </div>
      <div class="compiler__styles" role="group" aria-label="Desktop style">
        <button type="button" class="usx-btn usx-btn--sm usx-btn--secondary" @click="loadDefault('classic-modern')">Classic Modern</button>
        <button type="button" class="usx-btn usx-btn--sm usx-btn--secondary" @click="loadDefault('flat-modern')">Flat Modern</button>
      </div>
    </header>

    <label class="compiler__field">
      <span>1 · Describe it</span>
      <textarea v-model="prose" rows="3" placeholder="Classic Modern System 7, Bootstrap blue, large text, Diamond dashboard, Popcorn on, Chrome, Ventoy timeout 10 seconds…" />
    </label>
    <div class="compiler__actions">
      <button type="button" class="usx-btn usx-btn--primary" :disabled="busy || !prose.trim()" @click="fromProse">Generate config sheet</button>
      <button type="button" class="usx-btn usx-btn--secondary" :disabled="busy || !sheet" @click="validate">Validate sheet</button>
      <button type="button" class="usx-btn usx-btn--secondary" :disabled="busy || !sheet" @click="compile">2 · Compile capsule (dry-run)</button>
    </div>
    <p v-if="status" class="compiler__status" role="status">{{ status }}</p>
    <ul v-if="notes.length" class="compiler__notes">
      <li v-for="note in notes" :key="note">{{ note }}</li>
    </ul>
    <ul v-if="errors.length" class="compiler__errors" role="alert">
      <li v-for="error in errors" :key="error">{{ error }}</li>
    </ul>

    <div v-if="chips.length" class="compiler__chips">
      <h3>Variable chips</h3>
      <div v-for="[group, groupChipsList] in grouped" :key="group" class="compiler__group">
        <h4>{{ group }}</h4>
        <div class="compiler__chip-grid">
          <label v-for="chip in groupChipsList" :key="chip.key" class="compiler__chip">
            <span class="compiler__chip-name">{{ chip.name }}</span>
            <span class="compiler__chip-label">{{ chip.label }}</span>
            <select v-if="chip.kind === 'enum'" :value="String(chip.value)" @change="editChip(chip, ($event.target as HTMLSelectElement).value)">
              <option v-for="choice in chip.choices" :key="choice" :value="choice">{{ choice }}</option>
            </select>
            <select v-else-if="chip.kind === 'bool'" :value="String(chip.value)" @change="editChip(chip, ($event.target as HTMLSelectElement).value === 'true')">
              <option value="true">on</option>
              <option value="false">off</option>
            </select>
            <input v-else-if="chip.kind === 'int'" type="number" :value="Number(chip.value)" :min="chip.bounds[0]" :max="chip.bounds[1]" @change="editChip(chip, Number(($event.target as HTMLInputElement).value))" />
            <input v-else-if="chip.kind === 'color'" type="color" :value="String(chip.value)" @change="editChip(chip, ($event.target as HTMLInputElement).value)" />
            <input v-else-if="chip.kind === 'list'" type="text" :value="(chip.value as string[]).join(', ')" @change="editChip(chip, ($event.target as HTMLInputElement).value.split(',').map((s) => s.trim()).filter(Boolean))" />
            <input v-else type="text" :value="String(chip.value)" @change="editChip(chip, ($event.target as HTMLInputElement).value)" />
          </label>
        </div>
      </div>
    </div>

    <label class="compiler__field">
      <span>Config sheet (editable TOML)</span>
      <textarea v-model="sheet" class="compiler__sheet" rows="18" spellcheck="false" placeholder="Generate a sheet from prose, or load Classic Modern / Flat Modern above." />
    </label>

    <div v-if="capsule" class="compiler__capsule">
      <h3>Capsule {{ capsule.capsule_id }} <span class="compiler__badge">dry-run</span></h3>
      <ul>
        <li v-for="item in capsule.manifest" :key="item.path"><code>{{ item.path }}</code> — {{ item.source }}</li>
      </ul>
      <p>{{ capsule.note }}</p>
    </div>

    <fieldset class="compiler__reflash">
      <legend>3 · Reflash USB (guarded, dry-run)</legend>
      <p>Type the target stick's serial twice, exactly. This only produces a plan; actual flashing stays in Sonic behind its own guard.</p>
      <label class="compiler__field"><span>Target USB serial</span><input v-model="targetSerial" type="text" autocomplete="off" placeholder="e.g. 92072331FD905612879" /></label>
      <label class="compiler__field"><span>Confirm serial</span><input v-model="confirmSerial" type="text" autocomplete="off" /></label>
      <button type="button" class="usx-btn usx-btn--danger" :disabled="busy || !canReflash" @click="reflash">Plan reflash (dry-run, no device touched)</button>
      <ul v-if="reflashPlan.length"><li v-for="step in reflashPlan" :key="step">{{ step }}</li></ul>
    </fieldset>
  </section>
</template>

<script setup lang="ts">
/**
 * @component DesktopCompilerPanel
 * @description Sonic Desktop Compiler: prose -> $VARIABLE sheet + chips ->
 * dry-run capsule -> serial-guarded dry-run reflash plan. USX tokens only,
 * no inline styling.
 * @category surfaces/sonic
 */
import { computed, onMounted, ref } from "vue";
import {
  canReflashDryRun, desktopApi, groupChips, replaceVariableInSheet,
  type CapsuleResult, type DesktopChip, type SheetResult,
} from "./desktopCompiler";

const prose = ref("Classic Modern System 7, Bootstrap blue, Diamond dashboard with Popcorn, Chrome, PressStart2P pre-Mint, Ventoy timeout 10 seconds");
const sheet = ref("");
const chips = ref<DesktopChip[]>([]);
const notes = ref<string[]>([]);
const errors = ref<string[]>([]);
const status = ref("");
const busy = ref(false);
const capsule = ref<CapsuleResult | null>(null);
const targetSerial = ref("");
const confirmSerial = ref("");
const reflashPlan = ref<string[]>([]);

const grouped = computed(() => groupChips(chips.value));
const canReflash = computed(() =>
  canReflashDryRun(capsule.value?.capsule_id ?? "", targetSerial.value, confirmSerial.value));

function apply(result: SheetResult, message: string) {
  if (result.sheet) sheet.value = result.sheet;
  chips.value = result.chips ?? [];
  notes.value = result.notes ?? [];
  errors.value = result.errors ?? [];
  status.value = result.ok ? message : "Sheet needs attention — see errors below.";
  if (result.ok) capsule.value = null;
}

async function run(fn: () => Promise<void>) {
  busy.value = true;
  try { await fn(); }
  catch { errors.value = ["Backend unreachable — is MarkSmith running on 8484?"]; }
  finally { busy.value = false; }
}

const loadDefault = (style: string) => run(async () =>
  apply(await desktopApi.defaultSheet(style), `${style} sheet loaded.`));
const fromProse = () => run(async () =>
  apply(await desktopApi.prose(prose.value), "Config sheet generated from prose."));
const validate = () => run(async () => {
  const result = await desktopApi.validate(sheet.value);
  apply({ ...result, sheet: sheet.value }, "Sheet is valid.");
});
const compile = () => run(async () => {
  const result = await desktopApi.compile(sheet.value);
  errors.value = result.errors ?? (result.error ? [result.error] : []);
  capsule.value = result.ok ? result : null;
  status.value = result.ok ? `Capsule ${result.capsule_id} compiled (dry-run).` : "Compile refused — fix the sheet first.";
});
const reflash = () => run(async () => {
  const result = await desktopApi.reflashDryRun(
    capsule.value?.capsule_id ?? "", targetSerial.value, confirmSerial.value);
  errors.value = result.error ? [result.error] : [];
  reflashPlan.value = result.plan ?? [];
  status.value = result.ok ? "Reflash plan ready (dry-run — nothing written)." : "Reflash plan refused.";
});

function editChip(chip: DesktopChip, value: string | number | boolean | string[]) {
  sheet.value = replaceVariableInSheet(sheet.value, chip.key, value);
  chip.value = value;
  capsule.value = null;
  status.value = `${chip.name} updated in the sheet — validate or compile when ready.`;
}

onMounted(() => loadDefault("classic-modern"));
</script>

<style scoped>
.compiler { display: grid; gap: var(--usx-spacing-md); padding: var(--usx-spacing-md); border: var(--usx-border-width) solid var(--usx-color-border); border-radius: var(--usx-radius-sm); background: var(--usx-color-surface); color: var(--usx-color-on-surface); }
.compiler h2, .compiler h3, .compiler h4, .compiler p { margin: 0; }
.compiler__head { display: flex; flex-wrap: wrap; justify-content: space-between; gap: var(--usx-spacing-sm); }
.compiler__head p { margin-block-start: var(--usx-spacing-xs); font-size: var(--usx-font-size-sm); }
.compiler__styles, .compiler__actions { display: flex; flex-wrap: wrap; gap: var(--usx-spacing-xs); align-items: start; }
.compiler__field { display: grid; gap: var(--usx-spacing-xs); font-size: var(--usx-font-size-sm); font-weight: var(--usx-font-weight-semibold); }
.compiler textarea, .compiler input, .compiler select { min-block-size: var(--usx-touch-min); padding: var(--usx-spacing-xs) var(--usx-spacing-sm); border: var(--usx-border-width) solid var(--usx-color-border); border-radius: var(--usx-radius-sm); background: var(--usx-color-background); color: var(--usx-color-on-surface); font-family: var(--usx-font-family-sans); font-size: var(--usx-font-size-sm); box-sizing: border-box; inline-size: 100%; }
.compiler__sheet { font-family: var(--usx-font-family-mono, monospace); }
.compiler__status { font-size: var(--usx-font-size-sm); font-weight: var(--usx-font-weight-semibold); }
.compiler__notes, .compiler__errors, .compiler__capsule ul, .compiler__reflash ul { margin: 0; padding-inline-start: var(--usx-spacing-md); font-size: var(--usx-font-size-sm); }
.compiler__errors { color: var(--usx-color-danger, var(--usx-color-primary)); }
.compiler__chips, .compiler__group, .compiler__capsule, .compiler__reflash { display: grid; gap: var(--usx-spacing-sm); }
.compiler__chip-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(11rem, 1fr)); gap: var(--usx-spacing-xs); }
.compiler__chip { display: grid; gap: var(--usx-spacing-xs); padding: var(--usx-spacing-xs) var(--usx-spacing-sm); border: var(--usx-border-width) solid var(--usx-color-border); border-radius: var(--usx-radius-sm); background: var(--usx-color-background); }
.compiler__chip-name { font-size: var(--usx-font-size-sm); font-weight: var(--usx-font-weight-semibold); overflow-wrap: anywhere; }
.compiler__chip-label { font-size: var(--usx-font-size-sm); }
.compiler__badge { padding: var(--usx-spacing-xs); border: var(--usx-border-width) solid var(--usx-color-primary); border-radius: var(--usx-radius-sm); font-size: var(--usx-font-size-sm); }
.compiler__reflash { border: var(--usx-border-width) solid var(--usx-color-border); border-radius: var(--usx-radius-sm); padding: var(--usx-spacing-md); }
.compiler__styles .usx-btn, .compiler__actions .usx-btn { inline-size: auto; }
.compiler button:disabled { opacity: 0.5; }
</style>
