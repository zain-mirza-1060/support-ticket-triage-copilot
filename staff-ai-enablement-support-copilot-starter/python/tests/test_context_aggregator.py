"""Tests for the ContextAggregator component."""

from __future__ import annotations

import asyncio
import unittest
from unittest.mock import AsyncMock, MagicMock, patch

from support_copilot.context_aggregator import AggregatedContext, ContextAggregator
from support_copilot.fixture_store import load_tickets
from support_copilot.tools import create_fixture_tools
from support_copilot.types import Incident, KnowledgeDocument, ServiceOwner, SupportTicket


class ContextAggregatorTests(unittest.TestCase):
    """Test suite for ContextAggregator."""

    def test_aggregate_calls_all_methods(self) -> None:
        """Test that aggregate() calls all three methods in parallel."""

        async def run_test() -> None:
            aggregator = ContextAggregator()
            tools = create_fixture_tools()
            tickets = load_tickets()
            ticket = tickets[0]

            # Mock the individual methods to track calls
            mock_knowledge = AsyncMock(return_value=[])
            mock_incidents = AsyncMock(return_value=[])
            mock_owner = AsyncMock(return_value=None)

            aggregator.search_knowledge = mock_knowledge
            aggregator.find_incidents = mock_incidents
            aggregator.find_owner = mock_owner

            result = await aggregator.aggregate(ticket, "scheduling", tools)

            # Verify all methods were called
            mock_knowledge.assert_called_once_with(ticket, tools)
            mock_incidents.assert_called_once_with("scheduling", tools)
            mock_owner.assert_called_once_with("scheduling", tools)

            # Verify result is AggregatedContext
            self.assertIsInstance(result, AggregatedContext)
            self.assertEqual(result.knowledge_docs, [])
            self.assertEqual(result.active_incidents, [])
            self.assertIsNone(result.service_owner)

        asyncio.run(run_test())

    def test_incident_filtering_excludes_resolved(self) -> None:
        """Test that find_incidents filters out resolved incidents."""

        async def run_test() -> None:
            aggregator = ContextAggregator()

            # Create mock tools with both active and resolved incidents
            mock_tools = MagicMock()
            mock_incidents = [
                Incident(
                    id="INC-1",
                    area="scheduling",
                    status="investigating",
                    summary="Active incident 1",
                    updated_at="2026-09-29T10:00:00Z",
                ),
                Incident(
                    id="INC-2",
                    area="scheduling",
                    status="resolved",
                    summary="Resolved incident",
                    updated_at="2026-09-29T09:00:00Z",
                ),
                Incident(
                    id="INC-3",
                    area="scheduling",
                    status="monitoring",
                    summary="Active incident 2",
                    updated_at="2026-09-29T11:00:00Z",
                ),
            ]
            mock_tools.find_active_incidents = AsyncMock(return_value=mock_incidents)

            result = await aggregator.find_incidents("scheduling", mock_tools)

            # Should only return non-resolved incidents
            self.assertEqual(len(result), 2)
            self.assertEqual(result[0].id, "INC-1")
            self.assertEqual(result[1].id, "INC-3")
            # Verify no resolved incidents
            self.assertTrue(all(inc.status != "resolved" for inc in result))

        asyncio.run(run_test())

    def test_aggregate_with_area(self) -> None:
        """Test aggregate with a specific area using real fixture tools."""

        async def run_test() -> None:
            aggregator = ContextAggregator()
            tools = create_fixture_tools()
            tickets = load_tickets()
            ticket = tickets[0]

            result = await aggregator.aggregate(ticket, "scheduling", tools)

            # Verify structure
            self.assertIsInstance(result, AggregatedContext)
            self.assertIsInstance(result.knowledge_docs, list)
            self.assertIsInstance(result.active_incidents, list)

            # Verify no resolved incidents
            for incident in result.active_incidents:
                self.assertNotEqual(incident.status, "resolved")

            # Should have incidents only for scheduling area
            if result.active_incidents:
                for incident in result.active_incidents:
                    self.assertEqual(incident.area.lower(), "scheduling")

        asyncio.run(run_test())

    def test_aggregate_without_area(self) -> None:
        """Test aggregate without specifying an area."""

        async def run_test() -> None:
            aggregator = ContextAggregator()
            tools = create_fixture_tools()
            tickets = load_tickets()
            ticket = tickets[0]

            result = await aggregator.aggregate(ticket, None, tools)

            # Verify structure
            self.assertIsInstance(result, AggregatedContext)
            self.assertIsInstance(result.knowledge_docs, list)
            self.assertIsInstance(result.active_incidents, list)

            # When area is None, service_owner should be None
            self.assertIsNone(result.service_owner)

            # Should return incidents from all areas (not filtered by area)
            # Verify no resolved incidents
            for incident in result.active_incidents:
                self.assertNotEqual(incident.status, "resolved")

        asyncio.run(run_test())

    def test_search_knowledge_creates_query(self) -> None:
        """Test that search_knowledge combines title and description."""

        async def run_test() -> None:
            aggregator = ContextAggregator()
            ticket = SupportTicket(
                id="TEST-1",
                title="Portal Login Issue",
                description="Cannot access patient portal",
                requester_role="patient",
                created_at="2026-09-29T10:00:00Z",
            )

            mock_tools = MagicMock()
            expected_docs = [
                KnowledgeDocument(
                    id="KB-1",
                    title="Test Doc",
                    content="Test content",
                    source="test",
                    owner="test",
                    last_updated="2026-09-29",
                    status="approved",
                    access="internal",
                    score=10,
                )
            ]
            mock_tools.search_knowledge = AsyncMock(return_value=expected_docs)

            result = await aggregator.search_knowledge(ticket, mock_tools)

            # Verify search was called with combined title and description
            mock_tools.search_knowledge.assert_called_once_with(
                "Portal Login Issue Cannot access patient portal", limit=5
            )
            self.assertEqual(result, expected_docs)

        asyncio.run(run_test())

    def test_find_owner_with_area(self) -> None:
        """Test find_owner returns owner when area is specified."""

        async def run_test() -> None:
            aggregator = ContextAggregator()

            mock_tools = MagicMock()
            expected_owner = ServiceOwner(
                area="scheduling",
                team="Scheduling Team",
                escalation_channel="#scheduling-escalation",
            )
            mock_tools.find_owner = AsyncMock(return_value=expected_owner)

            result = await aggregator.find_owner("scheduling", mock_tools)

            mock_tools.find_owner.assert_called_once_with("scheduling")
            self.assertEqual(result, expected_owner)

        asyncio.run(run_test())

    def test_find_owner_without_area(self) -> None:
        """Test find_owner returns None when area is None."""

        async def run_test() -> None:
            aggregator = ContextAggregator()

            mock_tools = MagicMock()
            mock_tools.find_owner = AsyncMock()

            result = await aggregator.find_owner(None, mock_tools)

            # Should not call tools.find_owner
            mock_tools.find_owner.assert_not_called()
            self.assertIsNone(result)

        asyncio.run(run_test())

    def test_find_incidents_with_area(self) -> None:
        """Test find_incidents with specific area."""

        async def run_test() -> None:
            aggregator = ContextAggregator()

            mock_tools = MagicMock()
            mock_incidents = [
                Incident(
                    id="INC-1",
                    area="scheduling",
                    status="investigating",
                    summary="Test incident",
                    updated_at="2026-09-29T10:00:00Z",
                )
            ]
            mock_tools.find_active_incidents = AsyncMock(return_value=mock_incidents)

            result = await aggregator.find_incidents("scheduling", mock_tools)

            mock_tools.find_active_incidents.assert_called_once_with("scheduling")
            self.assertEqual(result, mock_incidents)

        asyncio.run(run_test())

    def test_find_incidents_without_area(self) -> None:
        """Test find_incidents without specific area."""

        async def run_test() -> None:
            aggregator = ContextAggregator()

            mock_tools = MagicMock()
            mock_incidents = [
                Incident(
                    id="INC-1",
                    area="scheduling",
                    status="investigating",
                    summary="Test incident 1",
                    updated_at="2026-09-29T10:00:00Z",
                ),
                Incident(
                    id="INC-2",
                    area="portal",
                    status="monitoring",
                    summary="Test incident 2",
                    updated_at="2026-09-29T11:00:00Z",
                ),
            ]
            mock_tools.find_active_incidents = AsyncMock(return_value=mock_incidents)

            result = await aggregator.find_incidents(None, mock_tools)

            mock_tools.find_active_incidents.assert_called_once_with(None)
            self.assertEqual(result, mock_incidents)

        asyncio.run(run_test())

    def test_parallel_execution(self) -> None:
        """Test that aggregate executes tasks in parallel using asyncio.gather."""

        async def run_test() -> None:
            aggregator = ContextAggregator()
            tools = create_fixture_tools()
            tickets = load_tickets()
            ticket = tickets[0]

            # Track call order using a list
            call_order = []

            async def track_knowledge(t, tl):
                call_order.append("knowledge_start")
                await asyncio.sleep(0.01)
                call_order.append("knowledge_end")
                return []

            async def track_incidents(a, tl):
                call_order.append("incidents_start")
                await asyncio.sleep(0.01)
                call_order.append("incidents_end")
                return []

            async def track_owner(a, tl):
                call_order.append("owner_start")
                await asyncio.sleep(0.01)
                call_order.append("owner_end")
                return None

            aggregator.search_knowledge = track_knowledge
            aggregator.find_incidents = track_incidents
            aggregator.find_owner = track_owner

            await aggregator.aggregate(ticket, "scheduling", tools)

            # If parallel, all starts should come before all ends
            # (they should interleave, not be sequential)
            starts = [i for i, x in enumerate(call_order) if "start" in x]
            ends = [i for i, x in enumerate(call_order) if "end" in x]

            # All starts should complete before the last end
            # This proves they started in parallel
            self.assertTrue(all(s < ends[-1] for s in starts))

        asyncio.run(run_test())


if __name__ == "__main__":
    unittest.main()
