from __future__ import annotations

import re
from dataclasses import dataclass

from .types import SupportTicket

# Common stop words to remove from keyword extraction
STOP_WORDS = {
    "the", "a", "an", "is", "are", "was", "were", "in", "on", "at", "to", "for",
    "of", "with", "by", "from", "and", "or", "but", "not", "can", "cannot",
    "have", "has", "had", "do", "does", "did"
}

# Keywords that identify specific product areas
AREA_KEYWORDS = {
    "patient-portal": {
        "portal", "password", "reset", "login", "invitation", "expired",
        "sign", "signin", "access", "account"
    },
    "scheduling": {
        "appointment", "availability", "schedule", "slot", "booking",
        "calendar", "available", "blank", "scheduling"
    },
    "billing": {
        "balance", "payment", "invoice", "bill", "charge", "account",
        "revenue", "billing"
    }
}


@dataclass
class TicketAnalysis:
    ticket_id: str
    affected_area: str | None  # "patient-portal" | "scheduling" | "billing" | None
    keywords: set[str]  # Extracted keywords (no stop words)
    clarity_score: float  # 0-1 estimate of ticket clarity


class TicketAnalyzer:
    """Analyzes support tickets to extract structured information."""

    def extract_keywords(self, ticket: SupportTicket) -> set[str]:
        """
        Extract keywords from ticket title and description.

        - Combines title and description
        - Removes stop words
        - Converts to lowercase
        - Returns unique keywords
        """
        # Combine title and description
        text = f"{ticket.title} {ticket.description}"

        # Extract words (alphanumeric sequences)
        words = re.findall(r'\b[a-z]+\b', text.lower())

        # Filter out stop words and return unique keywords
        keywords = {word for word in words if word not in STOP_WORDS}

        return keywords

    def identify_area(self, ticket: SupportTicket) -> str | None:
        """
        Identify the affected product area based on keyword matching.

        Returns the first matching area or None if no match found.
        Areas checked in order: patient-portal, scheduling, billing
        """
        # Extract keywords from the ticket
        ticket_keywords = self.extract_keywords(ticket)

        # Check each area in order
        for area in ["patient-portal", "scheduling", "billing"]:
            area_keys = AREA_KEYWORDS[area]
            # If any area keyword matches ticket keywords, return that area
            if ticket_keywords & area_keys:  # Set intersection
                return area

        return None

    def assess_clarity(self, ticket: SupportTicket) -> float:
        """
        Assess ticket clarity on a 0-1 scale.

        Scoring:
        - Start with 0.5
        - +0.2 if description > 50 characters
        - +0.2 if contains specific entities (numbers, emails, error messages)
        - +0.1 if title is descriptive (> 20 chars)
        - -0.2 if description is very vague (< 20 chars)
        - Clamped to [0, 1]
        """
        score = 0.5

        # Check description length
        desc_len = len(ticket.description)
        if desc_len > 50:
            score += 0.2
        elif desc_len < 20:
            score -= 0.2

        # Check for specific entities (numbers, emails, error-like patterns)
        text = f"{ticket.title} {ticket.description}"
        has_number = bool(re.search(r'\d', text))
        has_email = bool(re.search(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}', text))
        has_error = bool(re.search(r'error|exception|failed|failure', text.lower()))

        if has_number or has_email or has_error:
            score += 0.2

        # Check title descriptiveness
        if len(ticket.title) > 20:
            score += 0.1

        # Clamp to [0, 1]
        return max(0.0, min(1.0, score))

    def analyze(self, ticket: SupportTicket) -> TicketAnalysis:
        """
        Perform complete analysis on a support ticket.

        Combines keyword extraction, area identification, and clarity assessment
        into a single TicketAnalysis object.
        """
        return TicketAnalysis(
            ticket_id=ticket.id,
            affected_area=self.identify_area(ticket),
            keywords=self.extract_keywords(ticket),
            clarity_score=self.assess_clarity(ticket)
        )
