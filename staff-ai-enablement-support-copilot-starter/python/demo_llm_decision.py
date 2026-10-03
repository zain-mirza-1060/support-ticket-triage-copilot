"""Demo script showing LLM-based decision making vs rule-based."""

import asyncio

from support_copilot.analyzer import TicketAnalyzer
from support_copilot.context_aggregator import ContextAggregator
from support_copilot.decision_engine import DecisionContext, DecisionEngine
from support_copilot.fixture_store import load_tickets
from support_copilot.knowledge_filter import KnowledgeFilter
from support_copilot.llm_decision_engine import HybridDecisionEngine, LLMDecisionEngine
from support_copilot.tools import create_fixture_tools


async def main():
    """Compare rule-based vs LLM-based decision making."""
    print("=" * 80)
    print("COMPARISON: Rule-Based vs LLM-Based Decision Making")
    print("=" * 80)
    print()

    # Load components
    tickets = load_tickets()
    tools = create_fixture_tools()
    analyzer = TicketAnalyzer()
    aggregator = ContextAggregator()
    knowledge_filter = KnowledgeFilter()

    # Create both decision engines
    rule_engine = DecisionEngine()
    llm_engine = LLMDecisionEngine(tools.model)
    hybrid_engine = HybridDecisionEngine(tools.model)

    for ticket in tickets:
        print(f"\n{'=' * 80}")
        print(f"TICKET: {ticket.id} - {ticket.title}")
        print(f"{'=' * 80}")

        # Analyze and gather context
        analysis = analyzer.analyze(ticket)
        context_data = await aggregator.aggregate(ticket, analysis.affected_area, tools)
        filtered_knowledge = knowledge_filter.apply_filters(
            context_data.knowledge_docs, ticket
        )

        # Create decision context
        decision_context = DecisionContext(
            ticket=ticket,
            analysis=analysis,
            filtered_knowledge=filtered_knowledge,
            active_incidents=context_data.active_incidents,
            service_owner=context_data.service_owner,
        )

        # Make decisions with all three engines
        print("\n📋 TICKET CONTEXT:")
        print(f"   Area: {analysis.affected_area}")
        print(f"   Clarity: {analysis.clarity_score:.2f}")
        print(f"   Knowledge: {len(filtered_knowledge.approved_docs)} approved docs")
        print(f"   Conflicts: {len(filtered_knowledge.conflicting_doc_ids)} conflicts")
        print(f"   Active Incidents: {len(context_data.active_incidents)}")

        # Rule-based decision
        rule_action, rule_notes = rule_engine.make_decision(decision_context)
        print("\n🤖 RULE-BASED DECISION:")
        print(f"   Action: {rule_action.upper()}")
        print(f"   Reasoning: {rule_notes[0] if rule_notes else 'N/A'}")

        # LLM-based decision
        llm_action, llm_notes = await llm_engine.make_decision(decision_context)
        print("\n🧠 LLM-BASED DECISION:")
        print(f"   Action: {llm_action.upper()}")
        print(f"   Reasoning: {llm_notes[0] if llm_notes else 'N/A'}")

        # Hybrid decision
        hybrid_action, hybrid_notes = await hybrid_engine.make_decision(decision_context)
        print("\n⚡ HYBRID DECISION (LLM + Safety Rules):")
        print(f"   Action: {hybrid_action.upper()}")
        print(f"   Reasoning: {hybrid_notes[0] if hybrid_notes else 'N/A'}")

        # Comparison
        print("\n📊 COMPARISON:")
        if rule_action == llm_action == hybrid_action:
            print("   ✅ All three engines agree!")
        else:
            print(f"   ⚠️  Differences detected:")
            print(f"      Rule: {rule_action}, LLM: {llm_action}, Hybrid: {hybrid_action}")

    print("\n" + "=" * 80)
    print("DEMO COMPLETE")
    print("=" * 80)
    print("\nKEY INSIGHTS:")
    print("- Rule-Based: Fast, deterministic, but rigid")
    print("- LLM-Based: Flexible reasoning, but needs good prompts")
    print("- Hybrid: Best of both - LLM flexibility + safety guardrails")
    print()


if __name__ == "__main__":
    asyncio.run(main())
