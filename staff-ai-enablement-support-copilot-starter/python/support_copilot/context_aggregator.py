"""Context aggregator for gathering and combining data from multiple tools."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass

from support_copilot.types import (
    CopilotTools,
    Incident,
    KnowledgeDocument,
    ServiceOwner,
    SupportTicket,
)


@dataclass
class AggregatedContext:
    """Combined context from all tools."""

    knowledge_docs: list[KnowledgeDocument]
    active_incidents: list[Incident]
    service_owner: ServiceOwner | None


class ContextAggregator:
    """Aggregates context from multiple tools in parallel."""

    async def search_knowledge(
        self, ticket: SupportTicket, tools: CopilotTools
    ) -> list[KnowledgeDocument]:
        """Search knowledge base using ticket information.

        Args:
            ticket: The support ticket to search for
            tools: CopilotTools instance for searching

        Returns:
            List of relevant knowledge documents with scores
        """
        query = f"{ticket.title} {ticket.description}"
        return await tools.search_knowledge(query, limit=5)

    async def find_incidents(
        self, area: str | None, tools: CopilotTools
    ) -> list[Incident]:
        """Find active incidents for the given area.

        Args:
            area: Service area to search (None for all areas)
            tools: CopilotTools instance for searching

        Returns:
            List of active incidents (excluding resolved ones)
        """
        incidents = await tools.find_active_incidents(area)
        # Filter out resolved incidents
        return [incident for incident in incidents if incident.status != "resolved"]

    async def find_owner(
        self, area: str | None, tools: CopilotTools
    ) -> ServiceOwner | None:
        """Find service owner for the given area.

        Args:
            area: Service area to find owner for (None returns None)
            tools: CopilotTools instance for searching

        Returns:
            ServiceOwner if area is specified and found, None otherwise
        """
        if area is None:
            return None
        return await tools.find_owner(area)

    async def aggregate(
        self, ticket: SupportTicket, area: str | None, tools: CopilotTools
    ) -> AggregatedContext:
        """Aggregate all context in parallel.

        Args:
            ticket: Support ticket to gather context for
            area: Service area (optional)
            tools: CopilotTools instance

        Returns:
            AggregatedContext with all gathered data
        """
        # Fetch all data in parallel using asyncio.gather
        knowledge_docs, active_incidents, service_owner = await asyncio.gather(
            self.search_knowledge(ticket, tools),
            self.find_incidents(area, tools),
            self.find_owner(area, tools),
        )

        return AggregatedContext(
            knowledge_docs=knowledge_docs,
            active_incidents=active_incidents,
            service_owner=service_owner,
        )
