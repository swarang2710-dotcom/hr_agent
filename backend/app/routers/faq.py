"""
FAQ Chatbot API Router - For Candidate Portal

This router handles FAQ-related endpoints for the candidate portal.
Uses sentence-transformers for semantic search (NOT T5).
"""
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime
import logging

from ..slm.faq_chatbot import FAQChatbot, FAQResponse

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/faq", tags=["FAQ Chatbot"])

# Global FAQ chatbot instance
_faq_chatbot: Optional[FAQChatbot] = None


def get_faq_chatbot() -> FAQChatbot:
    """Get or initialize the FAQ chatbot singleton."""
    global _faq_chatbot
    if _faq_chatbot is None:
        _faq_chatbot = FAQChatbot()
    return _faq_chatbot


class FAQQuestion(BaseModel):
    """Request model for FAQ question."""
    question: str = Field(..., min_length=1, max_length=500, description="User's question")
    session_id: Optional[str] = Field(None, description="Session ID for tracking")


class FAQAnswerResponse(BaseModel):
    """Response model for FAQ answer."""
    answer: str
    confidence: float
    sources: List[str]
    is_hr_related: bool
    is_blocked: bool
    blocked_reason: Optional[str] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class AddFAQRequest(BaseModel):
    """Request model for adding a new FAQ."""
    question: str = Field(..., min_length=10)
    answer: str = Field(..., min_length=10)
    category: Optional[str] = None
    keywords: Optional[List[str]] = None


class FAQFeedbackRequest(BaseModel):
    """Request for providing feedback on an FAQ response."""
    question: str
    answer: str
    rating: int = Field(..., ge=1, le=5, description="Rating from 1-5")
    helpful: bool
    feedback_text: Optional[str] = None


@router.post("/ask", response_model=FAQAnswerResponse)
async def ask_faq(request: FAQQuestion):
    """
    Ask a question to the FAQ chatbot.
    
    This endpoint uses sentence-transformers (NOT T5) for semantic similarity
    to find the best matching FAQ.
    """
    try:
        chatbot = get_faq_chatbot()
        result: FAQResponse = chatbot.answer(request.question)
        
        return FAQAnswerResponse(
            answer=result.answer,
            confidence=result.confidence,
            sources=result.sources,
            is_hr_related=result.is_hr_related,
            is_blocked=result.is_blocked,
            blocked_reason=result.blocked_reason
        )
    except Exception as e:
        logger.error(f"Error in FAQ chatbot: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to process question")


@router.get("/categories")
async def get_faq_categories():
    """Get available FAQ categories."""
    return {
        "categories": [
            {
                "id": "company",
                "name": "Company Information",
                "description": "Questions about our company"
            },
            {
                "id": "interview",
                "name": "Interview Process",
                "description": "Questions about the interview process"
            },
            {
                "id": "benefits",
                "name": "Benefits & Perks",
                "description": "Questions about employee benefits"
            },
            {
                "id": "culture",
                "name": "Company Culture",
                "description": "Questions about work environment"
            },
            {
                "id": "hiring",
                "name": "Hiring Timeline",
                "description": "Questions about hiring process duration"
            },
            {
                "id": "remote",
                "name": "Remote Work",
                "description": "Questions about remote work policies"
            }
        ]
    }


@router.get("/popular")
async def get_popular_faqs():
    """Get list of popular/suggested FAQs."""
    return {
        "popular_questions": [
            "What is the interview process like?",
            "What benefits does the company offer?",
            "How long does the hiring process take?",
            "What should I wear to the interview?",
            "Do you offer remote work options?",
            "What is the company culture like?",
            "What skills are you looking for?",
            "How should I prepare for the interview?",
            "What happens after I submit my application?",
            "Do you offer relocation assistance?"
        ]
    }


@router.post("/feedback")
async def submit_faq_feedback(feedback: FAQFeedbackRequest):
    """
    Submit feedback on an FAQ response.
    
    This helps improve the FAQ system over time.
    """
    try:
        # Log feedback for analysis
        logger.info(
            f"FAQ Feedback: rating={feedback.rating}, helpful={feedback.helpful}, "
            f"question='{feedback.question[:50]}...'"
        )
        
        # In production, this would be stored in the database
        return {
            "status": "success",
            "message": "Thank you for your feedback!"
        }
    except Exception as e:
        logger.error(f"Error submitting feedback: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to submit feedback")


@router.post("/add", status_code=201)
async def add_faq(request: AddFAQRequest):
    """
    Add a new FAQ entry (HR Admin only).
    
    This updates the FAQ knowledge base with new question-answer pairs.
    """
    try:
        chatbot = get_faq_chatbot()
        
        chatbot.add_faq(
            question=request.question,
            answer=request.answer,
            category=request.category or "general",
            keywords=request.keywords or []
        )
        
        return {
            "status": "success",
            "message": "FAQ added successfully"
        }
    except Exception as e:
        logger.error(f"Error adding FAQ: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to add FAQ")


@router.get("/stats")
async def get_faq_stats():
    """Get FAQ system statistics."""
    chatbot = get_faq_chatbot()
    
    return {
        "total_faqs": len(chatbot.faqs),
        "model": "sentence-transformers/all-MiniLM-L6-v2",
        "embedding_dimension": 384,
        "index_type": "FAISS",
        "status": "healthy"
    }


@router.get("/health")
async def faq_health_check():
    """Health check for FAQ chatbot service."""
    try:
        chatbot = get_faq_chatbot()
        return {
            "status": "healthy",
            "model_loaded": chatbot.model is not None,
            "faqs_count": len(chatbot.faqs),
            "timestamp": datetime.utcnow().isoformat()
        }
    except Exception as e:
        return {
            "status": "unhealthy",
            "error": str(e),
            "timestamp": datetime.utcnow().isoformat()
        }
