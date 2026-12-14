import type { AssistantRecipe } from "./recipes";

export const assistantRecipe: AssistantRecipe = {
  id: "assistant-ui-vue",
  recipe: "assistant-ui",
  paradigm: "usx",
  version: 1,
  title: "Assistant",
  description: "Chat, draft text and plan your next steps.",
  variant: "page",
  showThreadList: true,
  placeholder: "Ask the assistant…",
  emptyText: "Ask a question, draft something, or plan your next step with your local assistant.",
};

// Keep runtime, system instructions and tools under host control.
export function assistantProps({ variant, showThreadList, placeholder, emptyText }: AssistantRecipe) {
  return { variant, showThreadList, placeholder, emptyText };
}
