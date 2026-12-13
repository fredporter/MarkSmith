/**
 * @module assistant-ui/tools/uflow
 * @description uFlow (user workflow) human tools for the assistant surface.
 *
 * Human tools render a Vue card in the thread and wait for the user; the
 * result is only a proposal. The uCore backend re-validates every action
 * before executing it — a frontend result is never authority.
 */
import { defineToolkit } from "@assistant-ui/core/store";
import type { ToolCallMessagePartComponent } from "@assistant-ui/core/react";
import { UCORE_BASE } from "@/api/base";
import UflowTaskProposal from "./UflowTaskProposal.vue";
import UflowStepApproval from "./UflowStepApproval.vue";

const asToolUI = (component: unknown) =>
  component as ToolCallMessagePartComponent<any, any>;

export interface UflowTaskProposalArgs {
  title: string;
  description?: string;
  binder?: string;
  priority?: "low" | "medium" | "high";
}

export interface UflowStepApprovalArgs {
  taskId: string;
  stepId: string;
  title: string;
}

export const uflowToolkit = defineToolkit({
  "uflow.propose_task": {
    type: "human",
    description:
      "Propose creating a uFlow task for the user to review. The user confirms or edits before anything is created.",
    parameters: {
      type: "object",
      properties: {
        title: { type: "string", description: "Task title" },
        description: { type: "string", description: "Task description" },
        binder: { type: "string", description: "Binder the task belongs to" },
        priority: { type: "string", enum: ["low", "medium", "high"] },
      },
      required: ["title"],
      additionalProperties: false,
    },
    render: asToolUI(UflowTaskProposal),
  },
  "uflow.approve_step": {
    type: "human",
    description:
      "Ask the user to approve completing a workflow step. Nothing changes until the user confirms.",
    parameters: {
      type: "object",
      properties: {
        taskId: { type: "string", description: "Workflow task id" },
        stepId: { type: "string", description: "Workflow step id" },
        title: { type: "string", description: "Step title shown to the user" },
      },
      required: ["taskId", "stepId", "title"],
      additionalProperties: false,
    },
    render: asToolUI(UflowStepApproval),
  },
});

/** Executes an approved uflow.propose_task result against the uCore API. */
export async function executeUflowTaskProposal(
  args: UflowTaskProposalArgs,
): Promise<{ ok: boolean; taskId?: string; error?: string }> {
  const res = await fetch(`${UCORE_BASE}/api/workflow/tasks`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      title: args.title,
      description: args.description ?? "",
      binder: args.binder ?? "",
      priority: args.priority ?? "medium",
      board: "inbox",
    }),
    signal: AbortSignal.timeout(8000),
  });
  if (!res.ok) return { ok: false, error: "uCore rejected the task." };
  const data = (await res.json().catch(() => null)) as { id?: string } | null;
  return { ok: true, taskId: data?.id };
}
