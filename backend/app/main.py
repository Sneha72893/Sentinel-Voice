"""
Deepfake Phishing Voice Detector — FastAPI entrypoint.

Single-app mode (serves UI + API on one port):
    cd backend && uvicorn app.main:app --host 0.0.0.0 --port 8000

Or from project root:
    .\\run.ps1
"""

from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.api.routes import router

ROOT = Path(__file__).resolve().parents[2]
FRONTEND_DIST = ROOT / "frontend" / "dist"

app = FastAPI(
    title="Deepfake Phishing Voice Detector",
    description=(
        "Analyze uploaded or live-recorded audio for synthetic/deepfake "
        "voice artifacts and vishing social-engineering cues."
    ),
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router, prefix="/api")

# Serve built React app from the same server (one-port mode)
if FRONTEND_DIST.is_dir() and (FRONTEND_DIST / "index.html").is_file():
    assets_dir = FRONTEND_DIST / "assets"
    if assets_dir.is_dir():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

    @app.get("/")
    async def serve_index():
        return FileResponse(FRONTEND_DIST / "index.html")

    @app.get("/{path:path}")
    async def serve_spa(path: str):
        if path.startswith("api") or path in ("docs", "openapi.json", "redoc"):
            raise HTTPException(status_code=404, detail="Not found")
        candidate = FRONTEND_DIST / path
        if candidate.is_file():
            return FileResponse(candidate)
        return FileResponse(FRONTEND_DIST / "index.html")
else:

    @app.get("/")
    async def root():
        return {
            "name": "Deepfake Phishing Voice Detector",
            "message": "Frontend not built. Run: cd frontend && npm install && npm run build",
            "docs": "/docs",
            "health": "/api/health",
            "analyze": "POST /api/analyze",
        }
