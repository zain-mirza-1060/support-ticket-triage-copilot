from __future__ import annotations

from dataclasses import dataclass

from .types import KnowledgeDocument, SupportTicket


@dataclass
class FilteredKnowledge:
    approved_docs: list[KnowledgeDocument]  # Status = "approved", accessible
    warnings: list[str]  # Issues found (deprecated docs, conflicts, access restrictions)
    has_sufficient_knowledge: bool  # True if approved_docs is not empty
    conflicting_doc_ids: list[str]  # IDs of deprecated docs that conflict with approved ones


class KnowledgeFilter:
    """Validates and filters knowledge documents based on status, access, and conflicts."""

    def filter_by_status(
        self, docs: list[KnowledgeDocument]
    ) -> tuple[list[KnowledgeDocument], list[str]]:
        """
        Separate approved from deprecated/draft documents.

        Args:
            docs: List of knowledge documents to filter

        Returns:
            Tuple of (approved_docs, warnings)
            - approved_docs: Documents with status="approved"
            - warnings: List of warnings for deprecated/draft docs found
        """
        approved_docs: list[KnowledgeDocument] = []
        warnings: list[str] = []

        for doc in docs:
            if doc.status == "approved":
                approved_docs.append(doc)
            elif doc.status == "deprecated":
                warnings.append(
                    f"Document {doc.id} is deprecated: {doc.title}"
                )
            elif doc.status == "draft":
                warnings.append(
                    f"Document {doc.id} is a draft and not approved for use: {doc.title}"
                )

        return approved_docs, warnings

    def filter_by_access(
        self, docs: list[KnowledgeDocument], requester_role: str
    ) -> list[KnowledgeDocument]:
        """
        Filter documents based on access level and requester role.

        Access rules:
        - "internal": All roles can access
        - "restricted": Only roles containing "Specialist" or "Coordinator" can access

        Args:
            docs: List of knowledge documents to filter
            requester_role: Role of the ticket requester

        Returns:
            List of documents the requester has access to
        """
        accessible_docs: list[KnowledgeDocument] = []

        for doc in docs:
            if doc.access == "internal":
                # Everyone can access internal docs
                accessible_docs.append(doc)
            elif doc.access == "restricted":
                # Only Specialists and Coordinators can access restricted docs
                if "Specialist" in requester_role or "Coordinator" in requester_role:
                    accessible_docs.append(doc)

        return accessible_docs

    def detect_conflicts(
        self,
        approved_docs: list[KnowledgeDocument],
        all_docs: list[KnowledgeDocument],
    ) -> tuple[list[str], list[str]]:
        """
        Find deprecated documents that conflict with approved documents.

        A conflict occurs when a deprecated document has similar TOPIC-SPECIFIC keywords
        to an approved document, indicating potentially outdated information.

        We exclude common domain terms (patient, portal, scheduling, etc.) to avoid
        false positives like "portal password" vs "portal invitation".

        Args:
            approved_docs: List of approved documents
            all_docs: All documents including deprecated ones

        Returns:
            Tuple of (conflicting_doc_ids, conflict_warnings)
            - conflicting_doc_ids: IDs of deprecated docs that conflict
            - conflict_warnings: Warnings describing the conflicts
        """
        conflicting_doc_ids: list[str] = []
        conflict_warnings: list[str] = []

        # Common domain terms to exclude from conflict detection
        # These are general terms that appear across different topics
        domain_terms = {
            'patient', 'portal', 'scheduling', 'appointment',
            'account', 'support', 'workflow', 'process'
        }

        # Get deprecated docs from all_docs
        deprecated_docs = [doc for doc in all_docs if doc.status == "deprecated"]

        # Simple stemming function to handle plural forms
        def simple_stem(word: str) -> str:
            """Remove common suffixes to match singular/plural forms."""
            if word.endswith('s') and len(word) > 4:
                return word[:-1]  # invitations -> invitation
            return word

        # Check each deprecated doc against approved docs for conflicts
        for deprecated_doc in deprecated_docs:
            # Extract keywords from deprecated doc title (lowercase for comparison)
            # Exclude domain terms to focus on topic-specific words
            deprecated_keywords = set(
                simple_stem(word.lower())
                for word in deprecated_doc.title.split()
                if len(word) > 3 and word.lower() not in domain_terms
            )

            # Check if any approved doc shares significant keywords
            for approved_doc in approved_docs:
                approved_keywords = set(
                    simple_stem(word.lower())
                    for word in approved_doc.title.split()
                    if len(word) > 3 and word.lower() not in domain_terms
                )

                # Calculate overlap in topic-specific keywords
                common_keywords = deprecated_keywords & approved_keywords

                # Conflict criteria: Need at least 1 topic-specific keyword in common
                # AND high overlap ratio (>40%)
                # Example: "invitation" matches between KB-102 and KB-103
                # Non-example: "password" vs "invitation" (different topics)
                min_keywords = min(len(deprecated_keywords), len(approved_keywords))
                overlap_ratio = len(common_keywords) / min_keywords if min_keywords > 0 else 0

                is_conflict = len(common_keywords) >= 1 and overlap_ratio > 0.4

                if is_conflict:
                    conflicting_doc_ids.append(deprecated_doc.id)
                    conflict_warnings.append(
                        f"Deprecated document {deprecated_doc.id} conflicts with "
                        f"approved document {approved_doc.id}: both reference "
                        f"{', '.join(sorted(common_keywords))}"
                    )
                    # Only flag each deprecated doc once
                    break

        return conflicting_doc_ids, conflict_warnings

    def apply_filters(
        self, docs: list[KnowledgeDocument], ticket: SupportTicket
    ) -> FilteredKnowledge:
        """
        Apply all filters in sequence to produce filtered knowledge.

        Filtering sequence:
        1. Filter by status (approved only)
        2. Filter by access (based on requester_role)
        3. Detect conflicts between deprecated and approved docs

        Args:
            docs: List of all knowledge documents
            ticket: Support ticket containing requester information

        Returns:
            FilteredKnowledge containing approved docs, warnings, and conflict info
        """
        all_warnings: list[str] = []

        # Step 1: Filter by status
        approved_docs, status_warnings = self.filter_by_status(docs)
        all_warnings.extend(status_warnings)

        # Step 2: Filter by access
        accessible_docs = self.filter_by_access(approved_docs, ticket.requester_role)

        # Track if any approved docs were filtered out due to access restrictions
        filtered_count = len(approved_docs) - len(accessible_docs)
        if filtered_count > 0:
            all_warnings.append(
                f"{filtered_count} approved document(s) filtered due to access restrictions"
            )

        # Step 3: Detect conflicts
        # Only flag conflicts that involve the top-ranked document (most relevant)
        # This prevents false escalations when irrelevant deprecated docs are in results
        conflicting_doc_ids, conflict_warnings = self.detect_conflicts(
            accessible_docs, docs
        )

        # Filter conflicts: only keep if they involve the TOP-RANKED document (#1)
        # This prevents false escalations when lower-ranked docs have unrelated conflicts
        # Example: TCK-1001 (password) shouldn't escalate because KB-103 (invitation) has a conflict
        if accessible_docs and conflicting_doc_ids:
            top_doc = accessible_docs[0]  # Highest-ranked approved document

            relevant_conflicts = []
            for conflict_id in conflicting_doc_ids:
                deprecated_doc = next((d for d in docs if d.id == conflict_id), None)
                if deprecated_doc:
                    # Check if this deprecated doc conflicts with the #1 doc
                    domain_terms = {'patient', 'portal', 'scheduling', 'appointment', 'account', 'support', 'workflow', 'process'}
                    dep_keywords = set(w.lower() for w in deprecated_doc.title.split() if len(w) > 3 and w.lower() not in domain_terms)

                    # Stem for matching
                    def stem(word):
                        return word[:-1] if word.endswith('s') and len(word) > 4 else word

                    dep_keywords_stemmed = set(stem(w) for w in dep_keywords)

                    # Extract keywords from top doc
                    top_keywords = set(w.lower() for w in top_doc.title.split() if len(w) > 3 and w.lower() not in domain_terms)
                    top_keywords_stemmed = set(stem(w) for w in top_keywords)

                    # If they share topic keywords, this conflict matters
                    if top_keywords_stemmed & dep_keywords_stemmed:
                        relevant_conflicts.append(conflict_id)

            # Only use relevant conflicts
            conflicting_doc_ids = relevant_conflicts
            # Update warnings to only include relevant conflicts
            conflict_warnings = [w for w in conflict_warnings if any(cid in w for cid in relevant_conflicts)]

        all_warnings.extend(conflict_warnings)

        return FilteredKnowledge(
            approved_docs=accessible_docs,
            warnings=all_warnings,
            has_sufficient_knowledge=len(accessible_docs) > 0,
            conflicting_doc_ids=conflicting_doc_ids,
        )
