"""
Export service for generating Word documents from RFP responses.
"""
from docx import Document
from docx.shared import Inches, Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.style import WD_STYLE_TYPE
from pathlib import Path
from datetime import datetime
from typing import Optional

from app.models.schemas import RFPResponses, GeneratedResponse


class Exporter:
    """Export RFP responses to Word documents."""

    def __init__(self, output_dir: str = "./data/exports"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def export_to_docx(
        self,
        responses: RFPResponses,
        rfp_title: Optional[str] = None,
        include_sources: bool = True,
        include_confidence: bool = False
    ) -> Path:
        """Export responses to a Word document."""
        doc = Document()

        # Set up styles
        self._setup_styles(doc)

        # Title
        title = rfp_title or f"RFP Response - {responses.rfp_id}"
        doc.add_heading(title, 0)

        # Metadata
        doc.add_paragraph(
            f"Generated: {responses.generated_at.strftime('%Y-%m-%d %H:%M UTC')}"
        ).italic = True
        doc.add_paragraph(
            f"Total Questions: {len(responses.responses)}"
        ).italic = True

        doc.add_paragraph()  # Spacer

        # Add each response
        for i, response in enumerate(responses.responses, 1):
            self._add_response(
                doc,
                response,
                i,
                include_sources,
                include_confidence
            )

        # Save document
        filename = f"rfp_response_{responses.rfp_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.docx"
        output_path = self.output_dir / filename
        doc.save(output_path)

        return output_path

    def _setup_styles(self, doc: Document):
        """Set up document styles."""
        styles = doc.styles

        # Question style
        if 'RFP Question' not in [s.name for s in styles]:
            question_style = styles.add_style('RFP Question', WD_STYLE_TYPE.PARAGRAPH)
            question_style.font.bold = True
            question_style.font.size = Pt(11)

        # Response style
        if 'RFP Response' not in [s.name for s in styles]:
            response_style = styles.add_style('RFP Response', WD_STYLE_TYPE.PARAGRAPH)
            response_style.font.size = Pt(11)

    def _add_response(
        self,
        doc: Document,
        response: GeneratedResponse,
        number: int,
        include_sources: bool,
        include_confidence: bool
    ):
        """Add a single response to the document."""
        # Question header
        q_para = doc.add_paragraph()
        q_run = q_para.add_run(f"Question {number}")
        q_run.bold = True
        q_run.font.size = Pt(12)

        if response.needs_review:
            review_run = q_para.add_run(" [NEEDS REVIEW]")
            review_run.bold = True
            review_run.font.color.rgb = None  # Would be red in real implementation

        # Question text
        doc.add_paragraph(response.question_text, style='RFP Question')

        # Response header
        r_header = doc.add_paragraph()
        r_header.add_run("Response:").bold = True

        # Response text
        doc.add_paragraph(response.response, style='RFP Response')

        # Sources (if enabled)
        if include_sources and response.sources:
            sources_para = doc.add_paragraph()
            sources_para.add_run("Sources: ").italic = True
            sources_para.add_run(", ".join(response.sources)).italic = True

        # Confidence (if enabled)
        if include_confidence:
            conf_para = doc.add_paragraph()
            conf_para.add_run(
                f"Confidence: {response.confidence:.0%}"
            ).italic = True

        # Separator
        doc.add_paragraph("─" * 50)
        doc.add_paragraph()  # Spacer

    def list_exports(self) -> list[dict]:
        """List all exported documents."""
        exports = []
        for file in self.output_dir.glob("*.docx"):
            exports.append({
                "filename": file.name,
                "path": str(file),
                "created": datetime.fromtimestamp(file.stat().st_mtime).isoformat(),
                "size_kb": file.stat().st_size // 1024
            })
        return sorted(exports, key=lambda x: x["created"], reverse=True)


# Singleton instance
exporter = Exporter()
