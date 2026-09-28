from __future__ import annotations

from dataclasses import dataclass

from .analyzer import TicketAnalysis
from .knowledge_filter import FilteredKnowledge
from .types import Incident, ServiceOwner, SupportAction, SupportTicket


@dataclass
class DecisionContext:
    """Context needed for decision making."""

    ticket: SupportTicket
    analysis: TicketAnalysis
    filtered_knowledge: FilteredKnowledge
    active_incidents: list[Incident]
    service_owner: ServiceOwner | None


class DecisionEngine:
    """Makes decisions on how to handle support tickets using rule-based logic."""

    def should_escalate(self, context: DecisionContext) -> tuple[bool, list[str]]:
        """
        Determine if a ticket should be escalated.

        Escalate if ANY of these conditions are met:
        1. Active incident exists in the same area as ticket
        2. Knowledge conflicts detected (deprecated vs approved)
        3. No approved knowledge found AND area is identified (route to owner)
        4. Has warnings about restricted access

        Args:
            context: DecisionContext containing ticket and analysis data

        Returns:
            Tuple of (should_escalate, reasons)
        """
        reasons: list[str] = []

        # Check for active incidents in the same area
        if context.analysis.affected_area:
            for incident in context.active_incidents:
                if incident.area == context.analysis.affected_area:
                    reasons.append(
                        f"Active incident {incident.id} in {incident.area} area: {incident.summary}"
                    )

        # Check for knowledge conflicts
        if context.filtered_knowledge.conflicting_doc_ids:
            reasons.append(
                f"Knowledge conflicts detected: deprecated documents conflict with approved ones"
            )

        # Check for no approved knowledge when area is identified (route to owner)
        if (
            not context.filtered_knowledge.has_sufficient_knowledge
            and context.analysis.affected_area is not None
        ):
            reasons.append(
                f"No approved knowledge found for {context.analysis.affected_area} area, routing to service owner"
            )

        # Check for restricted access warnings
        for warning in context.filtered_knowledge.warnings:
            if "access restrictions" in warning.lower():
                reasons.append(f"Restricted access issue: {warning}")

        return (len(reasons) > 0, reasons)

    def should_clarify(self, context: DecisionContext) -> tuple[bool, list[str]]:
        """
        Determine if clarification is needed from the requester.

        Clarify if:
        1. Area cannot be identified (None) AND no knowledge found
        2. Ticket clarity score < 0.5

        Args:
            context: DecisionContext containing ticket and analysis data

        Returns:
            Tuple of (should_clarify, reasons)
        """
        reasons: list[str] = []

        # Check if area cannot be identified and no knowledge found
        if (
            context.analysis.affected_area is None
            and not context.filtered_knowledge.has_sufficient_knowledge
        ):
            reasons.append(
                "Cannot identify affected area and no relevant knowledge found"
            )

        # Check clarity score
        if context.analysis.clarity_score < 0.5:
            reasons.append(
                f"Ticket clarity score ({context.analysis.clarity_score:.2f}) is below threshold (0.5)"
            )

        return (len(reasons) > 0, reasons)

    def should_respond(self, context: DecisionContext) -> tuple[bool, list[str]]:
        """
        Determine if a direct response can be provided.

        Respond if:
        1. Has approved knowledge (filtered_knowledge.has_sufficient_knowledge)
        2. No active incidents in the area
        3. No knowledge conflicts
        4. Clarity score >= 0.5

        Args:
            context: DecisionContext containing ticket and analysis data

        Returns:
            Tuple of (should_respond, reasons)
        """
        reasons: list[str] = []

        # Check if we have approved knowledge
        if not context.filtered_knowledge.has_sufficient_knowledge:
            return (False, ["No approved knowledge available"])

        # Check for active incidents in the area
        if context.analysis.affected_area:
            for incident in context.active_incidents:
                if incident.area == context.analysis.affected_area:
                    return (
                        False,
                        [f"Active incident {incident.id} in {incident.area} area"],
                    )

        # Check for knowledge conflicts
        if context.filtered_knowledge.conflicting_doc_ids:
            return (False, ["Knowledge conflicts detected"])

        # Check clarity score
        if context.analysis.clarity_score < 0.5:
            return (
                False,
                [f"Clarity score ({context.analysis.clarity_score:.2f}) too low"],
            )

        # All conditions met for responding
        reasons.append("Has approved knowledge with no conflicts or incidents")
        reasons.append(f"Clarity score ({context.analysis.clarity_score:.2f}) is sufficient")

        return (True, reasons)

    def make_decision(self, context: DecisionContext) -> tuple[SupportAction, list[str]]:
        """
        Make a decision on how to handle the ticket.

        Decision priority (highest to lowest):
        1. ESCALATE - Safety first, prevent incorrect responses
        2. CLARIFY - Need more information to proceed
        3. RESPOND - Can provide direct answer

        Args:
            context: DecisionContext containing ticket and analysis data

        Returns:
            Tuple of (action, decision_notes)
        """
        # Check for escalation (highest priority - safety)
        should_escalate, escalate_reasons = self.should_escalate(context)
        if should_escalate:
            return ("escalate", escalate_reasons)

        # Check for clarification needed (medium priority)
        should_clarify, clarify_reasons = self.should_clarify(context)
        if should_clarify:
            return ("clarify", clarify_reasons)

        # Check if we can respond (lowest priority - default)
        should_respond, respond_reasons = self.should_respond(context)
        if should_respond:
            return ("respond", respond_reasons)

        # Fallback: unable to determine best action, escalate for safety
        return ("escalate", ["Unable to determine best action, escalating for safety"])
