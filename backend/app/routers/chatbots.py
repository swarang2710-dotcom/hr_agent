"""
FAQ & Policy Chatbot API Routers - For Candidate and HR Portals

TWO SEPARATE CHATBOTS with DIFFERENT models:

1. FAQ Chatbot (Candidate Portal):
   - Model: sentence-transformers/all-MiniLM-L6-v2
   - Purpose: Semantic search for FAQ matching
   - Logged to: faq_chatbot_logs

2. Policy Chatbot (HR Portal):
   - Model: FLAN-T5 (checkpoints/flan_finetuned/)
   - Purpose: HR policy Q&A generation
   - Logged to: policy_chatbot_logs

All queries and responses are logged for self-learning.
Thumbs up/down feedback is collected for model improvement.
"""
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
import logging
import time

from app.config.database import get_async_db
from app.slm.faq_chatbot import FAQChatbot, FAQResponse
from app.slm.flan_model import generate_answer
from app.utils.confidence import compute_confidence
from app.models.database_models import (
    FAQChatbotLog, FAQChatbotFeedback,
    PolicyChatbotLog, PolicyChatbotFeedback
)

logger = logging.getLogger(__name__)


# ==================== FAQ Chatbot Router (Candidate Portal) ====================
# Model: sentence-transformers/all-MiniLM-L6-v2

faq_router = APIRouter(prefix="/faq", tags=["FAQ Chatbot (Candidate Portal)"])

# Global FAQ chatbot instance
_faq_chatbot: Optional[FAQChatbot] = None

FAQ_MODEL = "sentence-transformers/all-MiniLM-L6-v2"


def get_faq_chatbot() -> FAQChatbot:
    """Get or initialize the FAQ chatbot singleton."""
    global _faq_chatbot
    if _faq_chatbot is None:
        _faq_chatbot = FAQChatbot()
    return _faq_chatbot


class FAQQuestionRequest(BaseModel):
    """Request model for FAQ question."""
    question: str = Field(..., min_length=1, max_length=500)
    session_id: Optional[str] = None


class FAQAnswerResponse(BaseModel):
    """Response model for FAQ answer."""
    log_id: int  # For feedback reference
    answer: str
    confidence: float
    sources: List[str]
    is_hr_related: bool
    is_blocked: bool
    blocked_reason: Optional[str] = None
    model_used: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class FAQThumbsFeedbackRequest(BaseModel):
    """Request for thumbs up/down feedback."""
    log_id: Optional[int] = None
    query: str
    response: str
    thumbs_up: bool  # TRUE = 👍, FALSE = 👎
    feedback_text: Optional[str] = None


@faq_router.post("/ask", response_model=FAQAnswerResponse)
async def ask_faq(
    request: FAQQuestionRequest,
    db: AsyncSession = Depends(get_async_db)
):
    """
    Ask a question to the FAQ chatbot.
    
    Model: sentence-transformers/all-MiniLM-L6-v2
    Uses semantic similarity to find the best matching FAQ.
    
    All queries are logged for self-learning.
    Use the returned log_id to submit feedback.
    """
    try:
        chatbot = get_faq_chatbot()
        result: FAQResponse = chatbot.answer(request.question)
        
        # LOG to database for self-learning
        log_entry = FAQChatbotLog(
            session_id=request.session_id,
            query=request.question,
            response=result.answer,
            confidence=result.confidence,
            sources=result.sources,
            is_hr_related=result.is_hr_related,
            is_blocked=result.is_blocked,
            model_used=FAQ_MODEL
        )
        db.add(log_entry)
        await db.commit()
        await db.refresh(log_entry)
        
        logger.info(f"FAQ Query logged - ID: {log_entry.id}, Confidence: {result.confidence:.2f}")
        
        return FAQAnswerResponse(
            log_id=log_entry.id,
            answer=result.answer,
            confidence=result.confidence,
            sources=result.sources,
            is_hr_related=result.is_hr_related,
            is_blocked=result.is_blocked,
            blocked_reason=result.blocked_reason,
            model_used=FAQ_MODEL
        )
    except Exception as e:
        logger.error(f"Error in FAQ chatbot: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to process question")


@faq_router.post("/feedback/thumbs")
async def submit_faq_thumbs_feedback(
    request: FAQThumbsFeedbackRequest,
    db: AsyncSession = Depends(get_async_db)
):
    """
    Submit thumbs up/down feedback for an FAQ response.
    
    This feedback helps improve the FAQ matching over time.
    """
    try:
        feedback = FAQChatbotFeedback(
            log_id=request.log_id,
            query=request.query,
            response=request.response,
            thumbs_up=request.thumbs_up,
            feedback_text=request.feedback_text
        )
        db.add(feedback)
        await db.commit()
        await db.refresh(feedback)
        
        feedback_type = "👍 Thumbs Up" if request.thumbs_up else "👎 Thumbs Down"
        logger.info(f"FAQ Feedback: {feedback_type}")
        
        return {
            "status": "success",
            "message": f"Thank you for your feedback! ({feedback_type})",
            "feedback_id": feedback.id
        }
    except Exception as e:
        logger.error(f"Error submitting FAQ feedback: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to submit feedback")


@faq_router.get("/feedback/stats")
async def get_faq_feedback_stats(db: AsyncSession = Depends(get_async_db)):
    """Get FAQ chatbot feedback statistics."""
    from sqlalchemy import select, func
    
    try:
        total = await db.execute(select(func.count(FAQChatbotFeedback.id)))
        total_count = total.scalar() or 0
        
        thumbs_up = await db.execute(
            select(func.count(FAQChatbotFeedback.id))
            .where(FAQChatbotFeedback.thumbs_up == True)
        )
        thumbs_up_count = thumbs_up.scalar() or 0
        
        return {
            "total_feedback": total_count,
            "thumbs_up": thumbs_up_count,
            "thumbs_down": total_count - thumbs_up_count,
            "approval_rate": round((thumbs_up_count / total_count * 100), 2) if total_count > 0 else 0,
            "model": FAQ_MODEL
        }
    except Exception as e:
        logger.error(f"Error getting FAQ stats: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get stats")


@faq_router.get("/categories")
async def get_faq_categories():
    """Get available FAQ categories."""
    return {
        "categories": [
            {"id": "company", "name": "Company Information"},
            {"id": "interview", "name": "Interview Process"},
            {"id": "benefits", "name": "Benefits & Perks"},
            {"id": "culture", "name": "Company Culture"},
            {"id": "hiring", "name": "Hiring Timeline"},
            {"id": "remote", "name": "Remote Work"}
        ]
    }


@faq_router.get("/health")
async def faq_health():
    """FAQ Chatbot health check."""
    return {
        "status": "healthy",
        "model": "FAQ Chatbot (Sentence Transformers)",
        "model_name": FAQ_MODEL,
        "checkpoint": "N/A (pre-trained embeddings)",
        "timestamp": datetime.utcnow().isoformat()
    }


# ==================== Policy Chatbot Router (HR Portal) ====================
# Model: FLAN-T5 (checkpoints/flan_finetuned/)

policy_router = APIRouter(prefix="/chat", tags=["Policy Chatbot (HR Portal)"])

POLICY_MODEL_CHECKPOINT = "checkpoints/flan_finetuned/"


class PolicyChatRequest(BaseModel):
    """Request model for policy chatbot."""
    query: str = Field(..., min_length=1, max_length=1000)
    context: Optional[str] = ""
    session_id: Optional[str] = None


class PolicyChatResponse(BaseModel):
    """Response model for policy chatbot."""
    log_id: int  # For feedback reference
    answer: str
    confidence: float
    model: str
    model_checkpoint: str


class PolicyThumbsFeedbackRequest(BaseModel):
    """Request for thumbs up/down feedback."""
    log_id: Optional[int] = None
    query: str
    response: str
    thumbs_up: bool  # TRUE = 👍, FALSE = 👎
    feedback_text: Optional[str] = None


@policy_router.post("/", response_model=PolicyChatResponse)
async def policy_chat(
    request: PolicyChatRequest,
    db: AsyncSession = Depends(get_async_db)
):
    """
    Ask the HR Policy Chatbot a question.
    
    Model: FLAN-T5 (fine-tuned)
    Checkpoint: checkpoints/flan_finetuned/
    
    All queries are logged for self-learning.
    """
    start_time = time.time()
    
    try:
        answer = generate_answer(request.query, request.context)
        confidence = compute_confidence(request.query, answer)
        response_time = (time.time() - start_time) * 1000
        
        # LOG to database for self-learning
        log_entry = PolicyChatbotLog(
            session_id=request.session_id,
            query=request.query,
            response=answer,
            confidence=confidence,
            model_checkpoint=POLICY_MODEL_CHECKPOINT,
            response_time_ms=round(response_time, 2)
        )
        db.add(log_entry)
        await db.commit()
        await db.refresh(log_entry)
        
        logger.info(f"Policy Chat logged - ID: {log_entry.id}, Confidence: {confidence:.2f}")
        
        return PolicyChatResponse(
            log_id=log_entry.id,
            answer=answer,
            confidence=confidence,
            model="flan-t5-finetuned",
            model_checkpoint=POLICY_MODEL_CHECKPOINT
        )
    except Exception as e:
        logger.error(f"Error in policy chatbot: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to process query")


@policy_router.post("/query", response_model=PolicyChatResponse)
async def policy_chat_query(
    request: PolicyChatRequest,
    db: AsyncSession = Depends(get_async_db)
):
    """
    Simple query endpoint for the HR Policy Chatbot.
    
    Same as /chat but with simpler semantics.
    """
    return await policy_chat(request, db)


@policy_router.post("/feedback/thumbs")
async def submit_policy_thumbs_feedback(
    request: PolicyThumbsFeedbackRequest,
    db: AsyncSession = Depends(get_async_db)
):
    """
    Submit thumbs up/down feedback for a policy chatbot response.
    
    This feedback is used for:
    - Self-learning and model improvement
    - Collecting training data for fine-tuning
    - Quality metrics tracking
    """
    try:
        feedback = PolicyChatbotFeedback(
            log_id=request.log_id,
            query=request.query,
            response=request.response,
            thumbs_up=request.thumbs_up,
            feedback_text=request.feedback_text
        )
        db.add(feedback)
        await db.commit()
        await db.refresh(feedback)
        
        feedback_type = "👍 Thumbs Up" if request.thumbs_up else "👎 Thumbs Down"
        logger.info(f"Policy Feedback: {feedback_type}")
        
        return {
            "status": "success",
            "message": f"Thank you for your feedback! ({feedback_type})",
            "feedback_id": feedback.id
        }
    except Exception as e:
        logger.error(f"Error submitting policy feedback: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to submit feedback")


@policy_router.get("/feedback/stats")
async def get_policy_feedback_stats(db: AsyncSession = Depends(get_async_db)):
    """Get Policy Chatbot feedback statistics."""
    from sqlalchemy import select, func
    
    try:
        total = await db.execute(select(func.count(PolicyChatbotFeedback.id)))
        total_count = total.scalar() or 0
        
        thumbs_up = await db.execute(
            select(func.count(PolicyChatbotFeedback.id))
            .where(PolicyChatbotFeedback.thumbs_up == True)
        )
        thumbs_up_count = thumbs_up.scalar() or 0
        
        return {
            "total_feedback": total_count,
            "thumbs_up": thumbs_up_count,
            "thumbs_down": total_count - thumbs_up_count,
            "approval_rate": round((thumbs_up_count / total_count * 100), 2) if total_count > 0 else 0,
            "model_checkpoint": POLICY_MODEL_CHECKPOINT
        }
    except Exception as e:
        logger.error(f"Error getting policy stats: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get stats")


@policy_router.get("/logs/recent")
async def get_recent_policy_logs(
    limit: int = 20,
    db: AsyncSession = Depends(get_async_db)
):
    """Get recent policy chatbot logs for review."""
    from sqlalchemy import select
    
    try:
        result = await db.execute(
            select(PolicyChatbotLog)
            .order_by(PolicyChatbotLog.created_at.desc())
            .limit(limit)
        )
        logs = result.scalars().all()
        
        return {
            "logs": [
                {
                    "id": log.id,
                    "query": log.query[:100] + "..." if len(log.query) > 100 else log.query,
                    "response": log.response[:100] + "..." if len(log.response) > 100 else log.response,
                    "confidence": log.confidence,
                    "response_time_ms": log.response_time_ms,
                    "created_at": log.created_at.isoformat()
                }
                for log in logs
            ]
        }
    except Exception as e:
        logger.error(f"Error getting logs: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get logs")


@policy_router.get("/health")
async def policy_health():
    """Policy Chatbot health check."""
    return {
        "status": "healthy",
        "model": "Policy Chatbot (FLAN-T5)",
        "model_checkpoint": POLICY_MODEL_CHECKPOINT,
        "note": "DIFFERENT from Question Recommender (uses question_gen_finetuned/)",
        "timestamp": datetime.utcnow().isoformat()
    }
