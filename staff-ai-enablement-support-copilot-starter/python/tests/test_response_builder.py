from __future__ import annotations

import asyncio
import unittest

from support_copilot.mock_model import MockLanguageModel
from support_copilot.response_builder import MessageContext, ResponseBuilder
from support_copilot.types import (
    KnowledgeDocument,
    SupportTicket,
)


class TestResponseBuilder(unittest.TestCase):
    def setUp(self) -> None:
        """Set up test fixtures."""
        self.builder = ResponseBuilder()
        self.ticket = SupportTicket(
            id="T-001",
            title="Unable to reset password",
            description="User cannot reset password, getting error message",
            requester_role="clinician",
            created_at="2026-09-29T10:00:00Z",
        )
        self.knowledge_docs = [
            KnowledgeDocument(
                id="KB-101",
                title="Password Reset Process",
                content="Step by step password reset instructions...",
                source="confluence",
                owner="platform-team",
                last_updated="2026-09-01",
                status="approved",
                access="internal",
                score=95,
            ),
            KnowledgeDocument(
                id="KB-102",
                title="Authentication Troubleshooting",
                content="Common auth issues and solutions...",
                source="confluence",
                owner="platform-team",
                last_updated="2026-09-15",
                status="approved",
                access="internal",
                score=88,
            ),
        ]

    def test_system_prompt_is_not_empty(self) -> None:
        """Test that system prompt is not empty."""
        prompt = ResponseBuilder.build_system_prompt()
        self.assertIsInstance(prompt, str)
        self.assertGreater(len(prompt), 0)
        self.assertIn("Talkiatry", prompt)
        self.assertIn("RESPOND", prompt)
        self.assertIn("CLARIFY", prompt)
        self.assertIn("ESCALATE", prompt)

    def test_user_prompt_includes_context_line(self) -> None:
        """Test that user prompt includes CONTEXT: line for MockLanguageModel."""
        context = MessageContext(
            ticket=self.ticket,
            action="respond",
            knowledge_docs=self.knowledge_docs,
            decision_notes=["User verified identity"],
            owner_team=None,
        )

        prompt = self.builder.build_user_prompt(context)

        # Check for CONTEXT: line
        self.assertIn("CONTEXT:", prompt)

        # Verify all key elements are present
        self.assertIn("ACTION: respond", prompt)
        self.assertIn(f"TICKET: {self.ticket.title}", prompt)
        self.assertIn(f"DESCRIPTION: {self.ticket.description}", prompt)
        self.assertIn(f"REQUESTER: {self.ticket.requester_role}", prompt)

    def test_user_prompt_respond_action(self) -> None:
        """Test user prompt for RESPOND action."""
        context = MessageContext(
            ticket=self.ticket,
            action="respond",
            knowledge_docs=self.knowledge_docs,
            decision_notes=["Found relevant KB articles"],
            owner_team=None,
        )

        prompt = self.builder.build_user_prompt(context)

        self.assertIn("ACTION: respond", prompt)
        self.assertIn("Password Reset Process", prompt)
        self.assertIn("KB-101", prompt)
        self.assertIn("Found relevant KB articles", prompt)

    def test_user_prompt_clarify_action(self) -> None:
        """Test user prompt for CLARIFY action."""
        context = MessageContext(
            ticket=self.ticket,
            action="clarify",
            knowledge_docs=[],
            decision_notes=["Need more information about error message"],
            owner_team=None,
        )

        prompt = self.builder.build_user_prompt(context)

        self.assertIn("ACTION: clarify", prompt)
        self.assertIn("Need more information", prompt)

    def test_user_prompt_escalate_action(self) -> None:
        """Test user prompt for ESCALATE action."""
        context = MessageContext(
            ticket=self.ticket,
            action="escalate",
            knowledge_docs=[],
            decision_notes=["Database issue requires engineering team"],
            owner_team="Platform Engineering",
        )

        prompt = self.builder.build_user_prompt(context)

        self.assertIn("ACTION: escalate", prompt)
        self.assertIn("Escalate to: Platform Engineering", prompt)
        self.assertIn("Database issue", prompt)

    def test_message_generation_with_mock_model(self) -> None:
        """Test message generation with MockLanguageModel."""

        async def run_test() -> None:
            mock_model = MockLanguageModel()
            context = MessageContext(
                ticket=self.ticket,
                action="respond",
                knowledge_docs=self.knowledge_docs,
                decision_notes=["Password reset instructions available"],
                owner_team=None,
            )

            message = await self.builder.generate_message(context, mock_model)

            # MockLanguageModel returns the CONTEXT: line content
            self.assertIsInstance(message, str)
            self.assertGreater(len(message), 0)

            # Verify the model was called
            self.assertEqual(len(mock_model.calls), 1)
            system_prompt, user_prompt = mock_model.calls[0]
            self.assertIn("Talkiatry", system_prompt)
            self.assertIn("CONTEXT:", user_prompt)

        asyncio.run(run_test())

    def test_message_generation_all_actions(self) -> None:
        """Test message generation for all three action types."""

        async def run_test() -> None:
            mock_model = MockLanguageModel()

            # Test RESPOND
            respond_context = MessageContext(
                ticket=self.ticket,
                action="respond",
                knowledge_docs=self.knowledge_docs,
                decision_notes=["Solution available"],
                owner_team=None,
            )
            respond_msg = await self.builder.generate_message(
                respond_context, mock_model
            )
            self.assertIsInstance(respond_msg, str)

            # Test CLARIFY
            clarify_context = MessageContext(
                ticket=self.ticket,
                action="clarify",
                knowledge_docs=[],
                decision_notes=["Need more details"],
                owner_team=None,
            )
            clarify_msg = await self.builder.generate_message(
                clarify_context, mock_model
            )
            self.assertIsInstance(clarify_msg, str)

            # Test ESCALATE
            escalate_context = MessageContext(
                ticket=self.ticket,
                action="escalate",
                knowledge_docs=[],
                decision_notes=["Requires specialist team"],
                owner_team="Security Team",
            )
            escalate_msg = await self.builder.generate_message(
                escalate_context, mock_model
            )
            self.assertIsInstance(escalate_msg, str)

            # Verify all three calls were made
            self.assertEqual(len(mock_model.calls), 3)

        asyncio.run(run_test())

    def test_build_evidence_from_knowledge_docs(self) -> None:
        """Test evidence building from knowledge documents."""
        evidence_list = self.builder.build_evidence(self.knowledge_docs)

        # Should have one evidence entry per document
        self.assertEqual(len(evidence_list), 2)

        # Check first evidence entry
        self.assertEqual(evidence_list[0].source_id, "KB-101")
        self.assertIn("Approved knowledge article", evidence_list[0].reason)
        self.assertIn("Password Reset Process", evidence_list[0].reason)

        # Check second evidence entry
        self.assertEqual(evidence_list[1].source_id, "KB-102")
        self.assertIn("Approved knowledge article", evidence_list[1].reason)
        self.assertIn("Authentication Troubleshooting", evidence_list[1].reason)

    def test_build_evidence_empty_list(self) -> None:
        """Test evidence building with empty document list."""
        evidence_list = self.builder.build_evidence([])
        self.assertEqual(len(evidence_list), 0)

    def test_build_evidence_single_document(self) -> None:
        """Test evidence building with single document."""
        single_doc = [self.knowledge_docs[0]]
        evidence_list = self.builder.build_evidence(single_doc)

        self.assertEqual(len(evidence_list), 1)
        self.assertEqual(evidence_list[0].source_id, "KB-101")
        self.assertIn("Password Reset Process", evidence_list[0].reason)

    def test_context_with_no_additional_info(self) -> None:
        """Test user prompt with minimal context."""
        context = MessageContext(
            ticket=self.ticket,
            action="respond",
            knowledge_docs=[],
            decision_notes=[],
            owner_team=None,
        )

        prompt = self.builder.build_user_prompt(context)

        # Should still have CONTEXT: line even if empty
        self.assertIn("CONTEXT:", prompt)
        self.assertIn("No additional context", prompt)


if __name__ == "__main__":
    unittest.main()
