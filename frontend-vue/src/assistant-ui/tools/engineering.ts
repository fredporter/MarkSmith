/**
 * @module assistant-ui/tools/engineering
 * @description uEngineering human tools for the embedded assistant surface.
 *
 * Execution stays in uEngineering (board store, approvals, executor). These
 * tools only collect the user's decision in the thread; the host surface
 * forwards approved results to uEngineering, which re-validates them.
 */
import { defineToolkit } from "@assistant-ui/core/store";
import type { ToolCallMessagePartComponent } from "@assistant-ui/core/react";
import EngineeringApproval from "./EngineeringApproval.vue";

const asToolUI = (component: unknown) =>
  component as ToolCallMessagePartComponent<any, any>;

export interface EngineeringApprovalArgs {
  cardId: string;
  title: string;
  summary?: string;
  board?: string;
  revision?: number;
  commit?: string;
}

export const engineeringToolkit = defineToolkit({
  "engineering.approve_card": {
    type: "human",
    description:
      "Ask the user to approve a uEngineering card in Review. Approval is recorded by uEngineering after its own checks pass.",
    parameters: {
      type: "object",
      properties: {
        cardId: { type: "string", description: "uEngineering card id" },
        title: { type: "string", description: "Card title shown to the user" },
        summary: { type: "string", description: "Short summary of the work under review" },
        board: { type: "string", description: "Board id the card belongs to" },
        revision: { type: "number", description: "Board engineeringRevision the review was loaded at" },
        commit: { type: "string", description: "Review commit sha" },
      },
      required: ["cardId", "title"],
      additionalProperties: false,
    },
    render: asToolUI(EngineeringApproval),
  },
});
