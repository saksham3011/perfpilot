import os
import sys

# Add project root and backend dir to sys.path
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
BACKEND_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from app.api.project import router as project_router
from app.api.execution import router as execution_router
from app.api.webhook import router as webhook_router
from config.settings import OUTPUT_FOLDER

app = FastAPI(
    title="PerfPilot API & Platform",
    description="AI Performance Engineering Platform UI, Webhooks & API",
    version="1.0.0"
)

# Route API Endpoints
app.include_router(execution_router)
app.include_router(webhook_router)
app.include_router(project_router)

# Mount generated HTML output reports folder if exists
if not os.path.exists(OUTPUT_FOLDER):
    os.makedirs(OUTPUT_FOLDER, exist_ok=True)
app.mount("/reports", StaticFiles(directory=OUTPUT_FOLDER), name="reports")

# Frontend directory path
FRONTEND_DIR = os.path.join(PROJECT_ROOT, "frontend")
if not os.path.exists(FRONTEND_DIR):
    os.makedirs(FRONTEND_DIR, exist_ok=True)

app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")


@app.get("/")
def serve_ui():
    index_path = os.path.join(FRONTEND_DIR, "index.html")
    if os.path.exists(index_path):
        return FileResponse(index_path)
    return {
        "message": "PerfPilot API 🚀",
        "docs": "/docs",
        "status": "UI loading..."
    }


@app.get("/health")
def health():
    return {"status": "healthy"}