"""
RFP Processing API endpoints.
"""
from fastapi import APIRouter, UploadFile, File, HTTPException, BackgroundTasks
from pathlib import Path
import uuid
import aiofiles
from typing import Optional

from app.services.analyzer import analyzer
from app.services.generator import generator
from app.models.schemas import RFPAnalysis, RFPResponses, RFPQuestion

router = APIRouter(prefix="/rfp", tags=["RFP Processing"])

UPLOAD_DIR = Path("./data/rfps")
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

# In-memory storage for analyzed RFPs (would use DB in production)
rfp_cache: dict[str, RFPAnalysis] = {}
response_cache: dict[str, RFPResponses] = {}


@router.post("/upload", response_model=RFPAnalysis)
async def upload_and_analyze_rfp(file: UploadFile = File(...)):
    """Upload an RFP document and analyze it to extract questions."""
    # Validate file type
    if not file.filename.endswith(('.pdf', '.docx', '.doc')):
        raise HTTPException(
            status_code=400,
            detail="Only PDF and DOCX files are supported"
        )

    # Save file
    file_id = str(uuid.uuid4())[:8]
    file_path = UPLOAD_DIR / f"{file_id}_{file.filename}"

    async with aiofiles.open(file_path, 'wb') as f:
        content = await file.read()
        await f.write(content)

    try:
        # Analyze the RFP
        analysis = analyzer.analyze_rfp(file_path)
        rfp_cache[analysis.rfp_id] = analysis

        return analysis

    except Exception as e:
        file_path.unlink(missing_ok=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{rfp_id}", response_model=RFPAnalysis)
async def get_rfp_analysis(rfp_id: str):
    """Get the analysis for a previously uploaded RFP."""
    if rfp_id not in rfp_cache:
        raise HTTPException(status_code=404, detail="RFP not found")

    return rfp_cache[rfp_id]


@router.post("/{rfp_id}/generate", response_model=RFPResponses)
async def generate_responses(
    rfp_id: str,
    company_context: Optional[str] = None
):
    """Generate responses for all questions in an RFP."""
    if rfp_id not in rfp_cache:
        raise HTTPException(status_code=404, detail="RFP not found")

    analysis = rfp_cache[rfp_id]

    try:
        responses = generator.generate_all_responses(
            rfp_id=rfp_id,
            questions=analysis.questions,
            company_context=company_context
        )

        response_cache[rfp_id] = responses
        return responses

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/{rfp_id}/generate/{question_id}")
async def generate_single_response(
    rfp_id: str,
    question_id: str,
    company_context: Optional[str] = None
):
    """Regenerate response for a single question."""
    if rfp_id not in rfp_cache:
        raise HTTPException(status_code=404, detail="RFP not found")

    analysis = rfp_cache[rfp_id]

    # Find the question
    question = next(
        (q for q in analysis.questions if q.id == question_id),
        None
    )

    if not question:
        raise HTTPException(status_code=404, detail="Question not found")

    try:
        response = generator.generate_response(question, company_context)
        return response

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{rfp_id}/responses", response_model=RFPResponses)
async def get_responses(rfp_id: str):
    """Get generated responses for an RFP."""
    if rfp_id not in response_cache:
        raise HTTPException(
            status_code=404,
            detail="Responses not found. Generate responses first."
        )

    return response_cache[rfp_id]


@router.get("/list/all")
async def list_rfps():
    """List all analyzed RFPs."""
    return {
        "rfps": [
            {
                "rfp_id": rfp_id,
                "filename": analysis.filename,
                "title": analysis.title,
                "question_count": analysis.total_questions,
                "has_responses": rfp_id in response_cache
            }
            for rfp_id, analysis in rfp_cache.items()
        ]
    }
