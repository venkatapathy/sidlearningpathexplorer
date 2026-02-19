"""Chat / RAG API."""
from fastapi import APIRouter, HTTPException

from app.services.rag_service import get_rag_service

router = APIRouter()


@router.post("/chat")
async def chat(message: dict):
    """Send a message to the RAG bot; returns reply and related course codes."""
    msg = message.get("message") or message.get("msg")
    if not msg or not str(msg).strip():
        raise HTTPException(status_code=400, detail="message is required")
    try:
        rag = get_rag_service()
        result = await rag.chat(str(msg).strip())
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
