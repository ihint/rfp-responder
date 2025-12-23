from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime
from enum import Enum


class DocumentType(str, Enum):
    PROPOSAL = "proposal"
    COMPANY_INFO = "company_info"
    CASE_STUDY = "case_study"
    TECHNICAL = "technical"
    OTHER = "other"


class QuestionType(str, Enum):
    TECHNICAL = "technical"
    PRICING = "pricing"
    COMPLIANCE = "compliance"
    EXPERIENCE = "experience"
    GENERAL = "general"


# Knowledge Base Models
class DocumentMetadata(BaseModel):
    id: str
    filename: str
    doc_type: DocumentType
    uploaded_at: datetime
    chunk_count: int
    description: Optional[str] = None


class DocumentUpload(BaseModel):
    doc_type: DocumentType = DocumentType.OTHER
    description: Optional[str] = None


class KnowledgeBaseStats(BaseModel):
    total_documents: int
    total_chunks: int
    documents: list[DocumentMetadata]


# RFP Models
class RFPQuestion(BaseModel):
    id: str
    number: Optional[str] = None
    text: str
    question_type: QuestionType = QuestionType.GENERAL
    section: Optional[str] = None
    required: bool = True


class RFPAnalysis(BaseModel):
    rfp_id: str
    filename: str
    title: Optional[str] = None
    questions: list[RFPQuestion]
    total_questions: int
    analyzed_at: datetime


# Response Models
class GeneratedResponse(BaseModel):
    question_id: str
    question_text: str
    response: str
    confidence: float = Field(ge=0.0, le=1.0)
    sources: list[str] = []
    needs_review: bool = False


class RFPResponses(BaseModel):
    rfp_id: str
    responses: list[GeneratedResponse]
    generated_at: datetime


# Export Models
class ExportRequest(BaseModel):
    rfp_id: str
    include_sources: bool = True
    format: str = "docx"


class ExportResult(BaseModel):
    filename: str
    download_url: str
