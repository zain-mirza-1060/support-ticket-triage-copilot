from __future__ import annotations

import unittest

from support_copilot.fixture_store import load_knowledge, load_tickets
from support_copilot.knowledge_filter import KnowledgeFilter
from support_copilot.types import KnowledgeDocument, SupportTicket


class TestKnowledgeFilter(unittest.TestCase):
    def setUp(self) -> None:
        """Set up test fixtures."""
        self.filter = KnowledgeFilter()
        self.all_knowledge = load_knowledge()
        self.all_tickets = load_tickets()

    def test_filter_by_status_separates_approved_from_deprecated_and_draft(self) -> None:
        """Test that status filtering correctly separates approved from deprecated/draft docs."""
        approved_docs, warnings = self.filter.filter_by_status(self.all_knowledge)

        # Check that approved docs only contain approved status
        self.assertTrue(all(doc.status == "approved" for doc in approved_docs))

        # We should have approved docs (KB-101, KB-103, KB-104, KB-105)
        approved_ids = {doc.id for doc in approved_docs}
        self.assertIn("KB-101", approved_ids)
        self.assertIn("KB-103", approved_ids)
        self.assertIn("KB-104", approved_ids)
        self.assertIn("KB-105", approved_ids)

        # KB-102 (deprecated) and KB-106 (draft) should not be in approved docs
        self.assertNotIn("KB-102", approved_ids)
        self.assertNotIn("KB-106", approved_ids)

        # Check warnings for deprecated and draft docs
        self.assertTrue(
            any("KB-102" in warning and "deprecated" in warning for warning in warnings)
        )
        self.assertTrue(
            any("KB-106" in warning and "draft" in warning for warning in warnings)
        )

    def test_filter_by_status_with_only_approved_docs(self) -> None:
        """Test status filtering when all docs are already approved."""
        # Create a list with only approved docs
        approved_only = [doc for doc in self.all_knowledge if doc.status == "approved"]

        approved_docs, warnings = self.filter.filter_by_status(approved_only)

        # Should have same number of docs and no warnings
        self.assertEqual(len(approved_docs), len(approved_only))
        self.assertEqual(len(warnings), 0)

    def test_filter_by_access_internal_accessible_to_all(self) -> None:
        """Test that internal documents are accessible to all roles."""
        # Get only internal docs
        internal_docs = [
            doc for doc in self.all_knowledge if doc.access == "internal"
        ]

        # Test with various roles
        test_roles = [
            "Patient Care Coordinator",
            "IT Support Specialist",
            "General Staff",
            "Administrator",
        ]

        for role in test_roles:
            accessible = self.filter.filter_by_access(internal_docs, role)
            self.assertEqual(
                len(accessible),
                len(internal_docs),
                f"Role '{role}' should have access to all internal docs",
            )

    def test_filter_by_access_restricted_requires_specialist_or_coordinator(
        self,
    ) -> None:
        """Test that restricted documents require Specialist or Coordinator role."""
        # Get only restricted docs
        restricted_docs = [
            doc for doc in self.all_knowledge if doc.access == "restricted"
        ]
        self.assertGreater(
            len(restricted_docs), 0, "Should have at least one restricted doc"
        )

        # Roles that SHOULD have access
        authorized_roles = [
            "IT Support Specialist",
            "Patient Care Coordinator",
            "Revenue Cycle Specialist",
        ]

        for role in authorized_roles:
            accessible = self.filter.filter_by_access(restricted_docs, role)
            self.assertEqual(
                len(accessible),
                len(restricted_docs),
                f"Role '{role}' should have access to restricted docs",
            )

        # Roles that SHOULD NOT have access
        unauthorized_roles = ["General Staff", "Administrator", "Intern"]

        for role in unauthorized_roles:
            accessible = self.filter.filter_by_access(restricted_docs, role)
            self.assertEqual(
                len(accessible),
                0,
                f"Role '{role}' should NOT have access to restricted docs",
            )

    def test_filter_by_access_mixed_documents(self) -> None:
        """Test access filtering with a mix of internal and restricted docs."""
        # Use all knowledge docs (mix of internal and restricted)
        role_without_access = "General Staff"

        accessible = self.filter.filter_by_access(
            self.all_knowledge, role_without_access
        )

        # Should only get internal docs
        self.assertTrue(all(doc.access == "internal" for doc in accessible))

        # Should not get any restricted docs
        self.assertFalse(any(doc.access == "restricted" for doc in accessible))

    def test_detect_conflicts_finds_kb102_vs_kb103(self) -> None:
        """Test that conflict detection finds KB-102 (deprecated) vs KB-103 (approved)."""
        # KB-102: "Patient portal invitation process" (deprecated)
        # KB-103: "Sending and resending portal invitations" (approved)
        # Both contain "portal" and "invitation" keywords

        approved_docs = [doc for doc in self.all_knowledge if doc.id == "KB-103"]
        self.assertEqual(len(approved_docs), 1)

        conflicting_ids, warnings = self.filter.detect_conflicts(
            approved_docs, self.all_knowledge
        )

        # Should detect KB-102 as conflicting
        self.assertIn("KB-102", conflicting_ids)

        # Should have a warning about the conflict
        self.assertTrue(
            any(
                "KB-102" in warning and "KB-103" in warning and "conflicts" in warning
                for warning in warnings
            )
        )

    def test_detect_conflicts_no_conflicts_when_no_deprecated_docs(self) -> None:
        """Test that no conflicts are detected when there are no deprecated docs."""
        # Use only approved docs (no deprecated ones)
        approved_docs = [
            doc for doc in self.all_knowledge if doc.status == "approved"
        ]

        conflicting_ids, warnings = self.filter.detect_conflicts(
            approved_docs, approved_docs
        )

        # Should have no conflicts
        self.assertEqual(len(conflicting_ids), 0)
        self.assertEqual(len(warnings), 0)

    def test_detect_conflicts_no_conflicts_when_topics_differ(self) -> None:
        """Test that no conflicts are detected when approved and deprecated docs have different topics."""
        # KB-104 is about scheduling availability (approved)
        # KB-102 is about portal invitations (deprecated)
        # These should not conflict as they have different topics (no common keywords > 3 chars)

        kb104_only = [doc for doc in self.all_knowledge if doc.id == "KB-104"]

        conflicting_ids, warnings = self.filter.detect_conflicts(
            kb104_only, self.all_knowledge
        )

        # KB-102 should not conflict with KB-104 (different topics)
        self.assertNotIn("KB-102", conflicting_ids)

    def test_apply_filters_full_pipeline_tck1002(self) -> None:
        """
        Test full filtering pipeline with TCK-1002.

        TCK-1002 is about portal invitations from IT Support Specialist.
        Should detect conflict between KB-102 (deprecated) and KB-103 (approved).
        """
        # Get TCK-1002
        tck1002 = next(ticket for ticket in self.all_tickets if ticket.id == "TCK-1002")
        self.assertEqual(tck1002.requester_role, "IT Support Specialist")

        # Simulate search results in relevance order (as real search would return)
        # For invitation ticket, KB-103 (invitation) should rank highest
        kb103 = next(doc for doc in self.all_knowledge if doc.id == "KB-103")
        kb102 = next(doc for doc in self.all_knowledge if doc.id == "KB-102")
        kb101 = next(doc for doc in self.all_knowledge if doc.id == "KB-101")

        # Order by relevance: KB-103 (invitation, most relevant) first
        search_results = [kb103, kb102, kb101]

        result = self.filter.apply_filters(search_results, tck1002)

        # Should have approved docs (KB-101 and KB-103, but not deprecated KB-102)
        approved_ids = {doc.id for doc in result.approved_docs}
        self.assertIn("KB-103", approved_ids)
        self.assertIn("KB-101", approved_ids)
        self.assertNotIn("KB-102", approved_ids)

        # Should have sufficient knowledge
        self.assertTrue(result.has_sufficient_knowledge)

        # Should detect conflict between KB-102 and KB-103
        self.assertIn("KB-102", result.conflicting_doc_ids)

        # Should have warnings about deprecated doc and conflict
        warnings_text = " ".join(result.warnings)
        self.assertIn("KB-102", warnings_text)
        self.assertIn("deprecated", warnings_text.lower())
        self.assertIn("conflict", warnings_text.lower())

    def test_apply_filters_access_restriction_filtering(self) -> None:
        """Test that apply_filters correctly filters out restricted docs based on role."""
        # Get a ticket from a role without access to restricted docs
        tck1001 = next(ticket for ticket in self.all_tickets if ticket.id == "TCK-1001")
        # TCK-1001 is from "Patient Care Coordinator" - should have access to restricted

        # Include KB-105 (restricted) in search results
        search_results = [
            doc for doc in self.all_knowledge if doc.id in ["KB-101", "KB-105"]
        ]

        result = self.filter.apply_filters(search_results, tck1001)

        # Should have both docs (Coordinator has access to restricted)
        approved_ids = {doc.id for doc in result.approved_docs}
        self.assertIn("KB-101", approved_ids)
        self.assertIn("KB-105", approved_ids)

        # Now test with unauthorized role
        unauthorized_ticket = SupportTicket(
            id="TCK-TEST",
            title="Test ticket",
            description="Test description",
            requester_role="General Staff",
            created_at="2026-09-29T10:00:00Z",
        )

        result_unauthorized = self.filter.apply_filters(
            search_results, unauthorized_ticket
        )

        # Should only have KB-101 (internal), not KB-105 (restricted)
        approved_ids_unauth = {doc.id for doc in result_unauthorized.approved_docs}
        self.assertIn("KB-101", approved_ids_unauth)
        self.assertNotIn("KB-105", approved_ids_unauth)

        # Should have warning about access restrictions
        self.assertTrue(
            any("access restrictions" in warning for warning in result_unauthorized.warnings)
        )

    def test_apply_filters_draft_documents_excluded(self) -> None:
        """Test that draft documents are excluded and flagged in warnings."""
        tck1001 = next(ticket for ticket in self.all_tickets if ticket.id == "TCK-1001")

        # Include KB-106 (draft) in search results
        search_results = [
            doc for doc in self.all_knowledge if doc.id in ["KB-101", "KB-106"]
        ]

        result = self.filter.apply_filters(search_results, tck1001)

        # Should only have KB-101 (approved), not KB-106 (draft)
        approved_ids = {doc.id for doc in result.approved_docs}
        self.assertIn("KB-101", approved_ids)
        self.assertNotIn("KB-106", approved_ids)

        # Should have warning about draft document
        warnings_text = " ".join(result.warnings)
        self.assertIn("KB-106", warnings_text)
        self.assertIn("draft", warnings_text.lower())

    def test_apply_filters_preserves_document_order(self) -> None:
        """Test that apply_filters preserves the order of documents (by relevance score)."""
        tck1001 = next(ticket for ticket in self.all_tickets if ticket.id == "TCK-1001")

        # Create docs with specific order
        doc1 = KnowledgeDocument(
            id="TEST-1",
            title="First doc",
            content="Content",
            source="Test",
            owner="Test",
            last_updated="2026-01-01",
            status="approved",
            access="internal",
            score=100,
        )
        doc2 = KnowledgeDocument(
            id="TEST-2",
            title="Second doc",
            content="Content",
            source="Test",
            owner="Test",
            last_updated="2026-01-01",
            status="approved",
            access="internal",
            score=90,
        )
        doc3 = KnowledgeDocument(
            id="TEST-3",
            title="Third doc",
            content="Content",
            source="Test",
            owner="Test",
            last_updated="2026-01-01",
            status="approved",
            access="internal",
            score=80,
        )

        search_results = [doc1, doc2, doc3]

        result = self.filter.apply_filters(search_results, tck1001)

        # Order should be preserved
        self.assertEqual(result.approved_docs[0].id, "TEST-1")
        self.assertEqual(result.approved_docs[1].id, "TEST-2")
        self.assertEqual(result.approved_docs[2].id, "TEST-3")

    def test_has_sufficient_knowledge_false_when_no_approved_docs(self) -> None:
        """Test that has_sufficient_knowledge is False when no approved docs remain."""
        tck1001 = next(ticket for ticket in self.all_tickets if ticket.id == "TCK-1001")

        # Only include deprecated and draft docs
        search_results = [
            doc for doc in self.all_knowledge if doc.id in ["KB-102", "KB-106"]
        ]

        result = self.filter.apply_filters(search_results, tck1001)

        # Should have no approved docs
        self.assertEqual(len(result.approved_docs), 0)

        # Should not have sufficient knowledge
        self.assertFalse(result.has_sufficient_knowledge)

        # Should have warnings about deprecated and draft
        self.assertGreater(len(result.warnings), 0)


if __name__ == "__main__":
    unittest.main()
