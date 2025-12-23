"""
Knowledge Base API endpoints.
"""
from fastapi import APIRouter, UploadFile, File, Form, HTTPException
from pathlib import Path
import uuid
import aiofiles
from datetime import datetime

from app.services.parser import parser
from app.services.vectorstore import vectorstore
from app.models.schemas import DocumentType, DocumentMetadata, KnowledgeBaseStats

router = APIRouter(prefix="/knowledge", tags=["Knowledge Base"])

UPLOAD_DIR = Path("./data/knowledge")
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


@router.post("/upload", response_model=DocumentMetadata)
async def upload_document(
    file: UploadFile = File(...),
    doc_type: DocumentType = Form(DocumentType.OTHER),
    description: str = Form(None)
):
    """Upload a document to the knowledge base."""
    # Validate file type
    if not file.filename.endswith(('.pdf', '.docx', '.doc')):
        raise HTTPException(
            status_code=400,
            detail="Only PDF and DOCX files are supported"
        )

    # Generate unique ID and save file
    doc_id = str(uuid.uuid4())[:8]
    file_path = UPLOAD_DIR / f"{doc_id}_{file.filename}"

    async with aiofiles.open(file_path, 'wb') as f:
        content = await file.read()
        await f.write(content)

    try:
        # Parse and index the document
        chunks = parser.parse_file(file_path)
        chunk_count = vectorstore.add_document(
            chunks=chunks,
            doc_id=doc_id,
            doc_type=doc_type.value,
            filename=file.filename
        )

        return DocumentMetadata(
            id=doc_id,
            filename=file.filename,
            doc_type=doc_type,
            uploaded_at=datetime.utcnow(),
            chunk_count=chunk_count,
            description=description
        )

    except Exception as e:
        # Clean up on failure
        file_path.unlink(missing_ok=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/list", response_model=KnowledgeBaseStats)
async def list_documents():
    """List all documents in the knowledge base."""
    stats = vectorstore.get_stats()

    documents = [
        DocumentMetadata(
            id=doc["doc_id"],
            filename=doc["filename"],
            doc_type=DocumentType(doc["doc_type"]) if doc["doc_type"] else DocumentType.OTHER,
            uploaded_at=datetime.utcnow(),  # Would need to store this
            chunk_count=doc["chunk_count"]
        )
        for doc in stats["documents"]
    ]

    return KnowledgeBaseStats(
        total_documents=stats["total_documents"],
        total_chunks=stats["total_chunks"],
        documents=documents
    )


@router.delete("/{doc_id}")
async def delete_document(doc_id: str):
    """Delete a document from the knowledge base."""
    deleted_count = vectorstore.delete_document(doc_id)

    if deleted_count == 0:
        raise HTTPException(status_code=404, detail="Document not found")

    # Also delete the file
    for file in UPLOAD_DIR.glob(f"{doc_id}_*"):
        file.unlink(missing_ok=True)

    return {"deleted": True, "chunks_removed": deleted_count}


@router.get("/search")
async def search_knowledge(query: str, n_results: int = 5):
    """Search the knowledge base."""
    results = vectorstore.search(query=query, n_results=n_results)
    return {"query": query, "results": results}
