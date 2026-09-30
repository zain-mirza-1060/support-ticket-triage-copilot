from __future__ import annotations

import pytest

from support_copilot.analyzer import TicketAnalysis, TicketAnalyzer
from support_copilot.decision_engine import DecisionContext, DecisionEngine
from support_copilot.fixture_store import load_incidents, load_knowledge, load_tickets
from support_copilot.knowledge_filter import FilteredKnowledge, KnowledgeFilter
from support_copilot.types import (
    Incident,
    KnowledgeDocument,
    ServiceOwner,
    SupportTicket,
)


@pytest.fixture
def decision_engine():
    """Create a DecisionEngine instance for testing."""
    return DecisionEngine()


@pytest.fixture
def analyzer():
    """Create a TicketAnalyzer instance for testing."""
    return TicketAnalyzer()


@pytest.fixture
def knowledge_filter():
    """Create a KnowledgeFilter instance for testing."""
    return KnowledgeFilter()


@pytest.fixture
def sample_tickets():
    """Load the fixture tickets (TCK-1001, TCK-1002, TCK-1003)."""
    return load_tickets()


@pytest.fixture
def sample_knowledge():
    """Load the fixture knowledge documents."""
    return load_knowledge()


@pytest.fixture
def sample_incidents():
    """Load the fixture incidents."""
    return load_incidents()


@pytest.fixture
def portal_owner():
    """Service owner for patient-portal area."""
    return ServiceOwner(
        area="patient-portal",
        team="Portal Platform",
        escalation_channel="#portal-support",
    )


@pytest.fixture
def scheduling_owner():
    """Service owner for scheduling area."""
    return ServiceOwner(
        area="scheduling",
        team="Care Access Engineering",
        escalation_channel="#scheduling-support",
    )


class TestShouldEscalate:
    """Tests for should_escalate method."""

    def test_escalate_on_active_incident(self, decision_engine):
        """Test escalation when active incident exists in the same area."""
        ticket = SupportTicket(
            id="TEST-001",
            title="Scheduling issue",
            description="Appointments not showing",
            requester_role="Support",
            created_at="2026-09-21T16:00:00Z",
        )

        analysis = TicketAnalysis(
            ticket_id="TEST-001",
            affected_area="scheduling",
            keywords={"scheduling", "appointments"},
            clarity_score=0.8,
        )

        filtered_knowledge = FilteredKnowledge(
            approved_docs=[],
            warnings=[],
            has_sufficient_knowledge=False,
            conflicting_doc_ids=[],
        )

        active_incidents = [
            Incident(
                id="INC-2041",
                area="scheduling",
                status="investigating",
                summary="Appointment availability issues",
                updated_at="2026-09-21T16:35:00Z",
            )
        ]

        context = DecisionContext(
            ticket=ticket,
            analysis=analysis,
            filtered_knowledge=filtered_knowledge,
            active_incidents=active_incidents,
            service_owner=None,
        )

        should_escalate, reasons = decision_engine.should_escalate(context)

        assert should_escalate is True
        assert len(reasons) > 0
        assert any("INC-2041" in reason for reason in reasons)
        assert any("scheduling" in reason for reason in reasons)

    def test_escalate_on_knowledge_conflict(self, decision_engine):
        """Test escalation when knowledge conflicts are detected."""
        ticket = SupportTicket(
            id="TEST-002",
            title="Portal invitation expired",
            description="Need to resend invitation",
            requester_role="Support",
            created_at="2026-09-19T18:00:00Z",
        )

        analysis = TicketAnalysis(
            ticket_id="TEST-002",
            affected_area="patient-portal",
            keywords={"portal", "invitation", "expired"},
            clarity_score=0.8,
        )

        # Simulating knowledge conflict scenario
        filtered_knowledge = FilteredKnowledge(
            approved_docs=[],
            warnings=["Deprecated document KB-102 conflicts with approved document KB-103"],
            has_sufficient_knowledge=False,
            conflicting_doc_ids=["KB-102"],
        )

        context = DecisionContext(
            ticket=ticket,
            analysis=analysis,
            filtered_knowledge=filtered_knowledge,
            active_incidents=[],
            service_owner=None,
        )

        should_escalate, reasons = decision_engine.should_escalate(context)

        assert should_escalate is True
        assert len(reasons) > 0
        assert any("conflict" in reason.lower() for reason in reasons)

    def test_escalate_on_no_knowledge_with_area(self, decision_engine):
        """Test escalation when no knowledge found but area is identified."""
        ticket = SupportTicket(
            id="TEST-003",
            title="Billing question",
            description="Need help with account balance",
            requester_role="Support",
            created_at="2026-09-20T10:00:00Z",
        )

        analysis = TicketAnalysis(
            ticket_id="TEST-003",
            affected_area="billing",
            keywords={"billing", "account", "balance"},
            clarity_score=0.8,
        )

        filtered_knowledge = FilteredKnowledge(
            approved_docs=[],
            warnings=[],
            has_sufficient_knowledge=False,
            conflicting_doc_ids=[],
        )

        context = DecisionContext(
            ticket=ticket,
            analysis=analysis,
            filtered_knowledge=filtered_knowledge,
            active_incidents=[],
            service_owner=None,
        )

        should_escalate, reasons = decision_engine.should_escalate(context)

        assert should_escalate is True
        assert len(reasons) > 0
        assert any("billing" in reason for reason in reasons)
        assert any("service owner" in reason.lower() for reason in reasons)

    def test_escalate_on_restricted_access(self, decision_engine):
        """Test escalation when restricted access warnings exist."""
        ticket = SupportTicket(
            id="TEST-004",
            title="Balance adjustment",
            description="Patient needs balance adjusted",
            requester_role="Support",
            created_at="2026-09-20T11:00:00Z",
        )

        analysis = TicketAnalysis(
            ticket_id="TEST-004",
            affected_area="billing",
            keywords={"balance", "adjustment"},
            clarity_score=0.8,
        )

        filtered_knowledge = FilteredKnowledge(
            approved_docs=[],
            warnings=["1 approved document(s) filtered due to access restrictions"],
            has_sufficient_knowledge=False,
            conflicting_doc_ids=[],
        )

        context = DecisionContext(
            ticket=ticket,
            analysis=analysis,
            filtered_knowledge=filtered_knowledge,
            active_incidents=[],
            service_owner=None,
        )

        should_escalate, reasons = decision_engine.should_escalate(context)

        assert should_escalate is True
        assert len(reasons) > 0
        assert any("access restrictions" in reason.lower() for reason in reasons)

    def test_no_escalation_when_conditions_not_met(self, decision_engine):
        """Test no escalation when none of the conditions are met."""
        ticket = SupportTicket(
            id="TEST-005",
            title="Portal password reset",
            description="User needs password reset help",
            requester_role="Support",
            created_at="2026-09-20T12:00:00Z",
        )

        analysis = TicketAnalysis(
            ticket_id="TEST-005",
            affected_area="patient-portal",
            keywords={"portal", "password", "reset"},
            clarity_score=0.8,
        )

        approved_doc = KnowledgeDocument(
            id="KB-101",
            title="Password reset guide",
            content="How to reset passwords",
            source="KB",
            owner="Portal",
            last_updated="2026-08-12",
            status="approved",
            access="internal",
        )

        filtered_knowledge = FilteredKnowledge(
            approved_docs=[approved_doc],
            warnings=[],
            has_sufficient_knowledge=True,
            conflicting_doc_ids=[],
        )

        context = DecisionContext(
            ticket=ticket,
            analysis=analysis,
            filtered_knowledge=filtered_knowledge,
            active_incidents=[],
            service_owner=None,
        )

        should_escalate, reasons = decision_engine.should_escalate(context)

        assert should_escalate is False
        assert len(reasons) == 0


class TestShouldClarify:
    """Tests for should_clarify method."""

    def test_clarify_when_no_area_and_no_knowledge(self, decision_engine):
        """Test clarification needed when area cannot be identified and no knowledge found."""
        ticket = SupportTicket(
            id="TEST-101",
            title="General question",
            description="Need some help",
            requester_role="Support",
            created_at="2026-09-20T13:00:00Z",
        )

        analysis = TicketAnalysis(
            ticket_id="TEST-101",
            affected_area=None,  # No area identified
            keywords={"general", "question", "help"},
            clarity_score=0.6,
        )

        filtered_knowledge = FilteredKnowledge(
            approved_docs=[],
            warnings=[],
            has_sufficient_knowledge=False,
            conflicting_doc_ids=[],
        )

        context = DecisionContext(
            ticket=ticket,
            analysis=analysis,
            filtered_knowledge=filtered_knowledge,
            active_incidents=[],
            service_owner=None,
        )

        should_clarify, reasons = decision_engine.should_clarify(context)

        assert should_clarify is True
        assert len(reasons) > 0
        assert any("cannot identify" in reason.lower() for reason in reasons)

    def test_clarify_when_low_clarity_score(self, decision_engine):
        """Test clarification needed when clarity score is below threshold."""
        ticket = SupportTicket(
            id="TEST-102",
            title="Problem",
            description="Something wrong",
            requester_role="Support",
            created_at="2026-09-20T14:00:00Z",
        )

        analysis = TicketAnalysis(
            ticket_id="TEST-102",
            affected_area="patient-portal",
            keywords={"problem"},
            clarity_score=0.3,  # Below 0.5 threshold
        )

        filtered_knowledge = FilteredKnowledge(
            approved_docs=[],
            warnings=[],
            has_sufficient_knowledge=False,
            conflicting_doc_ids=[],
        )

        context = DecisionContext(
            ticket=ticket,
            analysis=analysis,
            filtered_knowledge=filtered_knowledge,
            active_incidents=[],
            service_owner=None,
        )

        should_clarify, reasons = decision_engine.should_clarify(context)

        assert should_clarify is True
        assert len(reasons) > 0
        assert any("0.3" in reason for reason in reasons)
        assert any("below threshold" in reason.lower() for reason in reasons)

    def test_no_clarification_when_conditions_not_met(self, decision_engine):
        """Test no clarification needed when conditions are not met."""
        ticket = SupportTicket(
            id="TEST-103",
            title="Portal password reset question",
            description="User received reset email but unsure what to do next",
            requester_role="Support",
            created_at="2026-09-20T15:00:00Z",
        )

        analysis = TicketAnalysis(
            ticket_id="TEST-103",
            affected_area="patient-portal",
            keywords={"portal", "password", "reset"},
            clarity_score=0.8,  # Above threshold
        )

        filtered_knowledge = FilteredKnowledge(
            approved_docs=[],
            warnings=[],
            has_sufficient_knowledge=False,
            conflicting_doc_ids=[],
        )

        context = DecisionContext(
            ticket=ticket,
            analysis=analysis,
            filtered_knowledge=filtered_knowledge,
            active_incidents=[],
            service_owner=None,
        )

        should_clarify, reasons = decision_engine.should_clarify(context)

        assert should_clarify is False
        assert len(reasons) == 0


class TestShouldRespond:
    """Tests for should_respond method."""

    def test_respond_when_all_conditions_met(self, decision_engine):
        """Test response possible when all conditions are met."""
        ticket = SupportTicket(
            id="TEST-201",
            title="Portal password reset",
            description="User needs help with password reset",
            requester_role="Support",
            created_at="2026-09-20T16:00:00Z",
        )

        analysis = TicketAnalysis(
            ticket_id="TEST-201",
            affected_area="patient-portal",
            keywords={"portal", "password", "reset"},
            clarity_score=0.8,
        )

        approved_doc = KnowledgeDocument(
            id="KB-101",
            title="Password reset guide",
            content="How to reset passwords",
            source="KB",
            owner="Portal",
            last_updated="2026-08-12",
            status="approved",
            access="internal",
        )

        filtered_knowledge = FilteredKnowledge(
            approved_docs=[approved_doc],
            warnings=[],
            has_sufficient_knowledge=True,
            conflicting_doc_ids=[],
        )

        context = DecisionContext(
            ticket=ticket,
            analysis=analysis,
            filtered_knowledge=filtered_knowledge,
            active_incidents=[],
            service_owner=None,
        )

        should_respond, reasons = decision_engine.should_respond(context)

        assert should_respond is True
        assert len(reasons) > 0
        assert any("approved knowledge" in reason.lower() for reason in reasons)
        assert any("0.8" in reason for reason in reasons)

    def test_no_respond_when_no_knowledge(self, decision_engine):
        """Test no response when no approved knowledge available."""
        ticket = SupportTicket(
            id="TEST-202",
            title="Portal question",
            description="Need help with portal",
            requester_role="Support",
            created_at="2026-09-20T17:00:00Z",
        )

        analysis = TicketAnalysis(
            ticket_id="TEST-202",
            affected_area="patient-portal",
            keywords={"portal", "question"},
            clarity_score=0.8,
        )

        filtered_knowledge = FilteredKnowledge(
            approved_docs=[],
            warnings=[],
            has_sufficient_knowledge=False,
            conflicting_doc_ids=[],
        )

        context = DecisionContext(
            ticket=ticket,
            analysis=analysis,
            filtered_knowledge=filtered_knowledge,
            active_incidents=[],
            service_owner=None,
        )

        should_respond, reasons = decision_engine.should_respond(context)

        assert should_respond is False
        assert len(reasons) > 0
        assert any("no approved knowledge" in reason.lower() for reason in reasons)

    def test_no_respond_when_active_incident(self, decision_engine):
        """Test no response when active incident exists."""
        ticket = SupportTicket(
            id="TEST-203",
            title="Scheduling issue",
            description="Cannot see appointments",
            requester_role="Support",
            created_at="2026-09-21T16:00:00Z",
        )

        analysis = TicketAnalysis(
            ticket_id="TEST-203",
            affected_area="scheduling",
            keywords={"scheduling", "appointments"},
            clarity_score=0.8,
        )

        approved_doc = KnowledgeDocument(
            id="KB-104",
            title="Scheduling troubleshooting",
            content="How to troubleshoot scheduling",
            source="KB",
            owner="Scheduling",
            last_updated="2026-06-30",
            status="approved",
            access="internal",
        )

        filtered_knowledge = FilteredKnowledge(
            approved_docs=[approved_doc],
            warnings=[],
            has_sufficient_knowledge=True,
            conflicting_doc_ids=[],
        )

        active_incidents = [
            Incident(
                id="INC-2041",
                area="scheduling",
                status="investigating",
                summary="Appointment availability issues",
                updated_at="2026-09-21T16:35:00Z",
            )
        ]

        context = DecisionContext(
            ticket=ticket,
            analysis=analysis,
            filtered_knowledge=filtered_knowledge,
            active_incidents=active_incidents,
            service_owner=None,
        )

        should_respond, reasons = decision_engine.should_respond(context)

        assert should_respond is False
        assert len(reasons) > 0
        assert any("INC-2041" in reason for reason in reasons)

    def test_no_respond_when_knowledge_conflict(self, decision_engine):
        """Test no response when knowledge conflicts exist."""
        ticket = SupportTicket(
            id="TEST-204",
            title="Portal invitation",
            description="Need help with invitation",
            requester_role="Support",
            created_at="2026-09-19T18:00:00Z",
        )

        analysis = TicketAnalysis(
            ticket_id="TEST-204",
            affected_area="patient-portal",
            keywords={"portal", "invitation"},
            clarity_score=0.8,
        )

        approved_doc = KnowledgeDocument(
            id="KB-103",
            title="Portal invitations",
            content="How to send invitations",
            source="KB",
            owner="Portal",
            last_updated="2026-07-15",
            status="approved",
            access="internal",
        )

        filtered_knowledge = FilteredKnowledge(
            approved_docs=[approved_doc],
            warnings=["Deprecated document KB-102 conflicts with approved document KB-103"],
            has_sufficient_knowledge=True,
            conflicting_doc_ids=["KB-102"],
        )

        context = DecisionContext(
            ticket=ticket,
            analysis=analysis,
            filtered_knowledge=filtered_knowledge,
            active_incidents=[],
            service_owner=None,
        )

        should_respond, reasons = decision_engine.should_respond(context)

        assert should_respond is False
        assert len(reasons) > 0
        assert any("conflict" in reason.lower() for reason in reasons)

    def test_no_respond_when_low_clarity(self, decision_engine):
        """Test no response when clarity score is too low."""
        ticket = SupportTicket(
            id="TEST-205",
            title="Help",
            description="Problem",
            requester_role="Support",
            created_at="2026-09-20T18:00:00Z",
        )

        analysis = TicketAnalysis(
            ticket_id="TEST-205",
            affected_area="patient-portal",
            keywords={"help", "problem"},
            clarity_score=0.3,  # Below threshold
        )

        approved_doc = KnowledgeDocument(
            id="KB-101",
            title="General help",
            content="General guidance",
            source="KB",
            owner="Portal",
            last_updated="2026-08-12",
            status="approved",
            access="internal",
        )

        filtered_knowledge = FilteredKnowledge(
            approved_docs=[approved_doc],
            warnings=[],
            has_sufficient_knowledge=True,
            conflicting_doc_ids=[],
        )

        context = DecisionContext(
            ticket=ticket,
            analysis=analysis,
            filtered_knowledge=filtered_knowledge,
            active_incidents=[],
            service_owner=None,
        )

        should_respond, reasons = decision_engine.should_respond(context)

        assert should_respond is False
        assert len(reasons) > 0
        assert any("0.3" in reason for reason in reasons)


class TestMakeDecision:
    """Tests for make_decision method."""

    def test_decision_priority_escalate_over_clarify(self, decision_engine):
        """Test that escalation takes priority over clarification."""
        ticket = SupportTicket(
            id="TEST-301",
            title="Help",
            description="Issue",
            requester_role="Support",
            created_at="2026-09-21T16:00:00Z",
        )

        # Low clarity (would trigger clarify) but also active incident (should escalate)
        analysis = TicketAnalysis(
            ticket_id="TEST-301",
            affected_area="scheduling",
            keywords={"help", "issue"},
            clarity_score=0.3,  # Low clarity
        )

        filtered_knowledge = FilteredKnowledge(
            approved_docs=[],
            warnings=[],
            has_sufficient_knowledge=False,
            conflicting_doc_ids=[],
        )

        active_incidents = [
            Incident(
                id="INC-2041",
                area="scheduling",
                status="investigating",
                summary="Appointment availability issues",
                updated_at="2026-09-21T16:35:00Z",
            )
        ]

        context = DecisionContext(
            ticket=ticket,
            analysis=analysis,
            filtered_knowledge=filtered_knowledge,
            active_incidents=active_incidents,
            service_owner=None,
        )

        action, notes = decision_engine.make_decision(context)

        # Should escalate, not clarify (escalate has higher priority)
        assert action == "escalate"
        assert any("INC-2041" in note for note in notes)

    def test_decision_priority_clarify_over_respond(self, decision_engine):
        """Test that clarification takes priority over response."""
        ticket = SupportTicket(
            id="TEST-302",
            title="Portal",
            description="Help",
            requester_role="Support",
            created_at="2026-09-20T19:00:00Z",
        )

        # Has knowledge (could respond) but low clarity (should clarify)
        analysis = TicketAnalysis(
            ticket_id="TEST-302",
            affected_area="patient-portal",
            keywords={"portal", "help"},
            clarity_score=0.3,  # Low clarity
        )

        approved_doc = KnowledgeDocument(
            id="KB-101",
            title="Portal help",
            content="Help content",
            source="KB",
            owner="Portal",
            last_updated="2026-08-12",
            status="approved",
            access="internal",
        )

        filtered_knowledge = FilteredKnowledge(
            approved_docs=[approved_doc],
            warnings=[],
            has_sufficient_knowledge=True,
            conflicting_doc_ids=[],
        )

        context = DecisionContext(
            ticket=ticket,
            analysis=analysis,
            filtered_knowledge=filtered_knowledge,
            active_incidents=[],
            service_owner=None,
        )

        action, notes = decision_engine.make_decision(context)

        # Should clarify, not respond (clarify has higher priority)
        assert action == "clarify"
        assert any("0.3" in note for note in notes)

    def test_decision_respond_when_all_clear(self, decision_engine):
        """Test response action when all conditions are favorable."""
        ticket = SupportTicket(
            id="TEST-303",
            title="Portal password reset help",
            description="User needs help resetting their portal password",
            requester_role="Support",
            created_at="2026-09-20T20:00:00Z",
        )

        analysis = TicketAnalysis(
            ticket_id="TEST-303",
            affected_area="patient-portal",
            keywords={"portal", "password", "reset"},
            clarity_score=0.8,
        )

        approved_doc = KnowledgeDocument(
            id="KB-101",
            title="Password reset guide",
            content="How to reset passwords",
            source="KB",
            owner="Portal",
            last_updated="2026-08-12",
            status="approved",
            access="internal",
        )

        filtered_knowledge = FilteredKnowledge(
            approved_docs=[approved_doc],
            warnings=[],
            has_sufficient_knowledge=True,
            conflicting_doc_ids=[],
        )

        context = DecisionContext(
            ticket=ticket,
            analysis=analysis,
            filtered_knowledge=filtered_knowledge,
            active_incidents=[],
            service_owner=None,
        )

        action, notes = decision_engine.make_decision(context)

        assert action == "respond"
        assert len(notes) > 0
        assert any("approved knowledge" in note.lower() for note in notes)

    def test_decision_fallback_to_escalate(self, decision_engine):
        """Test fallback to escalation when no clear decision can be made."""
        ticket = SupportTicket(
            id="TEST-304",
            title="Portal question with sufficient clarity",
            description="I have a question about the portal that is clear enough",
            requester_role="Support",
            created_at="2026-09-20T21:00:00Z",
        )

        analysis = TicketAnalysis(
            ticket_id="TEST-304",
            affected_area="patient-portal",
            keywords={"portal", "question"},
            clarity_score=0.8,  # High clarity
        )

        # No knowledge, but has area and high clarity
        filtered_knowledge = FilteredKnowledge(
            approved_docs=[],
            warnings=[],
            has_sufficient_knowledge=False,
            conflicting_doc_ids=[],
        )

        context = DecisionContext(
            ticket=ticket,
            analysis=analysis,
            filtered_knowledge=filtered_knowledge,
            active_incidents=[],
            service_owner=None,
        )

        action, notes = decision_engine.make_decision(context)

        # Should escalate due to no knowledge with identified area
        assert action == "escalate"
        assert len(notes) > 0


class TestFixtureTickets:
    """Tests using the actual fixture tickets (TCK-1001, TCK-1002, TCK-1003)."""

    def test_tck_1001_should_respond(
        self,
        decision_engine,
        analyzer,
        knowledge_filter,
        sample_tickets,
        sample_knowledge,
        sample_incidents,
    ):
        """Test TCK-1001 (Password reset) - Should RESPOND."""
        # Get TCK-1001
        ticket = next(t for t in sample_tickets if t.id == "TCK-1001")

        # Analyze ticket
        analysis = analyzer.analyze(ticket)

        # Simulate semantic search returning only password-related knowledge
        # In a real system, search would return KB-101 (password reset) but not KB-102 (invitations)
        password_knowledge = [doc for doc in sample_knowledge if doc.id == "KB-101"]

        # Filter the password-specific knowledge
        filtered_knowledge = knowledge_filter.apply_filters(password_knowledge, ticket)

        # Get active incidents (only investigating incidents are active)
        active_incidents = [
            inc for inc in sample_incidents if inc.status == "investigating"
        ]

        # Create context
        context = DecisionContext(
            ticket=ticket,
            analysis=analysis,
            filtered_knowledge=filtered_knowledge,
            active_incidents=active_incidents,
            service_owner=None,
        )

        # Make decision
        action, notes = decision_engine.make_decision(context)

        # TCK-1001 should RESPOND
        # - Has KB-101 (approved knowledge for password reset)
        # - No active incidents in patient-portal area
        # - No conflicts (KB-102 not in search results)
        # - Good clarity score (0.8)
        assert action == "respond"
        assert len(notes) > 0

    def test_tck_1002_should_escalate(
        self,
        decision_engine,
        analyzer,
        knowledge_filter,
        sample_tickets,
        sample_knowledge,
        sample_incidents,
    ):
        """Test TCK-1002 (Portal invitation expired) - Should ESCALATE."""
        # Get TCK-1002
        ticket = next(t for t in sample_tickets if t.id == "TCK-1002")

        # Analyze ticket
        analysis = analyzer.analyze(ticket)

        # Simulate semantic search returning invitation-related knowledge
        # This would include both KB-102 (deprecated) and KB-103 (approved)
        invitation_knowledge = [
            doc for doc in sample_knowledge if doc.id in ["KB-102", "KB-103"]
        ]

        # Filter knowledge - this will detect the conflict
        filtered_knowledge = knowledge_filter.apply_filters(invitation_knowledge, ticket)

        # Get active incidents
        active_incidents = [
            inc for inc in sample_incidents if inc.status == "investigating"
        ]

        # Create context
        context = DecisionContext(
            ticket=ticket,
            analysis=analysis,
            filtered_knowledge=filtered_knowledge,
            active_incidents=active_incidents,
            service_owner=None,
        )

        # Make decision
        action, notes = decision_engine.make_decision(context)

        # TCK-1002 should ESCALATE
        # - Has knowledge conflict (KB-102 deprecated vs KB-103 approved)
        # - FilteredKnowledge.warnings contains conflict info
        assert action == "escalate"
        assert len(notes) > 0
        assert any("conflict" in note.lower() for note in notes)

    def test_tck_1003_should_escalate(
        self,
        decision_engine,
        analyzer,
        knowledge_filter,
        sample_tickets,
        sample_knowledge,
        sample_incidents,
    ):
        """Test TCK-1003 (Scheduling blank) - Should ESCALATE."""
        # Get TCK-1003
        ticket = next(t for t in sample_tickets if t.id == "TCK-1003")

        # Analyze ticket
        analysis = analyzer.analyze(ticket)

        # Simulate semantic search returning scheduling-related knowledge
        scheduling_knowledge = [doc for doc in sample_knowledge if doc.id == "KB-104"]

        # Filter knowledge
        filtered_knowledge = knowledge_filter.apply_filters(scheduling_knowledge, ticket)

        # Get active incidents
        active_incidents = [
            inc for inc in sample_incidents if inc.status == "investigating"
        ]

        # Create context
        context = DecisionContext(
            ticket=ticket,
            analysis=analysis,
            filtered_knowledge=filtered_knowledge,
            active_incidents=active_incidents,
            service_owner=None,
        )

        # Make decision
        action, notes = decision_engine.make_decision(context)

        # TCK-1003 should ESCALATE
        # - Active incident INC-2041 in "scheduling" area
        # - Incident correlation detected
        assert action == "escalate"
        assert len(notes) > 0
        assert any("INC-2041" in note for note in notes)
        assert any("scheduling" in note.lower() for note in notes)
