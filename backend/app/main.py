"""
HR Chatbot & Recruitment Screening System - Main Application

FastAPI application with:
- Fine-tuned SLM chatbots for HR queries (Policy + FAQ)
- End-to-end recruitment screening pipeline
- Database persistence with async support
- Feedback collection (thumbs up/down) for model self-learning

THREE AI MODULES with SEPARATE MODELS:
1. FAQ Chatbot (Candidate Portal)
   - Model: sentence-transformers/all-MiniLM-L6-v2
   - Logs to: faq_chatbot_logs
   
2. Policy Chatbot (HR Portal)
   - Model: FLAN-T5 (checkpoints/flan_finetuned/)
   - Logs to: policy_chatbot_logs

3. Question Recommender (HR Portal)
   - Model: FLAN-T5 (checkpoints/question_gen_finetuned/)
   - Logs to: question_recommender_logs
"""
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

# Database-integrated routers with logging and feedback
from app.routers.chatbots import faq_router, policy_router  # FAQ + Policy chatbots with thumbs
from app.routers.questions_v2 import router as questions_router  # Question recommender with thumbs
from app.routers.feedback_db import router as feedback_router
from app.routers.recruitment_db import router as recruitment_router
from app.config.database import init_db, close_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager for startup/shutdown."""
    # Startup: Initialize database
    print("🚀 Starting HR Recruitment System...")
    await init_db()
    print("✅ Database initialized")
    
    yield  # Application runs here
    
    # Shutdown: Close database connections
    print("🛑 Shutting down...")
    await close_db()
    print("✅ Database connections closed")


app = FastAPI(
    title="HR Chatbot & Recruitment Screening System",
    description="""
    AI-powered HR system with:
    - Fine-tuned SLM chatbot for HR queries
    - End-to-end recruitment screening pipeline
    - Resume parsing (PDF/DOCX with OCR fallback)
    - Skill extraction and normalization
    - JD matching with semantic similarity
    - Candidate fit analysis with explainable rationale
    - Interview question generation
    - RAG-based candidate chatbot with guardrails
    - Feedback collection for model improvement
    - Database persistence for all data
    """,
    version="1.0.0",
    lifespan=lifespan
)

# CORS middleware for frontend integration
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://localhost:5173",
        "http://127.0.0.1:3000",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers with prefixes
# Each router logs queries to DB and supports thumbs up/down feedback
app.include_router(policy_router, prefix="/api", tags=["Policy Chatbot (HR Portal)"])
app.include_router(feedback_router, prefix="/api", tags=["Feedback"])
app.include_router(recruitment_router, prefix="/api", tags=["Recruitment"])
app.include_router(faq_router, prefix="/api", tags=["FAQ Chatbot (Candidate Portal)"])
app.include_router(questions_router, prefix="/api", tags=["Question Recommender (HR Portal)"])


@app.get("/api/health")
async def health():
    """Global health check endpoint."""
    return {
        "status": "ok",
        "portals": {
            "hr_portal": {
                "path": "/hr",
                "features": ["screening", "jobs", "candidates", "questions", "chatbot", "analytics"]
            },
            "candidate_portal": {
                "path": "/candidate",
                "features": ["faq_chatbot"]
            }
        },
        "services": {
            "policy_chatbot": "available",
            "faq_chatbot": "available",
            "question_recommender": "available",
            "feedback": "available",
            "recruitment": "available",
            "database": "available"
        },
        "models": {
            "faq_chatbot": {
                "model": "sentence-transformers/all-MiniLM-L6-v2",
                "checkpoint": "N/A (pre-trained)",
                "logs_to": "faq_chatbot_logs"
            },
            "policy_chatbot": {
                "model": "google/flan-t5-small (fine-tuned)",
                "checkpoint": "checkpoints/flan_finetuned/",
                "logs_to": "policy_chatbot_logs"
            },
            "question_recommender": {
                "model": "google/flan-t5-small (fine-tuned)",
                "checkpoint": "checkpoints/question_gen_finetuned/",
                "logs_to": "question_recommender_logs"
            }
        },
        "feedback": {
            "enabled": True,
            "types": ["thumbs_up", "thumbs_down"],
            "endpoints": [
                "/api/faq/feedback/thumbs",
                "/api/chat/feedback/thumbs",
                "/api/questions/feedback/thumbs"
            ]
        }
    }


@app.get("/api")
async def api_root():
    """API root endpoint with information."""
    return {
        "name": "HR Chatbot & Recruitment Screening API",
        "version": "1.0.0",
        "docs": "/docs",
        "portals": {
            "hr": "/hr - Full access (screening, jobs, candidates, questions, analytics)",
            "candidate": "/candidate - FAQ Chatbot only"
        },
        "endpoints": {
            "policy_chatbot": "/api/chat (HR Portal - logs + thumbs feedback)",
            "faq_chatbot": "/api/faq (Candidate Portal - logs + thumbs feedback)",
            "questions": "/api/questions (HR Portal - logs + thumbs feedback)",
            "feedback": "/api/feedback",
            "recruitment": "/api/recruitment"
        },
        "models": {
            "faq_chatbot": {
                "architecture": "sentence-transformers",
                "model": "all-MiniLM-L6-v2",
                "checkpoint": "N/A (pre-trained embeddings)",
                "purpose": "FAQ semantic search for candidates",
                "logs_to": "faq_chatbot_logs table"
            },
            "policy_chatbot": {
                "architecture": "T5",
                "model": "flan-t5-small (fine-tuned)",
                "checkpoint": "checkpoints/flan_finetuned/",
                "purpose": "HR policy Q&A for HR team",
                "logs_to": "policy_chatbot_logs table"
            },
            "question_recommender": {
                "architecture": "T5",
                "model": "flan-t5-small (fine-tuned)",
                "checkpoint": "checkpoints/question_gen_finetuned/",
                "purpose": "Interview question generation for HR",
                "logs_to": "question_recommender_logs table"
            }
        },
        "self_learning": {
            "enabled": True,
            "mechanism": "thumbs up/down feedback",
            "description": "All queries/responses logged for future fine-tuning"
        }
    }


@app.get("/")
async def root():
    """Root endpoint - redirect info for frontend."""
    return {
        "message": "HR Recruitment System API",
        "api_docs": "/docs",
        "frontend": "http://localhost:3000"
    }
