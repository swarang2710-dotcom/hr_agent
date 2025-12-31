"""
Question Recommender API Router - For HR Portal

This router handles interview question generation using T5.
Uses a SEPARATE T5 model checkpoint from the FAQ/Policy chatbot.

Model Checkpoint: checkpoints/question_gen_finetuned/
(Different from Policy Chatbot which uses: checkpoints/flan_finetuned/)

All queries and responses are logged for self-learning and model improvement.
"""
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
import logging
import time

from app.config.database import get_async_db
from app.slm.question_recommender import QuestionRecommender, GeneratedQuestion
from app.models.database_models import QuestionRecommenderLog, QuestionRecommenderFeedback

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/questions", tags=["Question Recommender"])

# Global question recommender instance
_question_recommender: Optional[QuestionRecommender] = None

# Model checkpoint path - DIFFERENT from policy chatbot
# Updated to use the latest retrained checkpoint (Dec 31, 2025)
MODEL_CHECKPOINT = "checkpoints/question_gen_finetuned/checkpoint-2110"


def get_question_recommender() -> QuestionRecommender:
    """Get or initialize the question recommender singleton."""
    global _question_recommender
    if _question_recommender is None:
        _question_recommender = QuestionRecommender()
    return _question_recommender


# ==================== Request/Response Models ====================

class GenerateQuestionsRequest(BaseModel):
    """Request model for generating interview questions."""
    job_title: str = Field(..., min_length=2, max_length=100)
    skills: List[str] = Field(default_factory=list, max_items=20)
    num_questions: int = Field(default=5, ge=1, le=20)
    categories: List[str] = Field(
        default_factory=lambda: ["technical", "behavioral"],
        description="Question categories: technical, behavioral, scenario"
    )
    difficulty: Optional[str] = Field(
        default=None,
        description="Preferred difficulty: easy, medium, hard"
    )


class GeneratedQuestionResponse(BaseModel):
    """Response model for a single generated question."""
    id: Optional[int] = None  # Log ID for feedback reference
    question: str
    category: str
    difficulty: str
    skill: Optional[str] = None


class GenerateQuestionsResponse(BaseModel):
    """Response model for question generation."""
    log_id: int  # For feedback reference
    questions: List[GeneratedQuestionResponse]
    job_title: str
    skills: List[str]
    model_used: str
    model_checkpoint: str
    generation_time_ms: float


class ThumbsFeedbackRequest(BaseModel):
    """Request for thumbs up/down feedback on a question."""
    log_id: Optional[int] = None  # Reference to the generation log
    question_text: str
    job_title: Optional[str] = None
    category: Optional[str] = None
    skill: Optional[str] = None
    thumbs_up: bool  # TRUE = thumbs up (good), FALSE = thumbs down (bad)
    feedback_text: Optional[str] = None  # Optional detailed feedback


class FeedbackResponse(BaseModel):
    """Response for feedback submission."""
    status: str
    message: str
    feedback_id: int


# ==================== Main Endpoints ====================

@router.post("/generate", response_model=GenerateQuestionsResponse)
async def generate_questions(
    request: GenerateQuestionsRequest,
    db: AsyncSession = Depends(get_async_db)
):
    """
    Generate interview questions using the T5 model.
    
    This endpoint uses FLAN-T5 fine-tuned for question generation.
    Checkpoint: checkpoints/question_gen_finetuned/
    
    All queries and responses are logged for self-learning.
    Use the returned log_id to submit feedback.
    """
    start_time = time.time()
    
    try:
        recommender = get_question_recommender()
        
        # Validate categories
        valid_categories = {"technical", "behavioral", "scenario"}
        categories = [c for c in request.categories if c in valid_categories]
        if not categories:
            categories = ["technical", "behavioral"]
        
        # Generate questions
        generated = recommender.generate_questions(
            job_title=request.job_title,
            skills=request.skills,
            num_questions=request.num_questions,
            categories=categories
        )
        
        generation_time = (time.time() - start_time) * 1000
        
        # Convert to response format
        questions_data = [
            {
                "question": q.question,
                "category": q.category,
                "difficulty": q.difficulty,
                "skill": getattr(q, 'skill', None) or (request.skills[0] if request.skills else None)
            }
            for q in generated
        ]
        
        # LOG to database for self-learning
        log_entry = QuestionRecommenderLog(
            job_title=request.job_title,
            skills=request.skills,
            num_questions_requested=request.num_questions,
            categories=categories,
            generated_questions=questions_data,
            model_checkpoint=MODEL_CHECKPOINT,
            generation_time_ms=round(generation_time, 2)
        )
        db.add(log_entry)
        await db.commit()
        await db.refresh(log_entry)
        
        logger.info(f"Generated {len(generated)} questions for '{request.job_title}' - Log ID: {log_entry.id}")
        
        questions_response = [
            GeneratedQuestionResponse(
                id=log_entry.id,
                question=q["question"],
                category=q["category"],
                difficulty=q["difficulty"],
                skill=q.get("skill")
            )
            for q in questions_data
        ]
        
        return GenerateQuestionsResponse(
            log_id=log_entry.id,
            questions=questions_response,
            job_title=request.job_title,
            skills=request.skills,
            model_used="flan-t5-small-question-gen",
            model_checkpoint=MODEL_CHECKPOINT,
            generation_time_ms=round(generation_time, 2)
        )
        
    except Exception as e:
        logger.error(f"Error generating questions: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to generate questions")


@router.post("/feedback/thumbs", response_model=FeedbackResponse)
async def submit_thumbs_feedback(
    request: ThumbsFeedbackRequest,
    db: AsyncSession = Depends(get_async_db)
):
    """
    Submit thumbs up/down feedback for a generated question.
    
    This feedback is used for:
    - Self-learning and model improvement
    - Collecting training data for fine-tuning
    - Quality metrics tracking
    
    Args:
        thumbs_up: True for 👍 (good question), False for 👎 (bad question)
    """
    try:
        feedback = QuestionRecommenderFeedback(
            log_id=request.log_id,
            question_text=request.question_text,
            job_title=request.job_title,
            category=request.category,
            skill=request.skill,
            thumbs_up=request.thumbs_up,
            feedback_text=request.feedback_text
        )
        db.add(feedback)
        await db.commit()
        await db.refresh(feedback)
        
        feedback_type = "👍 Thumbs Up" if request.thumbs_up else "👎 Thumbs Down"
        logger.info(f"Question Feedback: {feedback_type} for '{request.question_text[:50]}...'")
        
        return FeedbackResponse(
            status="success",
            message=f"Thank you for your feedback! ({feedback_type})",
            feedback_id=feedback.id
        )
        
    except Exception as e:
        logger.error(f"Error submitting feedback: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to submit feedback")


@router.get("/feedback/stats")
async def get_feedback_stats(
    db: AsyncSession = Depends(get_async_db)
):
    """Get feedback statistics for the question recommender."""
    from sqlalchemy import select, func
    
    try:
        # Total feedback count
        total_result = await db.execute(
            select(func.count(QuestionRecommenderFeedback.id))
        )
        total_count = total_result.scalar() or 0
        
        # Thumbs up count
        thumbs_up_result = await db.execute(
            select(func.count(QuestionRecommenderFeedback.id))
            .where(QuestionRecommenderFeedback.thumbs_up == True)
        )
        thumbs_up_count = thumbs_up_result.scalar() or 0
        
        # Thumbs down count
        thumbs_down_count = total_count - thumbs_up_count
        
        # Calculate approval rate
        approval_rate = (thumbs_up_count / total_count * 100) if total_count > 0 else 0
        
        return {
            "total_feedback": total_count,
            "thumbs_up": thumbs_up_count,
            "thumbs_down": thumbs_down_count,
            "approval_rate": round(approval_rate, 2),
            "model_checkpoint": MODEL_CHECKPOINT
        }
        
    except Exception as e:
        logger.error(f"Error getting feedback stats: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get feedback stats")


@router.get("/logs/recent")
async def get_recent_logs(
    limit: int = 20,
    db: AsyncSession = Depends(get_async_db)
):
    """Get recent question generation logs for review."""
    from sqlalchemy import select
    
    try:
        result = await db.execute(
            select(QuestionRecommenderLog)
            .order_by(QuestionRecommenderLog.created_at.desc())
            .limit(limit)
        )
        logs = result.scalars().all()
        
        return {
            "logs": [
                {
                    "id": log.id,
                    "job_title": log.job_title,
                    "skills": log.skills,
                    "num_questions": len(log.generated_questions),
                    "generation_time_ms": log.generation_time_ms,
                    "created_at": log.created_at.isoformat()
                }
                for log in logs
            ]
        }
        
    except Exception as e:
        logger.error(f"Error getting logs: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get logs")


# ==================== Utility Endpoints ====================

@router.get("/templates")
async def get_question_templates():
    """Get available question templates by category."""
    return {
        "templates": {
            "technical": [
                {"id": "tech_1", "template": "Explain your experience with {skill}.", "difficulty": "easy"},
                {"id": "tech_2", "template": "What best practices do you follow with {skill}?", "difficulty": "medium"},
                {"id": "tech_3", "template": "How would you architect a system using {skill}?", "difficulty": "hard"}
            ],
            "behavioral": [
                {"id": "beh_1", "template": "Tell me about a challenging project.", "difficulty": "medium"},
                {"id": "beh_2", "template": "How do you handle disagreements?", "difficulty": "medium"},
                {"id": "beh_3", "template": "Describe learning something new quickly.", "difficulty": "easy"}
            ],
            "scenario": [
                {"id": "scen_1", "template": "How would you handle a production bug?", "difficulty": "medium"},
                {"id": "scen_2", "template": "What if requirements changed mid-project?", "difficulty": "medium"},
                {"id": "scen_3", "template": "How would you mentor a junior developer?", "difficulty": "easy"}
            ]
        }
    }


@router.get("/categories")
async def get_question_categories():
    """Get available question categories."""
    return {
        "categories": [
            {"id": "technical", "name": "Technical Questions", "color": "blue"},
            {"id": "behavioral", "name": "Behavioral Questions", "color": "green"},
            {"id": "scenario", "name": "Scenario Questions", "color": "purple"}
        ]
    }


@router.get("/stats")
async def get_recommender_stats():
    """Get question recommender model statistics."""
    recommender = get_question_recommender()
    
    return {
        "model_name": recommender.model_name,
        "model_checkpoint": MODEL_CHECKPOINT,
        "device": str(recommender.device),
        "is_loaded": recommender.model is not None,
        "status": "healthy" if recommender.model else "fallback_mode"
    }


@router.get("/health")
async def question_recommender_health():
    """Health check for question recommender service."""
    try:
        recommender = get_question_recommender()
        return {
            "status": "healthy",
            "model": "Question Recommender (FLAN-T5)",
            "checkpoint": MODEL_CHECKPOINT,
            "model_loaded": recommender.model is not None,
            "device": str(recommender.device),
            "timestamp": datetime.utcnow().isoformat()
        }
    except Exception as e:
        return {
            "status": "unhealthy",
            "error": str(e),
            "timestamp": datetime.utcnow().isoformat()
        }
