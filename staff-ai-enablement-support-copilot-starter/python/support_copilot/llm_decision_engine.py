"""LLM-based decision engine for AI Support Copilot."""

from __future__ import annotations

from dataclasses import dataclass

from .analyzer import TicketAnalysis
from .knowledge_filter import FilteredKnowledge
from .types import Incident, KnowledgeDocument, LanguageModel, ServiceOwner, SupportAction, SupportTicket


@dataclass
class DecisionContext:
    """Context needed for decision making."""

    ticket: SupportTicket
    analysis: TicketAnalysis
    filtered_knowledge: FilteredKnowledge
    active_incidents: list[Incident]
    service_owner: ServiceOwner | None


class LLMDecisionEngine:
    """Makes decisions on how to handle support tickets using LLM reasoning."""

    def __init__(self, model: LanguageModel):
        """
        Initialize the LLM-based decision engine.

        Args:
            model: The language model to use for decision making
        """
        self.model = model

    def _build_system_prompt(self) -> str:
        """Build the system prompt for the LLM decision maker."""
        return """You are an expert support ticket triage system for Talkiatry, a healthcare company.

Your role is to analyze support tickets and decide the best action:
- RESPOND: When you have clear, approved knowledge to solve the issue
- CLARIFY: When the ticket is unclear or missing critical information
- ESCALATE: When there are active incidents, knowledge conflicts, or no solution available

CRITICAL RULES:
1. SAFETY FIRST: If unsure, ESCALATE rather than guess
2. NEVER use deprecated or draft knowledge for RESPOND decisions
3. ALWAYS escalate if there's an active incident affecting the area
4. ALWAYS escalate if knowledge documents conflict
5. CLARIFY if the ticket is vague or missing key details

Output your decision in this EXACT format:
DECISION: [respond|clarify|escalate]
REASON: [Brief explanation in one sentence]

Examples:
DECISION: escalate
REASON: Active incident INC-2041 is affecting scheduling, preventing reliable troubleshooting.

DECISION: respond
REASON: Clear approved knowledge available (KB-101) with no conflicts or incidents.

DECISION: clarify
REASON: Ticket lacks specific details about which feature is affected."""

    def _build_context_prompt(self, context: DecisionContext) -> str:
        """Build the context prompt with all available information."""
        # Build ticket information
        ticket_info = f"""TICKET INFORMATION:
ID: {context.ticket.id}
Title: {context.ticket.title}
Description: {context.ticket.description}
Requester: {context.ticket.requester_role}
Created: {context.ticket.created_at}"""

        # Build analysis information
        analysis_info = f"""
TICKET ANALYSIS:
Affected Area: {context.analysis.affected_area or "Unknown"}
Clarity Score: {context.analysis.clarity_score:.2f} (0=unclear, 1=very clear)
Keywords: {', '.join(sorted(context.analysis.keywords)[:10])}"""

        # Build knowledge information
        if context.filtered_knowledge.approved_docs:
            kb_items = []
            for doc in context.filtered_knowledge.approved_docs[:5]:  # Top 5
                kb_items.append(
                    f"  - {doc.id}: {doc.title} (score: {doc.score:.1f}, status: {doc.status})"
                )
            knowledge_info = f"""
AVAILABLE KNOWLEDGE:
{chr(10).join(kb_items)}"""
        else:
            knowledge_info = "\nAVAILABLE KNOWLEDGE:\n  None found"

        # Build warnings/conflicts
        if context.filtered_knowledge.warnings:
            warnings_info = f"""
WARNINGS:
{chr(10).join(f"  - {warning}" for warning in context.filtered_knowledge.warnings)}"""
        else:
            warnings_info = ""

        if context.filtered_knowledge.conflicting_doc_ids:
            conflicts_info = f"""
KNOWLEDGE CONFLICTS DETECTED:
  Deprecated documents {', '.join(context.filtered_knowledge.conflicting_doc_ids)} conflict with approved knowledge.
  THIS REQUIRES ESCALATION - do not use conflicting knowledge."""
        else:
            conflicts_info = ""

        # Build incident information
        if context.active_incidents:
            incident_items = []
            for inc in context.active_incidents:
                if inc.area == context.analysis.affected_area:
                    incident_items.append(
                        f"  - {inc.id}: {inc.summary} (area: {inc.area}, status: {inc.status})"
                    )
            if incident_items:
                incidents_info = f"""
ACTIVE INCIDENTS (REQUIRES ESCALATION):
{chr(10).join(incident_items)}"""
            else:
                incidents_info = "\nACTIVE INCIDENTS:\n  None affecting this area"
        else:
            incidents_info = "\nACTIVE INCIDENTS:\n  None"

        # Build service owner information
        if context.service_owner:
            owner_info = f"""
SERVICE OWNER:
  Team: {context.service_owner.team}
  Escalation Channel: {context.service_owner.escalation_channel}"""
        else:
            owner_info = ""

        # Combine all context
        full_context = f"""{ticket_info}
{analysis_info}
{knowledge_info}
{warnings_info}
{conflicts_info}
{incidents_info}
{owner_info}

Now analyze this information and make your decision following the rules above."""

        return full_context

    def _parse_decision(self, response: str) -> tuple[SupportAction, list[str]]:
        """
        Parse the LLM response to extract decision and reasoning.

        Args:
            response: Raw LLM response text

        Returns:
            Tuple of (action, decision_notes)
        """
        decision: SupportAction = "escalate"  # Safe default
        notes: list[str] = []

        # Parse response line by line
        for line in response.splitlines():
            line = line.strip()

            if line.startswith("DECISION:"):
                decision_text = line.removeprefix("DECISION:").strip().lower()
                if decision_text in ("respond", "clarify", "escalate"):
                    decision = decision_text  # type: ignore

            elif line.startswith("REASON:"):
                reason = line.removeprefix("REASON:").strip()
                if reason:
                    notes.append(reason)

        # Ensure we have at least one note
        if not notes:
            notes.append("LLM decision made based on available context")

        return (decision, notes)

    async def make_decision(self, context: DecisionContext) -> tuple[SupportAction, list[str]]:
        """
        Use the LLM to make a decision on how to handle the ticket.

        Args:
            context: DecisionContext containing ticket and analysis data

        Returns:
            Tuple of (action, decision_notes)
        """
        # Build prompts
        system_prompt = self._build_system_prompt()
        context_prompt = self._build_context_prompt(context)

        # Call LLM
        try:
            response = await self.model.generate(system_prompt, context_prompt)

            # Parse decision from response
            action, notes = self._parse_decision(response.text)

            return (action, notes)

        except Exception as e:
            # On error, safely escalate
            return ("escalate", [f"Error during LLM decision: {str(e)}"])


class HybridDecisionEngine:
    """
    Hybrid decision engine that uses LLM for decisions but validates with safety rules.

    This provides the best of both worlds:
    - LLM reasoning for nuanced decisions
    - Rule-based safety checks for critical conditions
    """

    def __init__(self, model: LanguageModel):
        """
        Initialize the hybrid decision engine.

        Args:
            model: The language model to use for decision making
        """
        self.model = model

    def _check_safety_rules(self, context: DecisionContext) -> tuple[bool, list[str]]:
        """
        Check critical safety rules that should override LLM decisions.

        Returns:
            Tuple of (must_escalate, reasons)
        """
        reasons: list[str] = []

        # Rule 1: Active incident in same area → MUST escalate
        if context.analysis.affected_area:
            for incident in context.active_incidents:
                if incident.area == context.analysis.affected_area:
                    reasons.append(
                        f"SAFETY OVERRIDE: Active incident {incident.id} in {incident.area} area"
                    )

        # Rule 2: Knowledge conflicts → MUST escalate
        if context.filtered_knowledge.conflicting_doc_ids:
            reasons.append(
                "SAFETY OVERRIDE: Knowledge conflicts detected between deprecated and approved documents"
            )

        return (len(reasons) > 0, reasons)

    async def make_decision(self, context: DecisionContext) -> tuple[SupportAction, list[str]]:
        """
        Make a decision using LLM reasoning with safety rule validation.

        Args:
            context: DecisionContext containing ticket and analysis data

        Returns:
            Tuple of (action, decision_notes)
        """
        # First, check safety rules
        must_escalate, safety_reasons = self._check_safety_rules(context)

        if must_escalate:
            # Safety rules triggered - bypass LLM and escalate immediately
            return ("escalate", safety_reasons)

        # No safety triggers - use LLM for decision
        llm_engine = LLMDecisionEngine(self.model)
        action, notes = await llm_engine.make_decision(context)

        return (action, notes)
