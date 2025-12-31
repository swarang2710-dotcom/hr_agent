"""
Chat API Router - Database Integrated

Provides chat endpoints for HR queries with database persistence.
"""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession

from app.config.database import get_async_db
from app.slm.flan_model import generate_answer
from app.utils.confidence import compute_confidence
from app.services.recruitment_service import RecruitmentService

router = APIRouter(prefix="/chat", tags=["chat"])


class ChatRequest(BaseModel):
    """Request model for chat."""
    query: str
    context: Optional[str] = ""


class ChatResponse(BaseModel):
    """Response model for chat."""
    answer: str
    confidence: float
    model: str


class ChatQueryRequest(BaseModel):
    """Request model for simple query endpoint."""
    query: str


class FeedbackRequest(BaseModel):
    """Request model for chat feedback."""
    query: str
    answer: str
    confidence: float
    rating: int  # 1-5 scale
    feedback_text: Optional[str] = None


@router.post("/", response_model=ChatResponse)
async def chat(req: ChatRequest):
    """
    Chat endpoint for HR queries.
    
    Uses fine-tuned FLAN-T5 model to generate answers.
    """
    answer = generate_answer(req.query, req.context)
    confidence = compute_confidence(req.query, answer)

    return {
        "answer": answer,
        "confidence": confidence,
        "model": "flan-t5-finetuned"
    }


@router.post("/query", response_model=ChatResponse)
async def chat_query(req: ChatQueryRequest):
    """
    Simple query endpoint for frontend.
    
    Same as chat but with simpler request model.
    """
    answer = generate_answer(req.query, "")
    confidence = compute_confidence(req.query, answer)

    return {
        "answer": answer,
        "confidence": confidence,
        "model": "flan-t5-finetuned"
    }


@router.post("/feedback")
async def submit_chat_feedback(
    req: FeedbackRequest,
    db: AsyncSession = Depends(get_async_db)
):
    """
    Submit feedback for a chat response.
    
    Low-rated or low-confidence responses are collected for active learning.
    """
    try:
        service = RecruitmentService(db)
        result = await service.submit_chat_feedback(
            query=req.query,
            answer=req.answer,
            rating=req.rating,
            confidence=req.confidence,
            feedback_text=req.feedback_text
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
