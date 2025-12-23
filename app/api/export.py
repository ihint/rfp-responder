"""
Export API endpoints.
"""
from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from pathlib import Path

from app.services.exporter import exporter
from app.api.rfp import rfp_cache, response_cache
from app.models.schemas import ExportRequest, ExportResult

router = APIRouter(prefix="/export", tags=["Export"])


@router.post("/{rfp_id}/docx", response_model=ExportResult)
async def export_to_docx(
    rfp_id: str,
    include_sources: bool = True,
    include_confidence: bool = False
):
    """Export RFP responses to a Word document."""
    if rfp_id not in response_cache:
        raise HTTPException(
            status_code=404,
            detail="Responses not found. Generate responses first."
        )

    responses = response_cache[rfp_id]
    rfp_title = rfp_cache.get(rfp_id, {})
    title = rfp_title.title if hasattr(rfp_title, 'title') else None

    try:
        output_path = exporter.export_to_docx(
            responses=responses,
            rfp_title=title,
            include_sources=include_sources,
            include_confidence=include_confidence
        )

        return ExportResult(
            filename=output_path.name,
            download_url=f"/export/download/{output_path.name}"
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/download/{filename}")
async def download_file(filename: str):
    """Download an exported file."""
    file_path = Path("./data/exports") / filename

    if not file_path.exists():
        raise HTTPException(status_code=404, detail="File not found")

    return FileResponse(
        path=file_path,
        filename=filename,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    )


@router.get("/list")
async def list_exports():
    """List all exported documents."""
    return {"exports": exporter.list_exports()}
