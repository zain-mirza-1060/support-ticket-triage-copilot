from __future__ import annotations

from dataclasses import dataclass

from .types import (
    Evidence,
    KnowledgeDocument,
    LanguageModel,
    SupportAction,
    SupportTicket,
)


@dataclass
class MessageContext:
    ticket: SupportTicket
    action: SupportAction
    knowledge_docs: list[KnowledgeDocument]
    decision_notes: list[str]
    owner_team: str | None  # For escalations


class ResponseBuilder:
    """Generates support messages and evidence using an LLM."""

    @staticmethod
    def build_system_prompt() -> str:
        """Return system prompt for LLM."""
        return """You are a healthcare support assistant for Talkiatry. Generate empathetic, concise guidance.
- For RESPOND: Provide clear step-by-step instructions based on knowledge articles
- For CLARIFY: Ask specific questions to understand the issue better
- For ESCALATE: Explain why escalation is needed and next steps
Keep responses under 3 sentences and professional."""

    def build_user_prompt(self, context: MessageContext) -> str:
        """Build dynamic context for LLM."""
        # Build context section with knowledge summaries and decision notes
        context_parts = []

        # Add knowledge document summaries
        if context.knowledge_docs:
            doc_summaries = [
                f"{doc.title} ({doc.id})" for doc in context.knowledge_docs
            ]
            context_parts.append(f"Knowledge: {', '.join(doc_summaries)}")

        # Add decision notes
        if context.decision_notes:
            context_parts.append(f"Notes: {'; '.join(context.decision_notes)}")

        # Add owner team for escalations
        if context.owner_team:
            context_parts.append(f"Escalate to: {context.owner_team}")

        context_line = " | ".join(context_parts) if context_parts else "No additional context"

        prompt = f"""ACTION: {context.action}
TICKET: {context.ticket.title}
DESCRIPTION: {context.ticket.description}
REQUESTER: {context.ticket.requester_role}

CONTEXT: {context_line}

Generate an appropriate message for this {context.action} action."""

        return prompt

    async def generate_message(
        self, context: MessageContext, model: LanguageModel
    ) -> str:
        """Generate a message using the language model."""
        system_prompt = self.build_system_prompt()
        user_prompt = self.build_user_prompt(context)

        response = await model.generate(system_prompt, user_prompt)
        return response.text

    def build_evidence(self, docs: list[KnowledgeDocument]) -> list[Evidence]:
        """Convert knowledge documents to evidence entries."""
        evidence_list = []

        for doc in docs:
            # Extract topic from title (simple approach: use the title itself)
            topic = doc.title
            reason = f"Approved knowledge article on {topic}"

            evidence_list.append(
                Evidence(source_id=doc.id, reason=reason)
            )

        return evidence_list
