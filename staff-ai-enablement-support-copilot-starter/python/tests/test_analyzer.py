from __future__ import annotations

import pytest

from support_copilot.analyzer import TicketAnalyzer, TicketAnalysis
from support_copilot.fixture_store import load_tickets
from support_copilot.types import SupportTicket


@pytest.fixture
def analyzer():
    """Create a TicketAnalyzer instance for testing."""
    return TicketAnalyzer()


@pytest.fixture
def sample_tickets():
    """Load the fixture tickets (TCK-1001, TCK-1002, TCK-1003)."""
    return load_tickets()


class TestKeywordExtraction:
    """Tests for keyword extraction functionality."""

    def test_extract_keywords_removes_stop_words(self, analyzer):
        """Test that stop words are removed from keywords."""
        ticket = SupportTicket(
            id="TEST-001",
            title="The user cannot login to the portal",
            description="The password reset is not working for the account",
            requester_role="Support",
            created_at="2026-01-01T00:00:00Z"
        )

        keywords = analyzer.extract_keywords(ticket)

        # Should contain meaningful words
        assert "user" in keywords
        assert "login" in keywords
        assert "portal" in keywords
        assert "password" in keywords
        assert "reset" in keywords
        assert "working" in keywords
        assert "account" in keywords

        # Should NOT contain stop words
        assert "the" not in keywords
        assert "to" not in keywords
        assert "is" not in keywords
        assert "not" not in keywords
        assert "for" not in keywords
        assert "cannot" not in keywords

    def test_extract_keywords_lowercase(self, analyzer):
        """Test that keywords are converted to lowercase."""
        ticket = SupportTicket(
            id="TEST-002",
            title="URGENT Portal Issue",
            description="User CANNOT Access Account",
            requester_role="Support",
            created_at="2026-01-01T00:00:00Z"
        )

        keywords = analyzer.extract_keywords(ticket)

        # All keywords should be lowercase
        assert "urgent" in keywords
        assert "portal" in keywords
        assert "issue" in keywords
        assert "user" in keywords
        assert "access" in keywords
        assert "account" in keywords

        # Should not contain uppercase versions
        assert "URGENT" not in keywords
        assert "PORTAL" not in keywords

    def test_extract_keywords_unique(self, analyzer):
        """Test that duplicate keywords are removed."""
        ticket = SupportTicket(
            id="TEST-003",
            title="portal portal portal",
            description="portal issue portal",
            requester_role="Support",
            created_at="2026-01-01T00:00:00Z"
        )

        keywords = analyzer.extract_keywords(ticket)

        # Should only contain "portal" and "issue" once
        assert keywords == {"portal", "issue"}

    def test_extract_keywords_empty_description(self, analyzer):
        """Test keyword extraction with empty description."""
        ticket = SupportTicket(
            id="TEST-004",
            title="login problem",
            description="",
            requester_role="Support",
            created_at="2026-01-01T00:00:00Z"
        )

        keywords = analyzer.extract_keywords(ticket)

        assert "login" in keywords
        assert "problem" in keywords


class TestAreaIdentification:
    """Tests for product area identification."""

    def test_identify_patient_portal_area(self, analyzer):
        """Test identification of patient-portal area."""
        ticket = SupportTicket(
            id="TEST-101",
            title="Portal login issue",
            description="User cannot reset their password",
            requester_role="Support",
            created_at="2026-01-01T00:00:00Z"
        )

        area = analyzer.identify_area(ticket)
        assert area == "patient-portal"

    def test_identify_scheduling_area(self, analyzer):
        """Test identification of scheduling area."""
        ticket = SupportTicket(
            id="TEST-102",
            title="Appointment slots missing",
            description="The calendar shows no available booking times",
            requester_role="Support",
            created_at="2026-01-01T00:00:00Z"
        )

        area = analyzer.identify_area(ticket)
        assert area == "scheduling"

    def test_identify_billing_area(self, analyzer):
        """Test identification of billing area."""
        ticket = SupportTicket(
            id="TEST-103",
            title="Invoice discrepancy",
            description="Patient balance does not match payment records",
            requester_role="Support",
            created_at="2026-01-01T00:00:00Z"
        )

        area = analyzer.identify_area(ticket)
        assert area == "billing"

    def test_identify_no_area_match(self, analyzer):
        """Test when no area matches."""
        ticket = SupportTicket(
            id="TEST-104",
            title="General question",
            description="Just wondering about system features",
            requester_role="Support",
            created_at="2026-01-01T00:00:00Z"
        )

        area = analyzer.identify_area(ticket)
        assert area is None

    def test_identify_area_priority_patient_portal_first(self, analyzer):
        """Test that patient-portal is checked first when multiple areas match."""
        # "account" keyword exists in both patient-portal and billing
        ticket = SupportTicket(
            id="TEST-105",
            title="Account access problem",
            description="Need help with account",
            requester_role="Support",
            created_at="2026-01-01T00:00:00Z"
        )

        area = analyzer.identify_area(ticket)
        # Should match patient-portal first (since it's checked first)
        assert area == "patient-portal"


class TestClarityAssessment:
    """Tests for ticket clarity assessment."""

    def test_clarity_long_descriptive_ticket(self, analyzer):
        """Test clarity score for a long, detailed ticket."""
        ticket = SupportTicket(
            id="TEST-201",
            title="Patient portal password reset error 403",
            description="When attempting to reset password using the forgot password link, "
                       "users receive a 403 Forbidden error. This happens at step 3 of the "
                       "reset process. Contact: user@example.com",
            requester_role="Support",
            created_at="2026-01-01T00:00:00Z"
        )

        score = analyzer.assess_clarity(ticket)

        # Should have high clarity:
        # 0.5 (base) + 0.2 (desc > 50) + 0.2 (has numbers + email) + 0.1 (title > 20) = 1.0
        assert abs(score - 1.0) < 0.01

    def test_clarity_short_vague_ticket(self, analyzer):
        """Test clarity score for a short, vague ticket."""
        ticket = SupportTicket(
            id="TEST-202",
            title="Problem",
            description="Something is wrong",
            requester_role="Support",
            created_at="2026-01-01T00:00:00Z"
        )

        score = analyzer.assess_clarity(ticket)

        # Should have low clarity:
        # 0.5 (base) - 0.2 (desc < 20) = 0.3
        assert score == 0.3

    def test_clarity_medium_ticket(self, analyzer):
        """Test clarity score for a medium quality ticket."""
        ticket = SupportTicket(
            id="TEST-203",
            title="Login fails",
            description="User reports they get an error when trying to sign in to the portal",
            requester_role="Support",
            created_at="2026-01-01T00:00:00Z"
        )

        score = analyzer.assess_clarity(ticket)

        # Should have medium clarity:
        # 0.5 (base) + 0.2 (desc > 50) + 0.2 (has "error") = 0.9
        assert abs(score - 0.9) < 0.01

    def test_clarity_clamped_to_zero(self, analyzer):
        """Test that clarity score is clamped to 0."""
        ticket = SupportTicket(
            id="TEST-204",
            title="???",
            description="Help",
            requester_role="Support",
            created_at="2026-01-01T00:00:00Z"
        )

        score = analyzer.assess_clarity(ticket)

        # 0.5 (base) - 0.2 (desc < 20) = 0.3
        assert score >= 0.0

    def test_clarity_clamped_to_one(self, analyzer):
        """Test that clarity score is clamped to 1."""
        ticket = SupportTicket(
            id="TEST-205",
            title="Detailed error report with ticket number 12345",
            description="User experienced error code 500 when accessing billing@example.com. "
                       "The failure occurred at 14:32 UTC on server prod-web-03. "
                       "Stack trace indicates database connection timeout.",
            requester_role="Support",
            created_at="2026-01-01T00:00:00Z"
        )

        score = analyzer.assess_clarity(ticket)

        # Should max out at 1.0
        assert score <= 1.0
        assert abs(score - 1.0) < 0.01


class TestAnalyzeMethod:
    """Tests for the complete analyze method."""

    def test_analyze_returns_ticket_analysis(self, analyzer):
        """Test that analyze returns a TicketAnalysis object."""
        ticket = SupportTicket(
            id="TEST-301",
            title="Portal password reset",
            description="User needs help resetting their portal password",
            requester_role="Support",
            created_at="2026-01-01T00:00:00Z"
        )

        analysis = analyzer.analyze(ticket)

        assert isinstance(analysis, TicketAnalysis)
        assert analysis.ticket_id == "TEST-301"
        assert analysis.affected_area == "patient-portal"
        assert "portal" in analysis.keywords
        assert "password" in analysis.keywords
        assert "reset" in analysis.keywords
        assert 0.0 <= analysis.clarity_score <= 1.0

    def test_analyze_combines_all_methods(self, analyzer):
        """Test that analyze properly combines all analysis methods."""
        ticket = SupportTicket(
            id="TEST-302",
            title="Appointment scheduling broken",
            description="The calendar page loads but shows no available slots for booking",
            requester_role="Support",
            created_at="2026-01-01T00:00:00Z"
        )

        analysis = analyzer.analyze(ticket)

        # Verify all components are present
        assert analysis.ticket_id == "TEST-302"
        assert analysis.affected_area == "scheduling"
        assert len(analysis.keywords) > 0
        assert "scheduling" in analysis.keywords or "calendar" in analysis.keywords
        assert isinstance(analysis.clarity_score, float)


class TestFixtureTickets:
    """Tests using the actual fixture tickets (TCK-1001, TCK-1002, TCK-1003)."""

    def test_tck_1001_patient_portal(self, analyzer, sample_tickets):
        """Test analysis of TCK-1001: Patient portal password reset."""
        ticket = next(t for t in sample_tickets if t.id == "TCK-1001")

        analysis = analyzer.analyze(ticket)

        assert analysis.ticket_id == "TCK-1001"
        assert analysis.affected_area == "patient-portal"
        assert "patient" in analysis.keywords
        assert "reset" in analysis.keywords
        assert "portal" in analysis.keywords
        assert "password" in analysis.keywords
        # Description is > 50 chars, has no specific entities, title > 20 chars
        # 0.5 + 0.2 + 0.1 = 0.8
        assert abs(analysis.clarity_score - 0.8) < 0.01

    def test_tck_1002_patient_portal(self, analyzer, sample_tickets):
        """Test analysis of TCK-1002: Portal invitation expired."""
        ticket = next(t for t in sample_tickets if t.id == "TCK-1002")

        analysis = analyzer.analyze(ticket)

        assert analysis.ticket_id == "TCK-1002"
        assert analysis.affected_area == "patient-portal"
        assert "portal" in analysis.keywords
        assert "invitation" in analysis.keywords
        assert "expired" in analysis.keywords
        # Description is > 50 chars, no digit entities (word "two" not counted), title > 20 chars
        # 0.5 + 0.2 + 0.1 = 0.8
        assert abs(analysis.clarity_score - 0.8) < 0.01

    def test_tck_1003_scheduling(self, analyzer, sample_tickets):
        """Test analysis of TCK-1003: Scheduling appointments blank."""
        ticket = next(t for t in sample_tickets if t.id == "TCK-1003")

        analysis = analyzer.analyze(ticket)

        assert analysis.ticket_id == "TCK-1003"
        assert analysis.affected_area == "scheduling"
        assert "available" in analysis.keywords
        assert "appointment" in analysis.keywords or "appointments" in analysis.keywords
        assert "scheduling" in analysis.keywords
        assert "blank" in analysis.keywords
        # Description is > 50 chars, has no specific entities, title > 20 chars
        # 0.5 + 0.2 + 0.1 = 0.8
        assert abs(analysis.clarity_score - 0.8) < 0.01

    def test_all_fixture_tickets_have_keywords(self, analyzer, sample_tickets):
        """Test that all fixture tickets produce keywords."""
        for ticket in sample_tickets:
            analysis = analyzer.analyze(ticket)
            assert len(analysis.keywords) > 0, f"Ticket {ticket.id} has no keywords"

    def test_all_fixture_tickets_have_area(self, analyzer, sample_tickets):
        """Test that all fixture tickets identify an area."""
        for ticket in sample_tickets:
            analysis = analyzer.analyze(ticket)
            assert analysis.affected_area is not None, f"Ticket {ticket.id} has no area"

    def test_all_fixture_tickets_have_valid_clarity(self, analyzer, sample_tickets):
        """Test that all fixture tickets have valid clarity scores."""
        for ticket in sample_tickets:
            analysis = analyzer.analyze(ticket)
            assert 0.0 <= analysis.clarity_score <= 1.0, \
                f"Ticket {ticket.id} has invalid clarity score: {analysis.clarity_score}"
