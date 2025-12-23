# RFP Responder

AI-powered RFP response generation system. Turn 20-40 hours of RFP work into minutes.

## Features

- **Knowledge Base**: Upload past proposals, company info, case studies
- **RFP Analysis**: Automatically extract questions from RFP documents
- **AI Response Generation**: Generate draft responses using RAG + Claude
- **Confidence Scoring**: Know which responses need human review
- **Export to Word**: Download formatted DOCX for final editing

## Quick Start

```bash
# Clone and setup
cd rfp-responder
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Set your Anthropic API key
export ANTHROPIC_API_KEY=your-key-here

# Run the server
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Open http://localhost:8000 in your browser.

## Usage

1. **Build Knowledge Base**: Upload your past proposals, company docs, and case studies
2. **Upload RFP**: Upload the RFP document you need to respond to
3. **Generate Responses**: Click generate and let AI draft responses
4. **Review & Export**: Review flagged responses, then export to Word

## API Endpoints

### Knowledge Base
- `POST /api/knowledge/upload` - Upload document to knowledge base
- `GET /api/knowledge/list` - List all documents
- `DELETE /api/knowledge/{doc_id}` - Delete a document
- `GET /api/knowledge/search?query=...` - Search knowledge base

### RFP Processing
- `POST /api/rfp/upload` - Upload and analyze RFP
- `GET /api/rfp/{rfp_id}` - Get RFP analysis
- `POST /api/rfp/{rfp_id}/generate` - Generate all responses
- `GET /api/rfp/{rfp_id}/responses` - Get generated responses

### Export
- `POST /api/export/{rfp_id}/docx` - Export to Word document
- `GET /api/export/download/{filename}` - Download exported file

## Tech Stack

- **Backend**: Python + FastAPI
- **Vector DB**: ChromaDB
- **AI**: Claude (Anthropic API)
- **Document Parsing**: PyMuPDF, python-docx

## License

MIT
