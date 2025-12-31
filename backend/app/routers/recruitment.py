"""
Recruitment API Router

RESTful API endpoints for the recruitment screening system.
"""
from fastapi import APIRouter, UploadFile, File, Form, HTTPException, Query
from fastapi.responses import JSONResponse
from typing import Optional, List
from pydantic import BaseModel
import base64

from app.recruitment.agent import get_recruitment_agent
from app.recruitment.schemas import (
    ExtractedResume,
    JDRequirements,
    FitAnalysisResult,
    InterviewQuestionSet,
    Candidate,
    CandidateStatus,
    ChatbotResponse,
    ScreeningResponse,
)
from app.utils.logging_config import get_recruitment_logger

logger = get_recruitment_logger()

router = APIRouter(prefix="/recruitment", tags=["recruitment"])


# ==================== Request/Response Models ====================

class JDSubmitRequest(BaseModel):
    """Request model for job description submission."""
    job_title: str
    description_text: str
    department: Optional[str] = None


class JDResponse(BaseModel):
    """Response model for job description processing."""
    job_id: str
    job_title: str
    required_skills: List[str]
    preferred_skills: List[str]
    experience_requirement: Optional[dict] = None


class ResumeResponse(BaseModel):
    """Response model for resume processing."""
    resume_id: str
    candidate_name: str
    email: Optional[str] = None
    total_experience_years: Optional[float] = None
    skills_count: int
    extraction_confidence: float


class ScreeningRequest(BaseModel):
    """Request model for screening."""
    resume_id: str
    job_id: str
    generate_questions: bool = True


class CandidateStatusUpdate(BaseModel):
    """Request model for status update."""
    status: CandidateStatus


class ChatRequest(BaseModel):
    """Request model for chatbot."""
    query: str
    session_id: Optional[str] = None


class BatchScreeningResult(BaseModel):
    """Result of batch screening."""
    total: int
    successful: int
    failed: int
    results: List[dict]


# ==================== Resume Endpoints ====================

@router.post("/resume/upload", response_model=ResumeResponse)
async def upload_resume(
    file: UploadFile = File(..., description="Resume file (PDF or DOCX)")
):
    """
    Upload and process a resume file.
    
    Accepts PDF and DOCX formats. Extracts candidate information including:
    - Name and contact details
    - Education
    - Work experience
    - Skills (normalized and categorized)
    - Certifications
    """
    # Validate file type
    allowed_types = ["application/pdf", "application/vnd.openxmlformats-officedocument.wordprocessingml.document"]
    allowed_extensions = [".pdf", ".docx"]
    
    if file.content_type not in allowed_types:
        ext = file.filename.lower().split('.')[-1] if file.filename else ""
        if f".{ext}" not in allowed_extensions:
            raise HTTPException(
                status_code=400,
                detail=f"Unsupported file type. Allowed: PDF, DOCX"
            )
    
    try:
        content = await file.read()
        agent = get_recruitment_agent()
        resume_id, resume = agent.process_resume(content, file.filename)
        
        return ResumeResponse(
            resume_id=resume_id,
            candidate_name=resume.candidate_name,
            email=resume.contact.email,
            total_experience_years=resume.total_experience_years,
            skills_count=len(resume.skills),
            extraction_confidence=resume.extraction_confidence
        )
        
    except Exception as e:
        logger.error(f"Resume processing failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/resume/{resume_id}")
async def get_resume(resume_id: str):
    """Get detailed resume information by ID."""
    agent = get_recruitment_agent()
    resume = agent.get_resume(resume_id)
    
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found")
    
    return resume.model_dump()


@router.get("/resume/{resume_id}/skills")
async def get_resume_skills(resume_id: str):
    """Get categorized skills from a resume."""
    agent = get_recruitment_agent()
    resume = agent.get_resume(resume_id)
    
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found")
    
    skill_extractor = agent.skill_extractor
    return skill_extractor.to_json_structure(resume.skills)


# ==================== Job Description Endpoints ====================

@router.post("/job", response_model=JDResponse)
async def create_job(request: JDSubmitRequest):
    """
    Submit a job description for processing.
    
    Extracts:
    - Required and preferred skills
    - Experience requirements
    - Education requirements
    - Responsibilities
    - Required certifications
    """
    try:
        agent = get_recruitment_agent()
        job_id, jd = agent.process_job_description(
            request.description_text,
            request.job_title
        )
        
        return JDResponse(
            job_id=job_id,
            job_title=jd.job_title,
            required_skills=jd.required_skills,
            preferred_skills=jd.preferred_skills,
            experience_requirement=jd.experience_requirement.model_dump() if jd.experience_requirement else None
        )
        
    except Exception as e:
        logger.error(f"JD processing failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/job/{job_id}")
async def get_job(job_id: str):
    """Get job description details by ID."""
    agent = get_recruitment_agent()
    jd = agent.get_job(job_id)
    
    if not jd:
        raise HTTPException(status_code=404, detail="Job not found")
    
    return jd.model_dump()


# ==================== Screening Endpoints ====================

@router.post("/screen", response_model=ScreeningResponse)
async def screen_candidate(request: ScreeningRequest):
    """
    Run the full screening pipeline for a candidate.
    
    Performs:
    1. Resume-JD matching
    2. Fit analysis and classification
    3. Interview question generation (optional)
    
    Returns detailed analysis with explainable rationale.
    """
    try:
        agent = get_recruitment_agent()
        result = agent.screen_candidate(
            request.resume_id,
            request.job_id,
            request.generate_questions
        )
        
        return result
        
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Screening failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/screen/direct")
async def screen_candidate_direct(
    file: UploadFile = File(..., description="Resume file"),
    job_title: str = Form(...),
    job_description: str = Form(...)
):
    """
    Screen a candidate directly with resume file and job description.
    
    Convenience endpoint that combines resume upload, JD processing, and screening.
    """
    allowed_extensions = [".pdf", ".docx"]
    ext = file.filename.lower().split('.')[-1] if file.filename else ""
    if f".{ext}" not in allowed_extensions:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type. Allowed: PDF, DOCX"
        )
    
    try:
        content = await file.read()
        agent = get_recruitment_agent()
        result = agent.screen_candidate_direct(
            content,
            file.filename,
            job_description,
            job_title
        )
        
        return result
        
    except Exception as e:
        logger.error(f"Direct screening failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ==================== Candidate Endpoints ====================

@router.get("/candidates")
async def list_candidates(
    status: Optional[CandidateStatus] = Query(None, description="Filter by status"),
    job_id: Optional[str] = Query(None, description="Filter by job ID")
):
    """List all candidates with optional filters."""
    agent = get_recruitment_agent()
    candidates = agent.list_candidates(status_filter=status, job_id=job_id)
    
    return [
        {
            "id": c.id,
            "name": c.name,
            "status": c.status.value,
            "job_id": c.applied_job_id,
            "classification": c.fit_analysis.classification.value if c.fit_analysis else None,
            "score": c.fit_analysis.scoring_breakdown.weighted_total if c.fit_analysis else None,
            "created_at": c.created_at.isoformat()
        }
        for c in candidates
    ]


@router.get("/candidates/{candidate_id}")
async def get_candidate(candidate_id: str):
    """Get detailed candidate information by ID."""
    agent = get_recruitment_agent()
    candidate = agent.get_candidate(candidate_id)
    
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate not found")
    
    return candidate.model_dump()


@router.patch("/candidates/{candidate_id}/status")
async def update_candidate_status(candidate_id: str, request: CandidateStatusUpdate):
    """Update a candidate's status."""
    agent = get_recruitment_agent()
    candidate = agent.update_candidate_status(candidate_id, request.status)
    
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate not found")
    
    return {"id": candidate.id, "status": candidate.status.value}


@router.get("/candidates/{candidate_id}/questions")
async def get_candidate_questions(candidate_id: str):
    """Get interview questions for a candidate."""
    agent = get_recruitment_agent()
    candidate = agent.get_candidate(candidate_id)
    
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate not found")
    
    if not candidate.interview_questions:
        raise HTTPException(status_code=404, detail="No questions generated for this candidate")
    
    return candidate.interview_questions.model_dump()


@router.get("/candidates/{candidate_id}/fit-analysis")
async def get_candidate_fit_analysis(candidate_id: str):
    """Get detailed fit analysis for a candidate."""
    agent = get_recruitment_agent()
    candidate = agent.get_candidate(candidate_id)
    
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate not found")
    
    if not candidate.fit_analysis:
        raise HTTPException(status_code=404, detail="No fit analysis for this candidate")
    
    return candidate.fit_analysis.model_dump()


# ==================== Chatbot Endpoints ====================

@router.post("/candidates/{candidate_id}/chat", response_model=ChatbotResponse)
async def chat_with_candidate(candidate_id: str, request: ChatRequest):
    """
    Chat endpoint for selected candidates.
    
    Answers questions about:
    - Hiring process
    - Role expectations
    - Interview rounds
    - Company policies
    
    Implements guardrails to prevent internal information leakage.
    """
    agent = get_recruitment_agent()
    candidate = agent.get_candidate(candidate_id)
    
    if not candidate:
        # Still allow chat for registered candidates not in local storage
        pass
    
    try:
        response = agent.chat_with_candidate(
            candidate_id,
            request.query,
            request.session_id
        )
        
        return response
        
    except Exception as e:
        logger.error(f"Chatbot error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ==================== Analytics Endpoints ====================

@router.get("/stats")
async def get_screening_stats(job_id: Optional[str] = Query(None)):
    """Get screening statistics and analytics."""
    agent = get_recruitment_agent()
    return agent.get_screening_stats(job_id)


# ==================== Health Check ====================

@router.get("/health")
async def recruitment_health():
    """Health check for recruitment service."""
    return {
        "status": "healthy",
        "service": "recruitment-screening",
        "components": {
            "resume_processor": "ready",
            "skill_extractor": "ready",
            "jd_matcher": "ready",
            "fit_analyzer": "ready",
            "question_generator": "ready",
            "candidate_chatbot": "ready"
        }
    }
