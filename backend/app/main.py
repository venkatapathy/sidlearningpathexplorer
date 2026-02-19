"""FastAPI app for SIDH Course Explorer RAG Bot."""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pathlib import Path

from app.config import get_cors_origins
from app.api import chat, courses

app = FastAPI(
    title="SIDH Course Explorer API",
    description="RAG bot for Skill India Digital Hub course search and chat",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=get_cors_origins(),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(chat.router, prefix="/api", tags=["chat"])
app.include_router(courses.router, prefix="/api", tags=["courses"])

# Serve frontend in development (optional: mount if frontend dir exists)
_frontend = Path(__file__).resolve().parent.parent.parent / "frontend"
if _frontend.exists() and (_frontend / "index.html").exists():
    app.mount("/", StaticFiles(directory=str(_frontend), html=True), name="frontend")


@app.get("/health")
def health():
    return {"status": "ok"}
