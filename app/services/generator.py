"""
Response Generator service.
Uses RAG + Claude to generate RFP responses.
"""
import anthropic
from typing import Optional
from datetime import datetime

from app.services.vectorstore import vectorstore
from app.models.schemas import (
    RFPQuestion,
    GeneratedResponse,
    RFPResponses,
    QuestionType
)
from app.config import settings


class ResponseGenerator:
    """Generate RFP responses using RAG and Claude."""

    def __init__(self):
        self.client = anthropic.Anthropic(api_key=settings.anthropic_api_key)

    def generate_response(
        self,
        question: RFPQuestion,
        company_context: Optional[str] = None
    ) -> GeneratedResponse:
        """Generate a response for a single RFP question."""
        # Search for relevant context
        search_results = vectorstore.search(
            query=question.text,
            n_results=5
        )

        # Build context from search results
        context_parts = []
        sources = []

        for result in search_results:
            context_parts.append(result["text"])
            source = result["metadata"].get("filename", "Unknown")
            if source not in sources:
                sources.append(source)

        context = "\n\n---\n\n".join(context_parts)

        # Build the prompt based on question type
        system_prompt = self._get_system_prompt(question.question_type)

        user_prompt = f"""Generate a professional response to this RFP question.

QUESTION:
{question.text}

RELEVANT CONTEXT FROM OUR KNOWLEDGE BASE:
{context if context else "No specific context found. Generate a professional placeholder response."}

{f"COMPANY CONTEXT: {company_context}" if company_context else ""}

INSTRUCTIONS:
1. Write a clear, professional response that directly addresses the question
2. Use specific details from the context when available
3. If context is insufficient, note what additional information would be needed
4. Match the tone and formality expected in RFP responses
5. Be concise but thorough

Generate the response:"""

        response = self.client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=2048,
            system=system_prompt,
            messages=[{"role": "user", "content": user_prompt}]
        )

        response_text = response.content[0].text.strip()

        # Calculate confidence based on context availability
        confidence = self._calculate_confidence(search_results, response_text)

        return GeneratedResponse(
            question_id=question.id,
            question_text=question.text,
            response=response_text,
            confidence=confidence,
            sources=sources,
            needs_review=confidence < 0.7
        )

    def generate_all_responses(
        self,
        rfp_id: str,
        questions: list[RFPQuestion],
        company_context: Optional[str] = None
    ) -> RFPResponses:
        """Generate responses for all questions in an RFP."""
        responses = []

        for question in questions:
            response = self.generate_response(question, company_context)
            responses.append(response)

        return RFPResponses(
            rfp_id=rfp_id,
            responses=responses,
            generated_at=datetime.utcnow()
        )

    def _get_system_prompt(self, question_type: QuestionType) -> str:
        """Get specialized system prompt based on question type."""
        base = """You are an expert RFP response writer. You help companies win contracts by writing compelling, accurate, and professional responses to RFP questions.

Key principles:
- Be specific and use concrete examples when available
- Maintain a confident but not arrogant tone
- Focus on value and outcomes, not just features
- Be honest about limitations when context is insufficient
"""

        type_specific = {
            QuestionType.TECHNICAL: """
For technical questions:
- Provide detailed technical specifications
- Reference relevant certifications, standards, or compliance
- Explain architecture and implementation approaches clearly
- Include performance metrics when available
""",
            QuestionType.PRICING: """
For pricing questions:
- Be clear about pricing structure and what's included
- Highlight value and ROI
- Note any assumptions or dependencies
- If specific pricing isn't available, describe the pricing model
""",
            QuestionType.COMPLIANCE: """
For compliance questions:
- Reference specific policies, certifications, or standards
- Be precise about compliance status
- Note any caveats or conditions
- Include relevant dates or renewal information
""",
            QuestionType.EXPERIENCE: """
For experience questions:
- Lead with specific, relevant examples
- Include metrics and outcomes when available
- Mention client names if appropriate (check for confidentiality)
- Demonstrate understanding of similar challenges
""",
            QuestionType.GENERAL: """
For general questions:
- Provide clear, direct answers
- Support claims with evidence from context
- Maintain professional tone
"""
        }

        return base + type_specific.get(question_type, type_specific[QuestionType.GENERAL])

    def _calculate_confidence(
        self,
        search_results: list[dict],
        response: str
    ) -> float:
        """Calculate confidence score for a generated response."""
        if not search_results:
            return 0.3  # Low confidence with no context

        # Check semantic distance (lower is better for ChromaDB)
        avg_distance = sum(r.get("distance", 1.0) for r in search_results) / len(search_results)

        # Convert distance to confidence (assuming L2 distance)
        # Lower distance = higher confidence
        if avg_distance < 0.5:
            base_confidence = 0.9
        elif avg_distance < 1.0:
            base_confidence = 0.75
        elif avg_distance < 1.5:
            base_confidence = 0.6
        else:
            base_confidence = 0.4

        # Adjust based on number of sources
        if len(search_results) >= 3:
            base_confidence += 0.05

        # Cap at 0.95 (never 100% confident)
        return min(base_confidence, 0.95)


# Singleton instance
generator = ResponseGenerator()
