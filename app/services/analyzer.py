"""
RFP Analyzer service.
Extracts questions and requirements from RFP documents.
"""
import anthropic
import re
import json
from pathlib import Path
from typing import Optional
import uuid
from datetime import datetime

from app.services.parser import parser
from app.models.schemas import RFPQuestion, RFPAnalysis, QuestionType
from app.config import settings


class RFPAnalyzer:
    """Analyze RFP documents to extract questions and requirements."""

    def __init__(self):
        self.client = anthropic.Anthropic(api_key=settings.anthropic_api_key)

    def analyze_rfp(self, file_path: Path) -> RFPAnalysis:
        """Analyze an RFP document and extract questions."""
        # Parse the document
        chunks = parser.parse_file(file_path)
        full_text = "\n\n".join([c["text"] for c in chunks])

        # Use Claude to extract questions
        questions = self._extract_questions(full_text)

        rfp_id = str(uuid.uuid4())[:8]

        return RFPAnalysis(
            rfp_id=rfp_id,
            filename=file_path.name,
            title=self._extract_title(full_text),
            questions=questions,
            total_questions=len(questions),
            analyzed_at=datetime.utcnow()
        )

    def _extract_questions(self, text: str) -> list[RFPQuestion]:
        """Use Claude to extract questions from RFP text."""
        # Truncate if too long (keep first 50k chars for analysis)
        if len(text) > 50000:
            text = text[:50000] + "\n\n[Document truncated for analysis...]"

        prompt = f"""Analyze this RFP document and extract ALL questions, requirements, and items that need responses.

For each item, identify:
1. The question number (if present, e.g., "1.1", "Q3", "Section 2.a")
2. The full question or requirement text
3. The type: technical, pricing, compliance, experience, or general
4. The section it belongs to (if identifiable)
5. Whether it appears to be required or optional

Return a JSON array of objects with these fields:
- number: string or null
- text: string (the question/requirement)
- question_type: "technical" | "pricing" | "compliance" | "experience" | "general"
- section: string or null
- required: boolean

Focus on extracting items that actually need written responses. Skip purely informational sections.

RFP Document:
{text}

Return ONLY the JSON array, no other text:"""

        response = self.client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=4096,
            messages=[{"role": "user", "content": prompt}]
        )

        # Parse the response
        try:
            response_text = response.content[0].text.strip()
            # Clean up response if needed
            if response_text.startswith("```json"):
                response_text = response_text[7:]
            if response_text.startswith("```"):
                response_text = response_text[3:]
            if response_text.endswith("```"):
                response_text = response_text[:-3]

            questions_data = json.loads(response_text)

            questions = []
            for i, q in enumerate(questions_data):
                questions.append(RFPQuestion(
                    id=f"q_{i+1}",
                    number=q.get("number"),
                    text=q.get("text", ""),
                    question_type=QuestionType(q.get("question_type", "general")),
                    section=q.get("section"),
                    required=q.get("required", True)
                ))

            return questions

        except (json.JSONDecodeError, KeyError, IndexError) as e:
            # Fallback: try to extract questions with regex
            return self._fallback_extraction(text)

    def _fallback_extraction(self, text: str) -> list[RFPQuestion]:
        """Fallback question extraction using regex patterns."""
        questions = []

        # Common RFP question patterns
        patterns = [
            r'(\d+\.[\d\.]*)\s*(.+?\?)',  # Numbered questions
            r'(Q\d+)[:\.]?\s*(.+?\?)',     # Q1, Q2 format
            r'(?:Please|Describe|Explain|Provide|List)\s+(.+?\.)',  # Imperative statements
        ]

        seen_texts = set()
        q_id = 1

        for pattern in patterns:
            matches = re.findall(pattern, text, re.IGNORECASE | re.MULTILINE)
            for match in matches:
                if isinstance(match, tuple):
                    number, q_text = match[0], match[-1]
                else:
                    number, q_text = None, match

                q_text = q_text.strip()
                if q_text and len(q_text) > 20 and q_text not in seen_texts:
                    seen_texts.add(q_text)
                    questions.append(RFPQuestion(
                        id=f"q_{q_id}",
                        number=number if isinstance(number, str) else None,
                        text=q_text,
                        question_type=QuestionType.GENERAL,
                        section=None,
                        required=True
                    ))
                    q_id += 1

        return questions

    def _extract_title(self, text: str) -> Optional[str]:
        """Try to extract the RFP title from the document."""
        # Look for common title patterns in first 1000 chars
        first_part = text[:1000]

        patterns = [
            r'RFP[:\s]+(.+)',
            r'Request for Proposal[:\s]+(.+)',
            r'Title[:\s]+(.+)',
            r'^(.+?RFP.+?)$',
        ]

        for pattern in patterns:
            match = re.search(pattern, first_part, re.IGNORECASE | re.MULTILINE)
            if match:
                title = match.group(1).strip()
                if len(title) < 200:  # Sanity check
                    return title

        return None


# Singleton instance
analyzer = RFPAnalyzer()
