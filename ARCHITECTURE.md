# RFP Responder - Architecture

## Overview

AI-powered RFP response system that turns 20-40 hours of work into minutes.

## System Flow

```
┌─────────────────────────────────────────────────────────────────┐
│  1. KNOWLEDGE BASE SETUP                                         │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────┐       │
│  │ Past Proposals│───▶│   Parser     │───▶│  Vector DB   │       │
│  │ Company Docs  │    │ (PDF/DOCX)   │    │ (ChromaDB)   │       │
│  └──────────────┘    └──────────────┘    └──────────────┘       │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│  2. RFP PROCESSING                                               │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────┐       │
│  │  Upload RFP  │───▶│   Analyzer   │───▶│  Questions   │       │
│  │  (PDF/DOCX)  │    │              │    │  Extracted   │       │
│  └──────────────┘    └──────────────┘    └──────────────┘       │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│  3. RESPONSE GENERATION                                          │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────┐       │
│  │  For Each Q  │───▶│  RAG Search  │───▶│   Claude     │       │
│  │              │    │  (Find Ctx)  │    │  (Generate)  │       │
│  └──────────────┘    └──────────────┘    └──────────────┘       │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│  4. OUTPUT                                                       │
│  ┌──────────────┐    ┌──────────────┐                           │
│  │  Review UI   │───▶│ Export DOCX  │                           │
│  │  (Edit/Refine)    │  / PDF       │                           │
│  └──────────────┘    └──────────────┘                           │
└─────────────────────────────────────────────────────────────────┘
```

## Tech Stack

- **Backend**: Python + FastAPI
- **Vector DB**: ChromaDB (local, no infra needed)
- **Document Parsing**: PyMuPDF (PDF), python-docx (Word)
- **AI**: Claude API (Anthropic)
- **Frontend**: Simple HTML/JS (or Streamlit for MVP)
- **Export**: python-docx, reportlab

## Directory Structure

```
rfp-responder/
├── app/
│   ├── __init__.py
│   ├── main.py              # FastAPI app
│   ├── api/
│   │   ├── __init__.py
│   │   ├── knowledge.py     # Knowledge base endpoints
│   │   ├── rfp.py           # RFP processing endpoints
│   │   └── export.py        # Export endpoints
│   ├── services/
│   │   ├── __init__.py
│   │   ├── parser.py        # Document parsing
│   │   ├── vectorstore.py   # ChromaDB operations
│   │   ├── analyzer.py      # RFP question extraction
│   │   ├── generator.py     # Claude response generation
│   │   └── exporter.py      # DOCX/PDF export
│   └── models/
│       ├── __init__.py
│       └── schemas.py       # Pydantic models
├── data/
│   ├── knowledge/           # Uploaded knowledge docs
│   └── rfps/                # Uploaded RFPs
├── chromadb/                # Vector DB storage
├── static/                  # Frontend files
├── requirements.txt
└── README.md
```

## API Endpoints

### Knowledge Base
- `POST /api/knowledge/upload` - Upload documents to knowledge base
- `GET /api/knowledge/list` - List all documents in KB
- `DELETE /api/knowledge/{id}` - Remove document from KB

### RFP Processing
- `POST /api/rfp/upload` - Upload RFP document
- `POST /api/rfp/analyze` - Extract questions from RFP
- `POST /api/rfp/generate` - Generate responses

### Export
- `POST /api/export/docx` - Export to Word document
- `POST /api/export/pdf` - Export to PDF

## Key Features (MVP)

1. **Document Ingestion**
   - Support PDF and DOCX
   - Chunk documents intelligently (by section/paragraph)
   - Store in vector DB with metadata

2. **RFP Analysis**
   - Extract numbered questions/requirements
   - Identify question types (technical, pricing, compliance)
   - Prioritize by importance

3. **Response Generation**
   - RAG: Find relevant context from knowledge base
   - Generate response with Claude
   - Include source citations
   - Confidence scoring

4. **Review & Export**
   - Edit responses before export
   - Export to formatted DOCX
   - Maintain RFP structure

## MVP Scope (v0.1)

- [ ] Upload past proposals (PDF/DOCX)
- [ ] Upload company info document
- [ ] Upload RFP
- [ ] Extract questions automatically
- [ ] Generate draft responses
- [ ] Export to DOCX

## Future Features (v1.0+)

- Team collaboration
- Response templates
- Win/loss tracking
- Analytics dashboard
- Integrations (Salesforce, HubSpot)
