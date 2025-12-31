"""
Feedback API Router - Database Integrated

Provides endpoints for collecting user feedback on various system components.
"""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession

from app.config.database import get_async_db
from app.services.recruitment_service import RecruitmentService
from app.utils.logging_config import get_recruitment_logger

logger = get_recruitment_logger()

router = APIRouter(prefix="/feedback", tags=["feedback"])


class ChatFeedbackRequest(BaseModel):
    """Request model for chat feedback."""
    query: str
    answer: str
    confidence: Optional[float] = None
    rating: int  # 1-5 scale
    feedback_text: Optional[str] = None
    session_id: Optional[str] = None


class ScreeningFeedbackRequest(BaseModel):
    """Request model for screening feedback."""
    candidate_id: str
    rating: int  # 1-5 scale
    feedback_type: str = "fit_analysis"  # fit_analysis, questions, recommendation
    feedback_text: Optional[str] = None
    is_correct: Optional[bool] = None
    actual_outcome: Optional[str] = None


class QuestionFeedbackRequest(BaseModel):
    """Request model for interview question feedback."""
    candidate_id: Optional[str] = None
    question_text: str
    question_type: str  # technical, scenario, behavioral
    skill_focus: Optional[str] = None
    rating: int  # 1-5 scale
    is_relevant: Optional[bool] = None
    is_appropriate_difficulty: Optional[bool] = None
    feedback_text: Optional[str] = None
    suggested_improvement: Optional[str] = None


@router.post("/chat")
async def submit_chat_feedback(
    req: ChatFeedbackRequest,
    db: AsyncSession = Depends(get_async_db)
):
    """
    Submit feedback for a chat response.
    
    Feedback is used for:
    - Active learning: Low-rated responses are collected for model improvement
    - Analytics: Track chatbot performance over time
    - Quality assurance: Identify areas needing improvement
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
        logger.info(f"Chat feedback recorded: rating={req.rating}")
        return result
    except Exception as e:
        logger.error(f"Chat feedback submission failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/screening")
async def submit_screening_feedback(
    req: ScreeningFeedbackRequest,
    db: AsyncSession = Depends(get_async_db)
):
    """
    Submit feedback for a screening result.
    
    Feedback is used to:
    - Validate AI screening accuracy
    - Improve fit analysis model
    - Track actual hiring outcomes
    """
    try:
        service = RecruitmentService(db)
        result = await service.submit_screening_feedback(
            candidate_id=req.candidate_id,
            feedback_type=req.feedback_type,
            rating=req.rating,
            feedback_text=req.feedback_text,
            is_correct=req.is_correct
        )
        logger.info(f"Screening feedback recorded for candidate {req.candidate_id}")
        return result
    except Exception as e:
        logger.error(f"Screening feedback submission failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/questions")
async def submit_question_feedback(
    req: QuestionFeedbackRequest,
    db: AsyncSession = Depends(get_async_db)
):
    """
    Submit feedback for generated interview questions.
    
    Feedback is used to:
    - Improve question generation model
    - Track question quality and relevance
    - Identify common issues with generated questions
    """
    try:
        from app.repositories.recruitment_repository import FeedbackRepository
        
        repo = FeedbackRepository(db)
        feedback = await repo.create_question_feedback(
            candidate_id=req.candidate_id if req.candidate_id else None,
            question_text=req.question_text,
            question_type=req.question_type,
            skill_focus=req.skill_focus,
            rating=req.rating,
            is_relevant=req.is_relevant,
            is_appropriate_difficulty=req.is_appropriate_difficulty,
            feedback_text=req.feedback_text,
            suggested_improvement=req.suggested_improvement
        )
        await db.commit()
        
        logger.info(f"Question feedback recorded: rating={req.rating}")
        return {"id": feedback.id, "status": "recorded"}
    except Exception as e:
        logger.error(f"Question feedback submission failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/stats")
async def get_feedback_stats(
    db: AsyncSession = Depends(get_async_db)
):
    """
    Get feedback statistics.
    
    Returns aggregated feedback data for analytics.
    """
    try:
        from app.repositories.recruitment_repository import FeedbackRepository
        
        repo = FeedbackRepository(db)
        accuracy = await repo.get_screening_accuracy()
        
        return {
            "screening_accuracy": accuracy,
            "status": "ok"
        }
    except Exception as e:
        logger.error(f"Feedback stats retrieval failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))
