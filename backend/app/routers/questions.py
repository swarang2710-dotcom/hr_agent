"""
Question Recommender API Router - For HR Portal

This router handles interview question generation using T5.
Uses a separate T5 model checkpoint from the FAQ chatbot.
"""
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime
import logging

from ..slm.question_recommender import QuestionRecommender, GeneratedQuestion

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/questions", tags=["Question Recommender"])

# Global question recommender instance
_question_recommender: Optional[QuestionRecommender] = None


def get_question_recommender() -> QuestionRecommender:
    """Get or initialize the question recommender singleton."""
    global _question_recommender
    if _question_recommender is None:
        _question_recommender = QuestionRecommender()
    return _question_recommender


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
    question: str
    category: str
    difficulty: str
    skill: Optional[str] = None


class GenerateQuestionsResponse(BaseModel):
    """Response model for question generation."""
    questions: List[GeneratedQuestionResponse]
    job_title: str
    skills: List[str]
    model_used: str
    generation_time_ms: float


class RateQuestionRequest(BaseModel):
    """Request for rating a generated question."""
    question: str
    rating: int = Field(..., ge=1, le=5)
    useful: bool
    feedback: Optional[str] = None
    job_title: Optional[str] = None


class QuestionTemplate(BaseModel):
    """Question template model."""
    id: str
    template: str
    category: str
    difficulty: str
    placeholders: List[str]


@router.post("/generate", response_model=GenerateQuestionsResponse)
async def generate_questions(request: GenerateQuestionsRequest):
    """
    Generate interview questions using the T5 model.
    
    This endpoint uses FLAN-T5 (separate from FAQ chatbot's sentence-transformers)
    to generate relevant interview questions based on job title and skills.
    """
    import time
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
        
        # Convert to response format
        questions = [
            GeneratedQuestionResponse(
                question=q.question,
                category=q.category,
                difficulty=q.difficulty,
                skill=q.skill
            )
            for q in generated
        ]
        
        generation_time = (time.time() - start_time) * 1000
        
        return GenerateQuestionsResponse(
            questions=questions,
            job_title=request.job_title,
            skills=request.skills,
            model_used=recommender.model_name,
            generation_time_ms=round(generation_time, 2)
        )
        
    except Exception as e:
        logger.error(f"Error generating questions: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to generate questions")


@router.get("/templates")
async def get_question_templates():
    """Get available question templates by category."""
    return {
        "templates": {
            "technical": [
                {
                    "id": "tech_1",
                    "template": "Explain your experience with {skill}.",
                    "difficulty": "easy",
                    "placeholders": ["skill"]
                },
                {
                    "id": "tech_2",
                    "template": "What are the best practices you follow when working with {skill}?",
                    "difficulty": "medium",
                    "placeholders": ["skill"]
                },
                {
                    "id": "tech_3",
                    "template": "How would you architect a system using {skill} for high scalability?",
                    "difficulty": "hard",
                    "placeholders": ["skill"]
                }
            ],
            "behavioral": [
                {
                    "id": "beh_1",
                    "template": "Tell me about a challenging project you worked on.",
                    "difficulty": "medium",
                    "placeholders": []
                },
                {
                    "id": "beh_2",
                    "template": "How do you handle disagreements with team members?",
                    "difficulty": "medium",
                    "placeholders": []
                },
                {
                    "id": "beh_3",
                    "template": "Describe a time when you had to learn something new quickly.",
                    "difficulty": "easy",
                    "placeholders": []
                }
            ],
            "scenario": [
                {
                    "id": "scen_1",
                    "template": "How would you debug a production issue affecting {skill} services?",
                    "difficulty": "hard",
                    "placeholders": ["skill"]
                },
                {
                    "id": "scen_2",
                    "template": "Design a solution for {scenario}.",
                    "difficulty": "hard",
                    "placeholders": ["scenario"]
                }
            ]
        }
    }


@router.get("/categories")
async def get_question_categories():
    """Get available question categories with descriptions."""
    return {
        "categories": [
            {
                "id": "technical",
                "name": "Technical Questions",
                "description": "Questions about specific technologies, tools, and technical concepts",
                "color": "blue"
            },
            {
                "id": "behavioral",
                "name": "Behavioral Questions",
                "description": "Questions about past experiences, soft skills, and work style",
                "color": "green"
            },
            {
                "id": "scenario",
                "name": "Scenario Questions",
                "description": "Hypothetical situations to assess problem-solving and decision making",
                "color": "purple"
            }
        ]
    }


@router.post("/rate")
async def rate_question(request: RateQuestionRequest):
    """
    Submit a rating for a generated question.
    
    This feedback helps improve the question generation model over time.
    """
    try:
        logger.info(
            f"Question Rating: rating={request.rating}, useful={request.useful}, "
            f"question='{request.question[:50]}...'"
        )
        
        # In production, store in database for model retraining
        return {
            "status": "success",
            "message": "Thank you for your feedback!"
        }
    except Exception as e:
        logger.error(f"Error rating question: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to submit rating")


@router.get("/by-skill/{skill}")
async def get_questions_by_skill(skill: str, num_questions: int = 5):
    """Get pre-generated questions for a specific skill."""
    try:
        recommender = get_question_recommender()
        
        generated = recommender.generate_questions(
            job_title="Software Engineer",
            skills=[skill],
            num_questions=num_questions,
            categories=["technical"]
        )
        
        return {
            "skill": skill,
            "questions": [
                {
                    "question": q.question,
                    "difficulty": q.difficulty
                }
                for q in generated
            ]
        }
    except Exception as e:
        logger.error(f"Error getting questions by skill: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get questions")


@router.get("/stats")
async def get_recommender_stats():
    """Get question recommender statistics."""
    recommender = get_question_recommender()
    
    return {
        "model_name": recommender.model_name,
        "checkpoint_path": str(recommender.checkpoint_path) if recommender.checkpoint_path else None,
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
