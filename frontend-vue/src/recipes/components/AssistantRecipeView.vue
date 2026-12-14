<template>
  <section class="surface assistant-recipe" aria-labelledby="recipe-heading">
    <header>
      <div>
        <h1 id="recipe-heading">{{ assistantRecipe.title }} style recipe</h1>
        <p>Sample replies only. Each example starts fresh.</p>
      </div>
      <button type="button" class="usx-btn reset" aria-label="Reset preview" @click="reset"><UIcon name="refresh" /> <span class="reset-label">Reset preview</span></button>
    </header>
    <div class="samples" role="group" aria-label="Sample replies">
      <button v-for="sample in samples" :key="sample.label" type="button" class="usx-btn"
        :aria-pressed="sample.label === selected.label" @click="choose(sample)">
        <UIcon class="sample-icon" :name="sample.icon" /> {{ sample.label }}
      </button>
    </div>
    <div class="stage">
      <AssistantSurface :key="revision" :runtime="runtime" v-bind="assistantProps(previewRecipe)" />
    </div>
  </section>
</template>

<script setup lang="ts">
import { shallowRef, ref } from "vue";
import AssistantSurface from "@/assistant-ui/AssistantSurface.vue";
import { createAssistantRuntime } from "@/assistant-ui/runtime";
import UIcon from "@/skills/atoms/UIcon.vue";
import { assistantProps, assistantRecipe } from "../assistant";

const previewRecipe = { ...assistantRecipe, showThreadList: false, placeholder: "Try a sample message…" };
const samples = [
  {
    label: "Briefing", icon: "article", prompt: "What needs my attention today?",
    reply: "**The venue confirmed Friday’s show.** The ticket link is still missing.\n\nAsk the box office for the link before scheduling the announcement.",
  },
  {
    label: "Checklist", icon: "checklist", prompt: "Help me prepare the announcement.",
    reply: "**Before publishing**\n\n- Check the show time against the venue calendar.\n- Open the booking link on mobile.\n- Confirm the approved artwork.",
  },
  {
    label: "Code", icon: "code", prompt: "Show me the recipe identifier.",
    reply: "Use `assistant-ui` for the recipe type.\n\n```json\n{\"recipe\": \"assistant-ui\", \"version\": 1}\n```",
  },
];
const selected = shallowRef(samples[0]!);
const revision = ref(0);
function preview() {
  const time = new Date().toISOString();
  const { label, prompt, reply } = selected.value;
  return createAssistantRuntime({
    domain: "recipe",
    initialThreads: [{
      id: "preview", title: label, createdAt: time, updatedAt: time,
      messages: [
        { id: "question", role: "user", content: prompt, createdAt: time },
        { id: "answer", role: "assistant", content: reply, createdAt: time },
      ],
    }],
    replyTransport: async (_text, _history, write) => write(reply),
  }).runtime;
}
const runtime = shallowRef(preview());
function reset() {
  runtime.value = preview();
  revision.value++;
}
function choose(sample: typeof samples[number]) {
  if (sample === selected.value) return;
  selected.value = sample;
  reset();
}
</script>

<style scoped>
.assistant-recipe {
  display: flex;
  flex-direction: column;
  gap: var(--usx-spacing-md);
  padding: var(--usx-spacing-md);
  height: 100%;
  min-height: 0;
  overflow: auto;
}
header, .samples { display: flex; align-items: center; flex-wrap: wrap; gap: var(--usx-spacing-sm); }
header { justify-content: space-between; }
h1, p { margin: 0; }
p { color: var(--usx-color-on-surface-muted); }
[aria-pressed="true"] { color: var(--usx-color-primary); border-color: currentColor; }
.stage {
  flex: 1;
  min-height: 20rem;
  border: var(--usx-border-width) solid var(--usx-color-border);
  border-radius: var(--usx-radius-md);
  overflow: hidden;
}
@media (max-width: 36rem) {
  .assistant-recipe { gap: var(--usx-spacing-sm); padding: var(--usx-spacing-sm); }
  header { display: grid; grid-template-columns: 1fr auto; }
  h1 { font-size: var(--usx-font-size-xl); }
  p { font-size: var(--usx-font-size-sm); }
  .reset .reset-label, .samples .sample-icon { display: none; }
  .samples { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 0; }
  .samples .usx-btn { min-width: 0; padding-inline: var(--usx-spacing-xs); font-size: var(--usx-font-size-sm); }
  .stage { min-height: 28rem; }
}
</style>
