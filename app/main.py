"""
RFP Responder - Main FastAPI Application
"""
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse
from pathlib import Path

from app.api import knowledge, rfp, export

# Create FastAPI app
app = FastAPI(
    title="RFP Responder",
    description="AI-powered RFP response generation system",
    version="0.1.0"
)

# Include routers
app.include_router(knowledge.router, prefix="/api")
app.include_router(rfp.router, prefix="/api")
app.include_router(export.router, prefix="/api")

# Ensure directories exist
Path("./data/knowledge").mkdir(parents=True, exist_ok=True)
Path("./data/rfps").mkdir(parents=True, exist_ok=True)
Path("./data/exports").mkdir(parents=True, exist_ok=True)
Path("./static").mkdir(parents=True, exist_ok=True)


@app.get("/", response_class=HTMLResponse)
async def root():
    """Serve the main UI."""
    return """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>RFP Responder</title>
    <script src="https://cdn.tailwindcss.com"></script>
    <style>
        .upload-zone { border: 2px dashed #cbd5e1; transition: all 0.2s; }
        .upload-zone:hover { border-color: #3b82f6; background: #eff6ff; }
        .confidence-high { background: #dcfce7; }
        .confidence-medium { background: #fef9c3; }
        .confidence-low { background: #fee2e2; }
    </style>
</head>
<body class="bg-gray-50 min-h-screen">
    <div class="container mx-auto px-4 py-8 max-w-6xl">
        <header class="mb-8">
            <h1 class="text-3xl font-bold text-gray-900">RFP Responder</h1>
            <p class="text-gray-600 mt-2">AI-powered RFP response generation</p>
        </header>

        <div class="grid grid-cols-1 lg:grid-cols-3 gap-6">
            <!-- Knowledge Base Section -->
            <div class="bg-white rounded-lg shadow p-6">
                <h2 class="text-xl font-semibold mb-4">📚 Knowledge Base</h2>
                <div class="upload-zone rounded-lg p-6 text-center mb-4" id="kb-upload">
                    <input type="file" id="kb-file" class="hidden" accept=".pdf,.docx,.doc" multiple>
                    <label for="kb-file" class="cursor-pointer">
                        <div class="text-gray-500">
                            <p class="font-medium">Upload Documents</p>
                            <p class="text-sm">Past proposals, company info, case studies</p>
                        </div>
                    </label>
                </div>
                <select id="doc-type" class="w-full p-2 border rounded mb-4">
                    <option value="proposal">Past Proposal</option>
                    <option value="company_info">Company Info</option>
                    <option value="case_study">Case Study</option>
                    <option value="technical">Technical Docs</option>
                    <option value="other">Other</option>
                </select>
                <button onclick="uploadToKB()" class="w-full bg-blue-600 text-white py-2 rounded hover:bg-blue-700">
                    Upload to Knowledge Base
                </button>
                <div id="kb-status" class="mt-4 text-sm text-gray-600"></div>
                <div id="kb-list" class="mt-4 space-y-2"></div>
            </div>

            <!-- RFP Upload Section -->
            <div class="bg-white rounded-lg shadow p-6">
                <h2 class="text-xl font-semibold mb-4">📄 Upload RFP</h2>
                <div class="upload-zone rounded-lg p-6 text-center mb-4" id="rfp-upload">
                    <input type="file" id="rfp-file" class="hidden" accept=".pdf,.docx,.doc">
                    <label for="rfp-file" class="cursor-pointer">
                        <div class="text-gray-500">
                            <p class="font-medium">Upload RFP Document</p>
                            <p class="text-sm">PDF or Word format</p>
                        </div>
                    </label>
                </div>
                <button onclick="analyzeRFP()" class="w-full bg-green-600 text-white py-2 rounded hover:bg-green-700">
                    Analyze RFP
                </button>
                <div id="rfp-status" class="mt-4 text-sm text-gray-600"></div>
            </div>

            <!-- Generate & Export Section -->
            <div class="bg-white rounded-lg shadow p-6">
                <h2 class="text-xl font-semibold mb-4">🚀 Generate Responses</h2>
                <div id="rfp-info" class="mb-4 p-4 bg-gray-50 rounded hidden">
                    <p class="font-medium" id="rfp-title">No RFP loaded</p>
                    <p class="text-sm text-gray-600" id="question-count">0 questions</p>
                </div>
                <textarea id="company-context" class="w-full p-2 border rounded mb-4" rows="3"
                    placeholder="Additional company context (optional)"></textarea>
                <button onclick="generateResponses()" id="generate-btn"
                    class="w-full bg-purple-600 text-white py-2 rounded hover:bg-purple-700 disabled:opacity-50" disabled>
                    Generate All Responses
                </button>
                <button onclick="exportDocx()" id="export-btn"
                    class="w-full mt-2 bg-gray-600 text-white py-2 rounded hover:bg-gray-700 disabled:opacity-50" disabled>
                    Export to Word
                </button>
            </div>
        </div>

        <!-- Responses Section -->
        <div id="responses-section" class="mt-8 hidden">
            <h2 class="text-2xl font-semibold mb-4">Generated Responses</h2>
            <div id="responses-list" class="space-y-4"></div>
        </div>
    </div>

    <script>
        let currentRfpId = null;
        let hasResponses = false;

        // Load knowledge base on page load
        window.onload = () => loadKnowledgeBase();

        async function loadKnowledgeBase() {
            const res = await fetch('/api/knowledge/list');
            const data = await res.json();
            const list = document.getElementById('kb-list');
            list.innerHTML = data.documents.map(doc => `
                <div class="flex justify-between items-center p-2 bg-gray-50 rounded">
                    <span class="text-sm truncate">${doc.filename}</span>
                    <span class="text-xs text-gray-500">${doc.chunk_count} chunks</span>
                </div>
            `).join('');
            document.getElementById('kb-status').textContent =
                `${data.total_documents} documents, ${data.total_chunks} chunks`;
        }

        async function uploadToKB() {
            const fileInput = document.getElementById('kb-file');
            const docType = document.getElementById('doc-type').value;

            if (!fileInput.files.length) {
                alert('Please select a file first');
                return;
            }

            for (const file of fileInput.files) {
                const formData = new FormData();
                formData.append('file', file);
                formData.append('doc_type', docType);

                document.getElementById('kb-status').textContent = `Uploading ${file.name}...`;

                const res = await fetch('/api/knowledge/upload', {
                    method: 'POST',
                    body: formData
                });

                if (!res.ok) {
                    alert('Upload failed: ' + (await res.json()).detail);
                    return;
                }
            }

            loadKnowledgeBase();
            fileInput.value = '';
        }

        async function analyzeRFP() {
            const fileInput = document.getElementById('rfp-file');

            if (!fileInput.files.length) {
                alert('Please select an RFP file first');
                return;
            }

            const formData = new FormData();
            formData.append('file', fileInput.files[0]);

            document.getElementById('rfp-status').textContent = 'Analyzing RFP...';

            const res = await fetch('/api/rfp/upload', {
                method: 'POST',
                body: formData
            });

            if (!res.ok) {
                document.getElementById('rfp-status').textContent = 'Analysis failed';
                return;
            }

            const data = await res.json();
            currentRfpId = data.rfp_id;

            document.getElementById('rfp-info').classList.remove('hidden');
            document.getElementById('rfp-title').textContent = data.title || data.filename;
            document.getElementById('question-count').textContent = `${data.total_questions} questions extracted`;
            document.getElementById('rfp-status').textContent = 'RFP analyzed successfully';
            document.getElementById('generate-btn').disabled = false;
        }

        async function generateResponses() {
            if (!currentRfpId) return;

            const context = document.getElementById('company-context').value;
            document.getElementById('generate-btn').textContent = 'Generating...';
            document.getElementById('generate-btn').disabled = true;

            const res = await fetch(`/api/rfp/${currentRfpId}/generate`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ company_context: context || null })
            });

            if (!res.ok) {
                alert('Generation failed');
                document.getElementById('generate-btn').textContent = 'Generate All Responses';
                document.getElementById('generate-btn').disabled = false;
                return;
            }

            const data = await res.json();
            hasResponses = true;
            displayResponses(data.responses);

            document.getElementById('generate-btn').textContent = 'Regenerate All';
            document.getElementById('generate-btn').disabled = false;
            document.getElementById('export-btn').disabled = false;
        }

        function displayResponses(responses) {
            const section = document.getElementById('responses-section');
            const list = document.getElementById('responses-list');

            section.classList.remove('hidden');

            list.innerHTML = responses.map((r, i) => {
                const confClass = r.confidence > 0.7 ? 'confidence-high' :
                                  r.confidence > 0.5 ? 'confidence-medium' : 'confidence-low';
                return `
                    <div class="bg-white rounded-lg shadow p-6">
                        <div class="flex justify-between items-start mb-2">
                            <h3 class="font-semibold">Question ${i + 1}</h3>
                            <span class="text-sm px-2 py-1 rounded ${confClass}">
                                ${Math.round(r.confidence * 100)}% confidence
                            </span>
                        </div>
                        <p class="text-gray-600 mb-4">${r.question_text}</p>
                        <div class="bg-gray-50 p-4 rounded">
                            <p class="whitespace-pre-wrap">${r.response}</p>
                        </div>
                        ${r.sources.length ? `
                            <p class="text-sm text-gray-500 mt-2">
                                Sources: ${r.sources.join(', ')}
                            </p>
                        ` : ''}
                    </div>
                `;
            }).join('');
        }

        async function exportDocx() {
            if (!currentRfpId || !hasResponses) return;

            const res = await fetch(`/api/export/${currentRfpId}/docx`, {
                method: 'POST'
            });

            if (!res.ok) {
                alert('Export failed');
                return;
            }

            const data = await res.json();
            window.location.href = `/api${data.download_url}`;
        }
    </script>
</body>
</html>
"""


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "version": "0.1.0"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
