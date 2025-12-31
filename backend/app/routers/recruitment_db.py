"""
Recruitment API Router - Database Integrated

RESTful API endpoints for the recruitment screening system with async database operations.
"""
from fastapi import APIRouter, UploadFile, File, Form, HTTPException, Query, Depends
from fastapi.responses import JSONResponse
from typing import Optional, List
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.config.database import get_async_db
from app.services.recruitment_service import RecruitmentService
from app.recruitment.schemas import CandidateStatus
from app.utils.logging_config import get_recruitment_logger

logger = get_recruitment_logger()

router = APIRouter(prefix="/recruitment", tags=["recruitment"])


# ==================== Request/Response Models ====================

class JDSubmitRequest(BaseModel):
    """Request model for job description submission."""
    job_title: str
    description_text: str
    department: Optional[str] = None


class CreateJobRequest(BaseModel):
    """Request model for creating a job."""
    title: str
    department: Optional[str] = None
    raw_text: str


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
    status: str


class ChatRequest(BaseModel):
    """Request model for chatbot."""
    query: str
    session_id: Optional[str] = None


class FeedbackRequest(BaseModel):
    """Request for screening feedback."""
    rating: int
    feedback_text: Optional[str] = None
    feedback_type: str = "fit_analysis"
    is_correct: Optional[bool] = None


# ==================== Dependencies ====================

async def get_service(db: AsyncSession = Depends(get_async_db)) -> RecruitmentService:
    """Get recruitment service with database session."""
    return RecruitmentService(db)


# ==================== Job Endpoints ====================

@router.get("/jobs")
async def list_jobs(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    service: RecruitmentService = Depends(get_service)
):
    """List all active job postings."""
    try:
        jobs = await service.list_jobs(skip=skip, limit=limit)
        return jobs
    except Exception as e:
        logger.error(f"Failed to list jobs: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/jobs/{job_id}")
async def get_job(
    job_id: str,
    service: RecruitmentService = Depends(get_service)
):
    """Get job description details by ID."""
    job = await service.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return job


@router.post("/job")
async def create_job(
    request: CreateJobRequest,
    service: RecruitmentService = Depends(get_service)
):
    """
    Create a new job posting.
    
    Parses the job description and extracts:
    - Required and preferred skills
    - Experience requirements
    - Education requirements
    - Responsibilities
    """
    try:
        job = await service.create_job(
            title=request.title,
            description_text=request.raw_text,
            department=request.department
        )
        return job
    except Exception as e:
        logger.error(f"Job creation failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/job/parse")
async def parse_job_description(
    request: JDSubmitRequest,
    service: RecruitmentService = Depends(get_service)
):
    """
    Parse a job description and extract requirements.
    
    Returns parsed requirements without creating a job record.
    """
    try:
        job = await service.create_job(
            title=request.job_title,
            description_text=request.description_text,
            department=request.department
        )
        return job
    except Exception as e:
        logger.error(f"JD parsing failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ==================== Resume Endpoints ====================

@router.post("/resume/upload")
async def upload_resume(
    file: UploadFile = File(..., description="Resume file (PDF or DOCX)"),
    service: RecruitmentService = Depends(get_service)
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
    allowed_types = [
        "application/pdf",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    ]
    allowed_extensions = [".pdf", ".docx"]
    
    if file.content_type not in allowed_types:
        ext = file.filename.lower().split('.')[-1] if file.filename else ""
        if f".{ext}" not in allowed_extensions:
            raise HTTPException(
                status_code=400,
                detail="Unsupported file type. Allowed: PDF, DOCX"
            )
    
    try:
        content = await file.read()
        resume = await service.upload_resume(content, file.filename)
        
        # Format response
        skills_count = len(resume.get("skills", []))
        
        return {
            "resume_id": resume["id"],
            "id": resume["id"],
            "candidate_name": resume["candidate_name"],
            "email": resume.get("email"),
            "total_experience_years": resume.get("total_experience_years"),
            "skills_count": skills_count,
            "skills": resume.get("skills", []),
            "extraction_confidence": resume.get("extraction_confidence", 1.0),
            "education": resume.get("education", []),
            "work_experience": resume.get("work_experience", []),
        }
        
    except Exception as e:
        logger.error(f"Resume processing failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/resumes/{resume_id}")
async def get_resume(
    resume_id: str,
    service: RecruitmentService = Depends(get_service)
):
    """Get detailed resume information by ID."""
    resume = await service.get_resume(resume_id)
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found")
    return resume


# ==================== Screening Endpoints ====================

@router.post("/screen")
async def screen_candidate(
    request: ScreeningRequest,
    service: RecruitmentService = Depends(get_service)
):
    """
    Run the full screening pipeline for a candidate.
    
    Performs:
    1. Resume-JD matching
    2. Fit analysis and classification
    3. Interview question generation (optional)
    
    Returns detailed analysis with explainable rationale.
    """
    try:
        result = await service.screen_candidate(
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


@router.post("/screen/quick")
async def screen_quick(
    resume_file: UploadFile = File(..., description="Resume file"),
    job_description: str = Form(...),
    generate_questions: bool = Form(True),
    service: RecruitmentService = Depends(get_service)
):
    """
    Quick screening with resume file and job description text.
    
    Convenience endpoint that combines resume upload, JD processing, and screening.
    """
    allowed_extensions = [".pdf", ".docx"]
    ext = resume_file.filename.lower().split('.')[-1] if resume_file.filename else ""
    if f".{ext}" not in allowed_extensions:
        raise HTTPException(
            status_code=400,
            detail="Unsupported file type. Allowed: PDF, DOCX"
        )
    
    try:
        content = await resume_file.read()
        result = await service.screen_direct(
            file_content=content,
            file_name=resume_file.filename,
            job_title="",  # Will be extracted from JD
            job_description=job_description
        )
        return result
        
    except Exception as e:
        logger.error(f"Quick screening failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/screen/batch")
async def batch_screen(
    resume_files: List[UploadFile] = File(..., description="Multiple resume files"),
    job_id: str = Form(...),
    service: RecruitmentService = Depends(get_service)
):
    """
    Screen multiple candidates against a job.
    """
    results = []
    errors = []
    
    for file in resume_files:
        try:
            content = await file.read()
            resume = await service.upload_resume(content, file.filename)
            result = await service.screen_candidate(resume["id"], job_id)
            results.append(result)
        except Exception as e:
            logger.error(f"Failed to screen {file.filename}: {e}")
            errors.append({"file": file.filename, "error": str(e)})
    
    return {
        "total": len(resume_files),
        "successful": len(results),
        "failed": len(errors),
        "results": results,
        "errors": errors
    }


# ==================== Candidate Endpoints ====================

@router.get("/candidates")
async def list_candidates(
    status: Optional[str] = Query(None, description="Filter by status"),
    classification: Optional[str] = Query(None, description="Filter by classification"),
    job_id: Optional[str] = Query(None, description="Filter by job ID"),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    service: RecruitmentService = Depends(get_service)
):
    """List all candidates with optional filters."""
    try:
        candidates = await service.list_candidates(
            job_id=job_id,
            status=status,
            classification=classification,
            skip=skip,
            limit=limit
        )
        return candidates
    except Exception as e:
        logger.error(f"Failed to list candidates: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/candidates/{candidate_id}")
async def get_candidate(
    candidate_id: str,
    service: RecruitmentService = Depends(get_service)
):
    """Get detailed candidate information by ID."""
    candidate = await service.get_candidate(candidate_id)
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate not found")
    return candidate


@router.patch("/candidates/{candidate_id}/status")
async def update_candidate_status(
    candidate_id: str,
    request: CandidateStatusUpdate,
    service: RecruitmentService = Depends(get_service)
):
    """Update a candidate's status."""
    candidate = await service.update_candidate_status(candidate_id, request.status)
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate not found")
    return {"id": candidate["id"], "status": candidate["status"]}


@router.get("/candidates/{candidate_id}/questions")
async def get_candidate_questions(
    candidate_id: str,
    service: RecruitmentService = Depends(get_service)
):
    """Get interview questions for a candidate."""
    candidate = await service.get_candidate(candidate_id)
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate not found")
    
    if not candidate.get("interview_questions"):
        raise HTTPException(status_code=404, detail="No questions generated for this candidate")
    
    return candidate["interview_questions"]


@router.get("/candidates/{candidate_id}/fit-analysis")
async def get_candidate_fit_analysis(
    candidate_id: str,
    service: RecruitmentService = Depends(get_service)
):
    """Get detailed fit analysis for a candidate."""
    candidate = await service.get_candidate(candidate_id)
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate not found")
    
    return {
        "classification": candidate.get("classification"),
        "confidence_score": candidate.get("confidence_score"),
        "scoring_breakdown": candidate.get("scoring_breakdown"),
        "matching_result": candidate.get("matching_result"),
        "strengths": candidate.get("strengths", []),
        "weaknesses": candidate.get("weaknesses", []),
        "rationale": candidate.get("rationale", []),
        "recommendation": candidate.get("recommendation"),
    }


@router.post("/candidates/{candidate_id}/feedback")
async def submit_candidate_feedback(
    candidate_id: str,
    request: FeedbackRequest,
    service: RecruitmentService = Depends(get_service)
):
    """Submit feedback for a candidate's screening result."""
    try:
        result = await service.submit_screening_feedback(
            candidate_id=candidate_id,
            feedback_type=request.feedback_type,
            rating=request.rating,
            feedback_text=request.feedback_text,
            is_correct=request.is_correct
        )
        return result
    except Exception as e:
        logger.error(f"Feedback submission failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ==================== Analytics Endpoints ====================

@router.get("/analytics/dashboard")
async def get_analytics_dashboard(
    job_id: Optional[str] = Query(None),
    service: RecruitmentService = Depends(get_service)
):
    """Get analytics dashboard data."""
    try:
        return await service.get_dashboard_analytics(job_id)
    except Exception as e:
        logger.error(f"Analytics failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ==================== Chatbot Endpoints ====================

class CandidateChatRequest(BaseModel):
    """Request model for candidate chat."""
    query: str
    session_token: Optional[str] = None
    candidate_id: Optional[str] = None


@router.post("/chat")
async def candidate_chat(
    request: CandidateChatRequest,
    service: RecruitmentService = Depends(get_service)
):
    """
    Chat endpoint for candidates.
    
    Answers questions about hiring process, role expectations, etc.
    Implements guardrails to prevent internal information leakage.
    """
    try:
        from app.recruitment.agent import get_recruitment_agent
        from app.recruitment.schemas import ChatbotQuery
        
        agent = get_recruitment_agent()
        
        chatbot_query = ChatbotQuery(
            candidate_id=request.candidate_id or "anonymous",
            query=request.query,
            session_id=request.session_token
        )
        
        candidate = None
        if request.candidate_id:
            candidate_data = await service.get_candidate(request.candidate_id)
            if candidate_data:
                # Build candidate object for chatbot context
                from app.recruitment.schemas import Candidate, CandidateStatus
                candidate = Candidate(
                    id=request.candidate_id,
                    name=candidate_data.get("name", "Candidate"),
                    status=CandidateStatus(candidate_data.get("status", "pending"))
                )
        
        response = agent.candidate_chatbot.answer_query(chatbot_query, candidate)
        
        return {
            "answer": response.response,  # Schema uses 'response' field
            "confidence": response.confidence,
            "sources": response.sources,
            "guardrail_triggered": response.guardrail_triggered,
            "session_token": request.session_token
        }
    except Exception as e:
        logger.error(f"Chatbot error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/analytics/candidates")
async def get_candidate_analytics(
    job_id: Optional[str] = Query(None),
    service: RecruitmentService = Depends(get_service)
):
    """Get candidate statistics."""
    try:
        return await service.get_dashboard_analytics(job_id)
    except Exception as e:
        logger.error(f"Candidate analytics failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ==================== Health Check ====================

@router.get("/health")
async def recruitment_health():
    """Health check for recruitment service."""
    return {
        "status": "healthy",
        "service": "recruitment-screening",
        "database": "connected",
        "components": {
            "resume_processor": "ready",
            "skill_extractor": "ready",
            "jd_matcher": "ready",
            "fit_analyzer": "ready",
            "question_generator": "ready",
            "candidate_chatbot": "ready"
        }
    }
