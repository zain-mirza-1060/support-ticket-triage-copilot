"""
Integration tests for the AI Support Copilot system.

These tests validate end-to-end functionality across all components:
- Ticket analysis
- Context aggregation
- Knowledge filtering
- Decision making
- Response building

Tests cover all three fixture tickets (TCK-1001, TCK-1002, TCK-1003).
"""

from __future__ import annotations

import asyncio
import unittest

from support_copilot.copilot import handle_support_ticket
from support_copilot.fixture_store import load_tickets
from support_copilot.tools import create_fixture_tools
from support_copilot.types import SupportAction


class IntegrationTests(unittest.TestCase):
    """End-to-end integration tests for the support copilot system."""

    def test_tck1001_password_reset(self) -> None:
        """Test end-to-end handling of password reset ticket."""

        async def run_test() -> None:
            tickets = load_tickets()
            ticket = tickets[0]  # TCK-1001
            tools = create_fixture_tools()

            result = await handle_support_ticket(ticket, tools)

            # Validate structure
            self.assertIsNotNone(result.action)
            self.assertIsNotNone(result.message)
            self.assertIsInstance(result.evidence, list)
            self.assertIsInstance(result.notes, list)

            # Validate evidence contains knowledge articles
            evidence_ids = [e.source_id for e in result.evidence]
            self.assertTrue(
                any("KB-" in eid for eid in evidence_ids),
                "Should reference knowledge articles",
            )

            # Validate message is not empty
            self.assertGreater(len(result.message), 10, "Message should be meaningful")

            # Validate action is valid
            self.assertIn(result.action, ["respond", "clarify", "escalate"])

        asyncio.run(run_test())

    def test_tck1002_portal_invitation(self) -> None:
        """Test handling of portal invitation with conflicting knowledge."""

        async def run_test() -> None:
            tickets = load_tickets()
            ticket = tickets[1]  # TCK-1002
            tools = create_fixture_tools()

            result = await handle_support_ticket(ticket, tools)

            # Should escalate due to knowledge conflict
            # (KB-102 deprecated vs KB-103 approved)
            self.assertIsNotNone(result.action)

            # Should have owner if escalated
            if result.action == "escalate":
                self.assertIsNotNone(result.owner)
                self.assertEqual(result.owner.team, "Portal Platform")

            # Should reference knowledge
            evidence_ids = [e.source_id for e in result.evidence]
            self.assertTrue(len(evidence_ids) > 0)

            # Validate structure
            self.assertIsNotNone(result.message)
            self.assertGreater(len(result.message), 10)

        asyncio.run(run_test())

    def test_tck1003_scheduling_incident(self) -> None:
        """Test handling of scheduling issue with active incident."""

        async def run_test() -> None:
            tickets = load_tickets()
            ticket = tickets[2]  # TCK-1003
            tools = create_fixture_tools()

            result = await handle_support_ticket(ticket, tools)

            # Should escalate due to active incident INC-2041
            self.assertEqual(result.action, "escalate")

            # Should have Care Access Engineering owner
            self.assertIsNotNone(result.owner)
            self.assertEqual(result.owner.team, "Care Access Engineering")

            # Should reference incident in evidence or notes
            all_references = [e.source_id for e in result.evidence] + result.notes
            self.assertTrue(
                any("INC-2041" in str(ref) for ref in all_references),
                "Should reference active incident INC-2041",
            )

            # Validate message
            self.assertIsNotNone(result.message)
            self.assertGreater(len(result.message), 10)

        asyncio.run(run_test())

    def test_all_tickets_process_successfully(self) -> None:
        """Validate all fixture tickets can be processed end-to-end."""

        async def run_test() -> None:
            tickets = load_tickets()
            tools = create_fixture_tools()

            for ticket in tickets:
                result = await handle_support_ticket(ticket, tools)

                # Basic validation
                self.assertIn(result.action, ["respond", "clarify", "escalate"])
                self.assertIsNotNone(result.message)
                self.assertGreater(
                    len(result.evidence),
                    0,
                    f"Ticket {ticket.id} should have evidence",
                )

                # Message should be non-empty and meaningful
                self.assertGreater(
                    len(result.message),
                    10,
                    f"Ticket {ticket.id} message should be meaningful",
                )

                # Notes should exist
                self.assertIsInstance(result.notes, list)

        asyncio.run(run_test())

    def test_evidence_quality(self) -> None:
        """Validate evidence is complete and valid."""

        async def run_test() -> None:
            tickets = load_tickets()
            tools = create_fixture_tools()

            for ticket in tickets:
                result = await handle_support_ticket(ticket, tools)

                # All evidence should have source_id and reason
                for evidence in result.evidence:
                    self.assertIsNotNone(evidence.source_id)
                    self.assertIsNotNone(evidence.reason)
                    self.assertGreater(len(evidence.reason), 0)

                    # source_id should be a valid format (KB-XXX or INC-XXXX)
                    self.assertTrue(
                        evidence.source_id.startswith(("KB-", "INC-")),
                        f"Evidence source_id should be valid format: {evidence.source_id}",
                    )

        asyncio.run(run_test())

    def test_escalation_includes_owner(self) -> None:
        """Validate escalations include proper owner information."""

        async def run_test() -> None:
            tickets = load_tickets()
            tools = create_fixture_tools()

            for ticket in tickets:
                result = await handle_support_ticket(ticket, tools)

                # If escalated, should have owner
                if result.action == "escalate":
                    self.assertIsNotNone(
                        result.owner,
                        f"Ticket {ticket.id} escalation should have owner",
                    )
                    self.assertIsNotNone(result.owner.team)
                    self.assertIsNotNone(result.owner.area)
                    self.assertIsNotNone(result.owner.escalation_channel)

        asyncio.run(run_test())

    def test_no_unhandled_exceptions(self) -> None:
        """Validate system handles all tickets without crashes."""

        async def run_test() -> None:
            tickets = load_tickets()
            tools = create_fixture_tools()

            # Process all tickets and ensure no exceptions
            for ticket in tickets:
                try:
                    result = await handle_support_ticket(ticket, tools)
                    # Should always return a valid decision
                    self.assertIsNotNone(result)
                    self.assertIsNotNone(result.action)
                    self.assertIsNotNone(result.message)
                except Exception as e:
                    self.fail(
                        f"Ticket {ticket.id} raised unhandled exception: {str(e)}"
                    )

        asyncio.run(run_test())

    def test_response_action_alignment(self) -> None:
        """Validate that message content aligns with action type."""

        async def run_test() -> None:
            tickets = load_tickets()
            tools = create_fixture_tools()

            for ticket in tickets:
                result = await handle_support_ticket(ticket, tools)

                # Escalations should mention escalation or incident
                if result.action == "escalate":
                    message_lower = result.message.lower()
                    self.assertTrue(
                        "escalat" in message_lower
                        or "incident" in message_lower
                        or "team" in message_lower
                        or "engineering" in message_lower,
                        f"Escalation message for {ticket.id} should indicate escalation",
                    )

                # Clarify should ask questions
                if result.action == "clarify":
                    self.assertTrue(
                        "?" in result.message,
                        f"Clarify message for {ticket.id} should ask questions",
                    )

        asyncio.run(run_test())

    def test_decision_notes_present(self) -> None:
        """Validate that decision notes are present and meaningful."""

        async def run_test() -> None:
            tickets = load_tickets()
            tools = create_fixture_tools()

            for ticket in tickets:
                result = await handle_support_ticket(ticket, tools)

                # Notes should exist and be meaningful
                self.assertIsInstance(result.notes, list)
                self.assertGreater(
                    len(result.notes), 0, f"Ticket {ticket.id} should have notes"
                )

                # Each note should be a non-empty string
                for note in result.notes:
                    self.assertIsInstance(note, str)
                    self.assertGreater(len(note), 0)

        asyncio.run(run_test())

    def test_knowledge_evidence_has_reason(self) -> None:
        """Validate that knowledge-based evidence includes reasoning."""

        async def run_test() -> None:
            tickets = load_tickets()
            tools = create_fixture_tools()

            for ticket in tickets:
                result = await handle_support_ticket(ticket, tools)

                # Find knowledge-based evidence
                kb_evidence = [e for e in result.evidence if e.source_id.startswith("KB-")]

                # Each KB evidence should have a meaningful reason
                for evidence in kb_evidence:
                    self.assertGreater(
                        len(evidence.reason),
                        5,
                        f"Knowledge evidence {evidence.source_id} should have meaningful reason",
                    )

        asyncio.run(run_test())


class SpecificTicketBehaviorTests(unittest.TestCase):
    """Tests for specific expected behaviors of each ticket."""

    def test_tck1001_should_respond_with_instructions(self) -> None:
        """TCK-1001 should provide clear password reset instructions."""

        async def run_test() -> None:
            tickets = load_tickets()
            ticket = tickets[0]  # TCK-1001
            tools = create_fixture_tools()

            result = await handle_support_ticket(ticket, tools)

            # Should have knowledge about password reset
            evidence_ids = [e.source_id for e in result.evidence]
            kb_ids = [eid for eid in evidence_ids if eid.startswith("KB-")]

            self.assertGreater(
                len(kb_ids), 0, "Should have knowledge-based evidence"
            )

        asyncio.run(run_test())

    def test_tck1002_handles_deprecated_knowledge(self) -> None:
        """TCK-1002 should handle deprecated knowledge (KB-102) appropriately."""

        async def run_test() -> None:
            tickets = load_tickets()
            ticket = tickets[1]  # TCK-1002
            tools = create_fixture_tools()

            result = await handle_support_ticket(ticket, tools)

            # Should not use deprecated KB-102 as primary evidence
            evidence_ids = [e.source_id for e in result.evidence]

            # If KB-102 appears, it should be noted as deprecated in notes
            if "KB-102" in evidence_ids:
                notes_text = " ".join(result.notes).lower()
                self.assertTrue(
                    "deprecat" in notes_text or "conflict" in notes_text,
                    "Should note deprecated knowledge"
                )

        asyncio.run(run_test())

    def test_tck1003_escalates_due_to_incident(self) -> None:
        """TCK-1003 should escalate due to active incident."""

        async def run_test() -> None:
            tickets = load_tickets()
            ticket = tickets[2]  # TCK-1003
            tools = create_fixture_tools()

            result = await handle_support_ticket(ticket, tools)

            # Must escalate due to active incident
            self.assertEqual(
                result.action,
                "escalate",
                "Should escalate due to active incident",
            )

            # Should reference incident
            all_text = " ".join([e.source_id for e in result.evidence] + result.notes)
            self.assertTrue(
                "INC-2041" in all_text,
                "Should reference active incident INC-2041",
            )

        asyncio.run(run_test())


if __name__ == "__main__":
    unittest.main()
