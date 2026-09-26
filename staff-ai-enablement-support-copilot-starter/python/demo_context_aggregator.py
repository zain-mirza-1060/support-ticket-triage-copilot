"""Demonstration of the ContextAggregator component."""

from __future__ import annotations

import asyncio

from support_copilot.context_aggregator import ContextAggregator
from support_copilot.fixture_store import load_tickets
from support_copilot.tools import create_fixture_tools


async def main() -> None:
    """Demonstrate the ContextAggregator in action."""
    print("=" * 80)
    print("ContextAggregator Demonstration")
    print("=" * 80)

    # Initialize components
    aggregator = ContextAggregator()
    tools = create_fixture_tools()
    tickets = load_tickets()

    # Use the first ticket for demo
    ticket = tickets[0]

    print(f"\nTicket: {ticket.id}")
    print(f"Title: {ticket.title}")
    print(f"Description: {ticket.description[:100]}...")
    print(f"Requester Role: {ticket.requester_role}")

    # Test 1: Aggregate with a specific area
    print("\n" + "-" * 80)
    print("Test 1: Aggregating context WITH area (patient-portal)")
    print("-" * 80)

    context_with_area = await aggregator.aggregate(ticket, "patient-portal", tools)

    print(f"\nKnowledge Documents Found: {len(context_with_area.knowledge_docs)}")
    for doc in context_with_area.knowledge_docs[:3]:
        print(f"  - {doc.id}: {doc.title} (score: {doc.score})")

    print(f"\nActive Incidents: {len(context_with_area.active_incidents)}")
    for incident in context_with_area.active_incidents:
        print(
            f"  - {incident.id}: {incident.summary} (status: {incident.status}, area: {incident.area})"
        )

    if context_with_area.service_owner:
        owner = context_with_area.service_owner
        print(f"\nService Owner:")
        print(f"  - Area: {owner.area}")
        print(f"  - Team: {owner.team}")
        print(f"  - Escalation: {owner.escalation_channel}")
    else:
        print("\nService Owner: None")

    # Test 2: Aggregate without a specific area
    print("\n" + "-" * 80)
    print("Test 2: Aggregating context WITHOUT area")
    print("-" * 80)

    context_without_area = await aggregator.aggregate(ticket, None, tools)

    print(f"\nKnowledge Documents Found: {len(context_without_area.knowledge_docs)}")
    for doc in context_without_area.knowledge_docs[:3]:
        print(f"  - {doc.id}: {doc.title} (score: {doc.score})")

    print(f"\nActive Incidents (all areas): {len(context_without_area.active_incidents)}")
    for incident in context_without_area.active_incidents:
        print(
            f"  - {incident.id}: {incident.summary} (status: {incident.status}, area: {incident.area})"
        )

    if context_without_area.service_owner:
        owner = context_without_area.service_owner
        print(f"\nService Owner:")
        print(f"  - Area: {owner.area}")
        print(f"  - Team: {owner.team}")
    else:
        print("\nService Owner: None (no area specified)")

    # Test 3: Verify incident filtering (only active, no resolved)
    print("\n" + "-" * 80)
    print("Test 3: Verifying incident filtering")
    print("-" * 80)

    all_incidents_scheduling = await tools.find_active_incidents("scheduling")
    filtered_incidents = await aggregator.find_incidents("scheduling", tools)

    print(f"\nRaw incidents from tools: {len(all_incidents_scheduling)}")
    print(f"Filtered active incidents: {len(filtered_incidents)}")
    print("\nFiltered incidents (no resolved):")
    for incident in filtered_incidents:
        print(f"  - {incident.id}: status={incident.status}")

    print("\n" + "=" * 80)
    print("Demonstration complete!")
    print("=" * 80)


if __name__ == "__main__":
    asyncio.run(main())
