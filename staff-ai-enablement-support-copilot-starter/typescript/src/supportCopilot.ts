import type {
  CopilotTools,
  SupportDecision,
  SupportTicket,
} from "./types.ts";

/**
 * Implement the Product Support Copilot here.
 *
 * The current response is only a safe placeholder so the starter repository
 * runs before any candidate changes are made.
 */
export async function handleSupportTicket(
  ticket: SupportTicket,
  tools: CopilotTools,
): Promise<SupportDecision> {
  void ticket;
  void tools;

  return {
    action: "escalate",
    message: "The Product Support Copilot has not been implemented yet.",
    evidence: [],
    notes: ["Starter implementation"],
  };
}
