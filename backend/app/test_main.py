"""
Test Main - Minimal FastAPI app for testing ML models
No database required - just tests the core ML functionality
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional
import os

# Import ML models
from app.slm.flan_model import generate_answer
from app.slm.faq_chatbot import FAQChatbot
from app.slm.question_recommender import QuestionRecommender
from app.utils.confidence import compute_confidence

# Initialize FastAPI
app = FastAPI(
    title="HR SLM Chatbot - Test API",
    description="Minimal test API for ML models",
    version="1.0.0"
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize models lazily
_faq_chatbot = None
_question_recommender = None

def get_faq_chatbot():
    global _faq_chatbot
    if _faq_chatbot is None:
        _faq_chatbot = FAQChatbot()
    return _faq_chatbot

def get_question_recommender():
    global _question_recommender
    if _question_recommender is None:
        _question_recommender = QuestionRecommender()
    return _question_recommender


# ==================== Request/Response Models ====================

class ChatRequest(BaseModel):
    query: str
    context: Optional[str] = ""

class ChatResponse(BaseModel):
    answer: str
    confidence: float
    model: str
    checkpoint: str

class FAQRequest(BaseModel):
    question: str

class FAQResponse(BaseModel):
    answer: str
    confidence: float
    sources: List[str]
    intent: Optional[str] = None
    guardrail_triggered: bool = False
    model: str

class QuestionRequest(BaseModel):
    job_title: str
    skills: List[str] = []
    num_questions: int = 5
    categories: List[str] = ["technical", "behavioral"]

class GeneratedQuestion(BaseModel):
    question: str
    category: str
    difficulty: str
    skill: Optional[str] = None

class QuestionResponse(BaseModel):
    questions: List[GeneratedQuestion]
    job_title: str
    skills: List[str]
    model_used: str
    checkpoint: str


# ==================== Endpoints ====================

@app.get("/")
async def root():
    return {
        "message": "HR SLM Chatbot - Test API",
        "docs": "/docs",
        "endpoints": {
            "policy_chatbot": "/chat",
            "faq_chatbot": "/faq",
            "question_recommender": "/questions/generate"
        },
        "models": {
            "policy_chatbot": {
                "model": "FLAN-T5 (fine-tuned)",
                "checkpoint": "checkpoints/flan_finetuned/checkpoint-9500"
            },
            "faq_chatbot": {
                "model": "sentence-transformers/all-MiniLM-L6-v2",
                "checkpoint": "N/A (pre-trained)"
            },
            "question_recommender": {
                "model": "FLAN-T5 (fine-tuned)",
                "checkpoint": "checkpoints/question_gen_finetuned/"
            }
        }
    }


@app.get("/health")
async def health():
    return {"status": "healthy", "models_loaded": True}


# Policy Chatbot (HR Portal)
@app.post("/chat", response_model=ChatResponse)
async def policy_chat(request: ChatRequest):
    """
    HR Policy Chatbot - Ask questions about HR policies.
    Uses: FLAN-T5 fine-tuned (checkpoints/flan_finetuned/)
    """
    answer = generate_answer(request.query, request.context or "")
    confidence = compute_confidence(request.query, answer)
    
    return ChatResponse(
        answer=answer,
        confidence=confidence,
        model="flan-t5-finetuned",
        checkpoint="checkpoints/flan_finetuned/checkpoint-9500"
    )


# FAQ Chatbot (Candidate Portal)
@app.post("/faq", response_model=FAQResponse)
async def faq_chat(request: FAQRequest):
    """
    FAQ Chatbot - Answer candidate FAQs using semantic search.
    Uses: sentence-transformers/all-MiniLM-L6-v2
    """
    chatbot = get_faq_chatbot()
    result = chatbot.answer(request.question)
    
    return FAQResponse(
        answer=result.answer,
        confidence=result.confidence,
        sources=result.sources,
        intent=result.intent,
        guardrail_triggered=result.guardrail_triggered,
        model="sentence-transformers/all-MiniLM-L6-v2"
    )


# Question Recommender (HR Portal)
@app.post("/questions/generate", response_model=QuestionResponse)
async def generate_questions(request: QuestionRequest):
    """
    Generate interview questions based on job title and skills.
    Uses: FLAN-T5 fine-tuned (checkpoints/question_gen_finetuned/checkpoint-2110)
    
    Questions are focused on the candidate's KEY SKILLS.
    """
    recommender = get_question_recommender()
    
    generated = recommender.generate_questions(
        job_title=request.job_title,
        skills=request.skills,
        categories=request.categories,
        num_questions=request.num_questions
    )
    
    questions = [
        GeneratedQuestion(
            question=q.question,
            category=q.category,
            difficulty=q.difficulty,
            skill=q.focus_area if hasattr(q, 'focus_area') else None
        )
        for q in generated
    ]
    
    return QuestionResponse(
        questions=questions,
        job_title=request.job_title,
        skills=request.skills,
        model_used="flan-t5-question-gen",
        checkpoint="checkpoints/question_gen_finetuned/checkpoint-2110"
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
