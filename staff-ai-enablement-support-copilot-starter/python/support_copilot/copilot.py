from __future__ import annotations

from .analyzer import TicketAnalyzer
from .context_aggregator import ContextAggregator
from .decision_engine import DecisionContext, DecisionEngine
from .knowledge_filter import KnowledgeFilter
from .response_builder import MessageContext, ResponseBuilder
from .types import CopilotTools, Evidence, SupportDecision, SupportTicket


async def handle_support_ticket(
    ticket: SupportTicket,
    tools: CopilotTools,
) -> SupportDecision:
    """
    Main orchestration function that coordinates all components.

    Flow:
    1. Analyze ticket (extract area, keywords, clarity)
    2. Aggregate context (search knowledge, find incidents, find owner)
    3. Filter knowledge (status, access, conflicts)
    4. Make decision (respond/clarify/escalate)
    5. Build response (generate message, build evidence)
    6. Return SupportDecision
    """
    try:
        # Step 1: Analyze Ticket
        analyzer = TicketAnalyzer()
        analysis = analyzer.analyze(ticket)

        # Step 2: Aggregate Context (async, parallel)
        aggregator = ContextAggregator()
        context = await aggregator.aggregate(ticket, analysis.affected_area, tools)

        # Step 3: Filter Knowledge
        knowledge_filter = KnowledgeFilter()
        filtered_knowledge = knowledge_filter.apply_filters(
            context.knowledge_docs, ticket
        )

        # Step 4: Make Decision
        engine = DecisionEngine()
        decision_context = DecisionContext(
            ticket=ticket,
            analysis=analysis,
            filtered_knowledge=filtered_knowledge,
            active_incidents=context.active_incidents,
            service_owner=context.service_owner,
        )
        action, decision_notes = engine.make_decision(decision_context)

        # Step 5: Build Response
        builder = ResponseBuilder()
        message_context = MessageContext(
            ticket=ticket,
            action=action,
            knowledge_docs=filtered_knowledge.approved_docs,
            decision_notes=decision_notes,
            owner_team=context.service_owner.team if context.service_owner else None,
        )
        message = await builder.generate_message(message_context, tools.model)
        evidence = builder.build_evidence(filtered_knowledge.approved_docs)

        # Add incident evidence if applicable
        for incident in context.active_incidents:
            if incident.area == analysis.affected_area:
                evidence.append(
                    Evidence(
                        source_id=incident.id,
                        reason=f"Active incident in {incident.area} area",
                    )
                )

        # Step 6: Return SupportDecision
        return SupportDecision(
            action=action,
            message=message,
            evidence=evidence,
            owner=context.service_owner if action == "escalate" else None,
            notes=decision_notes,
        )

    except Exception as e:
        # Error handling: return safe default (escalate with error message)
        return SupportDecision(
            action="escalate",
            message=f"An error occurred processing this ticket. Please escalate to the appropriate team for manual review.",
            notes=[f"Error during processing: {str(e)}"],
        )
