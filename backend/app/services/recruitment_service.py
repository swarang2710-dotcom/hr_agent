"""
Recruitment Service - Database-backed async service layer.

This service bridges the RecruitmentAgent (which handles ML/processing) with 
the database repositories for persistence.
"""
import uuid
import hashlib
import base64
from datetime import datetime
from typing import Optional, List, Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.recruitment_repository import (
    JobRepository, 
    ResumeRepository, 
    CandidateRepository,
    FeedbackRepository,
    ChatbotSessionRepository,
    AuditLogRepository,
    UnitOfWork
)
from app.models.database_models import (
    Job as JobModel,
    Resume as ResumeModel,
    Candidate as CandidateModel,
    ChatFeedback,
    ScreeningFeedback,
)
from app.recruitment.agent import get_recruitment_agent
from app.recruitment.schemas import (
    ExtractedResume,
    JDRequirements,
    FitAnalysisResult,
    InterviewQuestionSet,
    ScreeningResponse,
    CandidateStatus,
    ChatbotQuery,
    ChatbotResponse,
)
from app.utils.logging_config import get_recruitment_logger

logger = get_recruitment_logger()


class RecruitmentService:
    """
    Async service for recruitment operations with database persistence.
    
    Coordinates between:
    - RecruitmentAgent (ML processing)
    - Database Repositories (persistence)
    """
    
    def __init__(self, session: AsyncSession):
        self.session = session
        self.agent = get_recruitment_agent()
        self.uow = UnitOfWork(session)
    
    # ==================== Job Operations ====================
    
    async def create_job(
        self,
        title: str,
        description_text: str,
        department: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Create a new job posting with parsed requirements.
        
        Args:
            title: Job title
            description_text: Raw job description
            department: Optional department
            
        Returns:
            Created job data
        """
        # Use agent to parse JD
        _, jd = self.agent.process_job_description(description_text, title)
        
        # Persist to database
        job = await self.uow.jobs.create(
            title=jd.job_title or title,
            department=department,
            required_skills=jd.required_skills,
            preferred_skills=jd.preferred_skills,
            experience_min_years=jd.experience_requirement.min_years if jd.experience_requirement else None,
            experience_max_years=jd.experience_requirement.max_years if jd.experience_requirement else None,
            education_requirements=jd.education_requirements,
            responsibilities=jd.responsibilities,
            certifications_required=jd.certifications_required,
            certifications_preferred=jd.certifications_preferred,
            raw_text=description_text,
            status="active"
        )
        
        await self.uow.commit()
        
        # Log audit
        await self.uow.audit.log(
            entity_type="job",
            entity_id=str(job.id),
            action="create",
            new_values={"title": title, "department": department}
        )
        
        logger.info(f"Created job: {job.id} - {title}")
        
        return self._job_to_dict(job)
    
    async def get_job(self, job_id: str) -> Optional[Dict[str, Any]]:
        """Get job by ID."""
        job = await self.uow.jobs.get_by_id(uuid.UUID(job_id))
        return self._job_to_dict(job) if job else None
    
    async def list_jobs(self, skip: int = 0, limit: int = 100) -> List[Dict[str, Any]]:
        """List all active jobs."""
        jobs = await self.uow.jobs.get_all_active(skip=skip, limit=limit)
        return [self._job_to_dict(job) for job in jobs]
    
    def _job_to_dict(self, job: JobModel) -> Dict[str, Any]:
        """Convert job model to dictionary."""
        return {
            "id": str(job.id),
            "title": job.title,
            "department": job.department,
            "required_skills": job.required_skills or [],
            "preferred_skills": job.preferred_skills or [],
            "experience_min_years": job.experience_min_years,
            "experience_max_years": job.experience_max_years,
            "education_requirements": job.education_requirements or [],
            "responsibilities": job.responsibilities or [],
            "certifications_required": job.certifications_required or [],
            "certifications_preferred": job.certifications_preferred or [],
            "status": job.status,
            "created_at": job.created_at.isoformat() if job.created_at else None,
            "updated_at": job.updated_at.isoformat() if job.updated_at else None,
        }
    
    # ==================== Resume Operations ====================
    
    async def upload_resume(
        self,
        file_content: bytes,
        file_name: str
    ) -> Dict[str, Any]:
        """
        Upload and process a resume file.
        
        Args:
            file_content: Raw file bytes
            file_name: Original filename
            
        Returns:
            Processed resume data
        """
        # Check for duplicates using file hash
        file_hash = hashlib.sha256(file_content).hexdigest()
        existing = await self.uow.resumes.get_by_hash(file_hash)
        if existing:
            logger.info(f"Resume already exists: {existing.id}")
            return self._resume_to_dict(existing)
        
        # Use agent to parse resume
        _, resume = self.agent.process_resume(file_content, file_name)
        
        # Persist to database
        resume_model = await self.uow.resumes.create(
            file_content=file_content,
            candidate_name=resume.candidate_name,
            email=resume.contact.email if resume.contact else None,
            phone=resume.contact.phone if resume.contact else None,
            linkedin=resume.contact.linkedin if resume.contact else None,
            location=resume.contact.location if resume.contact else None,
            summary=resume.summary,
            education=[edu.model_dump() for edu in resume.education],
            work_experience=[exp.model_dump() for exp in resume.work_experience],
            skills=[skill.model_dump() if hasattr(skill, 'model_dump') else str(skill) for skill in resume.skills],
            certifications=resume.certifications,
            languages=resume.languages,
            total_experience_years=resume.total_experience_years,
            raw_text=resume.raw_text,
            extraction_confidence=resume.extraction_confidence,
            file_name=file_name,
        )
        
        await self.uow.commit()
        
        logger.info(f"Uploaded resume: {resume_model.id} - {resume.candidate_name}")
        
        return self._resume_to_dict(resume_model)
    
    async def get_resume(self, resume_id: str) -> Optional[Dict[str, Any]]:
        """Get resume by ID."""
        resume = await self.uow.resumes.get_by_id(uuid.UUID(resume_id))
        return self._resume_to_dict(resume) if resume else None
    
    def _resume_to_dict(self, resume: ResumeModel) -> Dict[str, Any]:
        """Convert resume model to dictionary."""
        return {
            "id": str(resume.id),
            "candidate_name": resume.candidate_name,
            "email": resume.email,
            "phone": resume.phone,
            "linkedin": resume.linkedin,
            "location": resume.location,
            "summary": resume.summary,
            "education": resume.education or [],
            "work_experience": resume.work_experience or [],
            "skills": resume.skills or [],
            "certifications": resume.certifications or [],
            "languages": resume.languages or [],
            "total_experience_years": resume.total_experience_years,
            "extraction_confidence": resume.extraction_confidence,
            "file_name": resume.file_name,
            "created_at": resume.created_at.isoformat() if resume.created_at else None,
        }
    
    # ==================== Screening Operations ====================
    
    async def screen_candidate(
        self,
        resume_id: str,
        job_id: str,
        generate_questions: bool = True
    ) -> Dict[str, Any]:
        """
        Run screening pipeline and persist results.
        
        Args:
            resume_id: ID of uploaded resume
            job_id: ID of job posting
            generate_questions: Whether to generate interview questions
            
        Returns:
            Screening result with candidate ID
        """
        # Get data from database
        resume_model = await self.uow.resumes.get_by_id(uuid.UUID(resume_id))
        job_model = await self.uow.jobs.get_by_id(uuid.UUID(job_id))
        
        if not resume_model:
            raise ValueError(f"Resume not found: {resume_id}")
        if not job_model:
            raise ValueError(f"Job not found: {job_id}")
        
        # Run screening via agent (uses in-memory parsed data or re-parses)
        # First, ensure agent has the data
        agent_resume_id, parsed_resume = self.agent.process_resume_base64(
            resume_model.file_content,
            resume_model.file_name
        ) if resume_model.file_content else (None, None)
        
        agent_job_id, parsed_jd = self.agent.process_job_description(
            resume_model.raw_text or "",
            job_model.title
        )
        
        # Build JD from database if needed
        jd = JDRequirements(
            job_title=job_model.title,
            required_skills=job_model.required_skills or [],
            preferred_skills=job_model.preferred_skills or [],
            experience_requirement=None,
            education_requirements=job_model.education_requirements or [],
            responsibilities=job_model.responsibilities or [],
            certifications_required=job_model.certifications_required or [],
            certifications_preferred=job_model.certifications_preferred or [],
        )
        
        # Use agent's matching and analysis
        from app.recruitment.services import (
            get_jd_matcher,
            get_fit_analyzer,
            get_question_generator,
        )
        
        jd_matcher = get_jd_matcher()
        fit_analyzer = get_fit_analyzer()
        question_generator = get_question_generator()
        
        # Build resume from database for matching
        resume_for_matching = self._build_resume_from_db(resume_model)
        
        # Match and analyze
        matching_result = jd_matcher.match_resume_to_jd(resume_for_matching, jd)
        fit_analysis = fit_analyzer.analyze(resume_for_matching, jd, matching_result)
        
        # Generate questions if requested
        questions = None
        if generate_questions and fit_analysis.classification.value != "bad_fit":
            questions = question_generator.generate_questions(
                resume_for_matching, jd, fit_analysis
            )
        
        # Determine initial status
        if fit_analysis.classification.value == "good_fit":
            status = "selected"
        elif fit_analysis.classification.value == "partial_fit":
            status = "screening"
        else:
            status = "rejected"
        
        # Create candidate record in database
        candidate = await self.uow.candidates.create(
            resume_id=uuid.UUID(resume_id),
            job_id=uuid.UUID(job_id),
            name=resume_model.candidate_name,
            status=status,
            classification=fit_analysis.classification.value,
            confidence_score=fit_analysis.scoring_breakdown.weighted_total if fit_analysis.scoring_breakdown else None,
            scoring_breakdown=fit_analysis.scoring_breakdown.model_dump() if fit_analysis.scoring_breakdown else None,
            matching_result=matching_result.model_dump() if matching_result else None,
            strengths=fit_analysis.strengths,
            weaknesses=fit_analysis.weaknesses,
            rationale=fit_analysis.rationale,
            recommendation=fit_analysis.recommendation,
            interview_questions=questions.model_dump() if questions else None,
        )
        
        await self.uow.commit()
        
        # Audit log
        await self.uow.audit.log(
            entity_type="candidate",
            entity_id=str(candidate.id),
            action="screen",
            new_values={
                "classification": fit_analysis.classification.value,
                "status": status,
                "confidence_score": candidate.confidence_score
            }
        )
        
        logger.info(f"Screened candidate: {candidate.id} - {fit_analysis.classification.value}")
        
        return self._candidate_to_screening_result(candidate, fit_analysis, matching_result, questions)
    
    async def screen_direct(
        self,
        file_content: bytes,
        file_name: str,
        job_title: str,
        job_description: str
    ) -> Dict[str, Any]:
        """
        Screen a candidate directly from file and JD text.
        
        Convenience method that uploads resume, creates job, and screens.
        """
        # Upload resume
        resume_data = await self.upload_resume(file_content, file_name)
        
        # Create job (or find existing by description hash)
        job_data = await self.create_job(
            title=job_title or "Job Position",
            description_text=job_description
        )
        
        # Screen
        return await self.screen_candidate(
            resume_id=resume_data["id"],
            job_id=job_data["id"]
        )
    
    def _build_resume_from_db(self, resume_model: ResumeModel) -> ExtractedResume:
        """Build ExtractedResume from database model."""
        from app.recruitment.schemas import (
            ContactDetails,
            Education,
            WorkExperience,
            Skill,
        )
        
        # Parse skills from stored data
        skills = []
        if resume_model.skills:
            for s in resume_model.skills:
                if isinstance(s, dict):
                    skills.append(Skill(**s))
                elif isinstance(s, str):
                    skills.append(Skill(name=s, category="technical"))
        
        return ExtractedResume(
            candidate_name=resume_model.candidate_name,
            contact=ContactDetails(
                email=resume_model.email,
                phone=resume_model.phone,
                linkedin=resume_model.linkedin,
                location=resume_model.location
            ),
            summary=resume_model.summary,
            education=[Education(**e) if isinstance(e, dict) else e for e in (resume_model.education or [])],
            work_experience=[WorkExperience(**w) if isinstance(w, dict) else w for w in (resume_model.work_experience or [])],
            skills=skills,
            certifications=resume_model.certifications or [],
            languages=resume_model.languages or [],
            total_experience_years=resume_model.total_experience_years,
            raw_text=resume_model.raw_text or "",
            extraction_confidence=resume_model.extraction_confidence or 1.0
        )
    
    def _candidate_to_screening_result(
        self,
        candidate: CandidateModel,
        fit_analysis: FitAnalysisResult,
        matching_result: Any,
        questions: Optional[InterviewQuestionSet]
    ) -> Dict[str, Any]:
        """Convert candidate to screening result format."""
        return {
            "candidate_id": str(candidate.id),
            "name": candidate.name,
            "classification": candidate.classification,
            "confidence_score": candidate.confidence_score,
            "scoring_breakdown": candidate.scoring_breakdown,
            "matching_result": candidate.matching_result,
            "strengths": candidate.strengths or [],
            "weaknesses": candidate.weaknesses or [],
            "rationale": candidate.rationale or [],
            "recommendation": candidate.recommendation,
            "interview_questions": candidate.interview_questions,
            "status": candidate.status,
        }
    
    # ==================== Candidate Operations ====================
    
    async def get_candidate(self, candidate_id: str) -> Optional[Dict[str, Any]]:
        """Get candidate by ID with full details."""
        candidate = await self.uow.candidates.get_by_id(uuid.UUID(candidate_id))
        return self._candidate_to_dict(candidate) if candidate else None
    
    async def list_candidates(
        self,
        job_id: Optional[str] = None,
        status: Optional[str] = None,
        classification: Optional[str] = None,
        skip: int = 0,
        limit: int = 100
    ) -> List[Dict[str, Any]]:
        """List candidates with filters."""
        if job_id:
            candidates = await self.uow.candidates.get_by_job(
                uuid.UUID(job_id),
                status=status,
                classification=classification,
                skip=skip,
                limit=limit
            )
        else:
            # Get all candidates (need to add method to repo)
            from sqlalchemy import select
            from app.models.database_models import Candidate as CandidateModel
            
            query = select(CandidateModel)
            if status:
                query = query.where(CandidateModel.status == status)
            if classification:
                query = query.where(CandidateModel.classification == classification)
            
            result = await self.session.execute(
                query.order_by(CandidateModel.created_at.desc())
                .offset(skip).limit(limit)
            )
            candidates = result.scalars().all()
        
        return [self._candidate_to_dict(c) for c in candidates]
    
    async def update_candidate_status(
        self,
        candidate_id: str,
        new_status: str
    ) -> Optional[Dict[str, Any]]:
        """Update candidate status."""
        old_candidate = await self.uow.candidates.get_by_id(uuid.UUID(candidate_id))
        if not old_candidate:
            return None
        
        old_status = old_candidate.status
        
        await self.uow.candidates.update_status(uuid.UUID(candidate_id), new_status)
        await self.uow.commit()
        
        # Audit log
        await self.uow.audit.log(
            entity_type="candidate",
            entity_id=candidate_id,
            action="status_update",
            old_values={"status": old_status},
            new_values={"status": new_status}
        )
        
        updated = await self.uow.candidates.get_by_id(uuid.UUID(candidate_id))
        return self._candidate_to_dict(updated)
    
    def _candidate_to_dict(self, candidate: CandidateModel) -> Dict[str, Any]:
        """Convert candidate model to dictionary."""
        return {
            "id": str(candidate.id),
            "name": candidate.name,
            "status": candidate.status,
            "classification": candidate.classification,
            "confidence_score": candidate.confidence_score,
            "scoring_breakdown": candidate.scoring_breakdown,
            "matching_result": candidate.matching_result,
            "strengths": candidate.strengths or [],
            "weaknesses": candidate.weaknesses or [],
            "rationale": candidate.rationale or [],
            "recommendation": candidate.recommendation,
            "interview_questions": candidate.interview_questions,
            "job_id": str(candidate.job_id) if candidate.job_id else None,
            "resume_id": str(candidate.resume_id) if candidate.resume_id else None,
            "created_at": candidate.created_at.isoformat() if candidate.created_at else None,
            "updated_at": candidate.updated_at.isoformat() if candidate.updated_at else None,
        }
    
    # ==================== Analytics ====================
    
    async def get_dashboard_analytics(self, job_id: Optional[str] = None) -> Dict[str, Any]:
        """Get analytics data for dashboard."""
        stats = await self.uow.candidates.get_statistics(
            uuid.UUID(job_id) if job_id else None
        )
        
        # Get totals
        from sqlalchemy import select, func
        from app.models.database_models import Candidate as CandidateModel
        
        query = select(func.count(CandidateModel.id))
        if job_id:
            query = query.where(CandidateModel.job_id == uuid.UUID(job_id))
        
        result = await self.session.execute(query)
        total = result.scalar() or 0
        
        # Get counts by classification
        good_fit = stats.get("good_fit", {}).get("count", 0)
        partial_fit = stats.get("partial_fit", {}).get("count", 0)
        bad_fit = stats.get("bad_fit", {}).get("count", 0)
        
        return {
            "total_candidates": total,
            "good_fit_count": good_fit,
            "partial_fit_count": partial_fit,
            "bad_fit_count": bad_fit,
            "avg_confidence": stats.get("good_fit", {}).get("avg_confidence", 0),
            "stats_by_classification": stats,
        }
    
    # ==================== Feedback ====================
    
    async def submit_chat_feedback(
        self,
        query: str,
        answer: str,
        rating: int,
        confidence: Optional[float] = None,
        feedback_text: Optional[str] = None
    ) -> Dict[str, Any]:
        """Submit chat feedback."""
        feedback = await self.uow.feedback.create_chat_feedback(
            query=query,
            answer=answer,
            rating=rating,
            confidence=confidence,
            feedback_text=feedback_text
        )
        await self.uow.commit()
        
        # Create training example from good feedback
        if rating >= 4:
            await self.uow.training.create_from_feedback(
                input_text=query,
                output_text=answer,
                task_type="hr_faq",
                rating=rating
            )
            await self.uow.commit()
        
        return {"id": feedback.id, "status": "recorded"}
    
    async def submit_screening_feedback(
        self,
        candidate_id: str,
        feedback_type: str,
        rating: int,
        feedback_text: Optional[str] = None,
        is_correct: Optional[bool] = None
    ) -> Dict[str, Any]:
        """Submit screening feedback."""
        feedback = await self.uow.feedback.create_screening_feedback(
            candidate_id=uuid.UUID(candidate_id),
            feedback_type=feedback_type,
            rating=rating,
            feedback_text=feedback_text,
            is_correct=is_correct
        )
        await self.uow.commit()
        
        return {"id": feedback.id, "status": "recorded"}


# Dependency injection helper
async def get_recruitment_service(session: AsyncSession) -> RecruitmentService:
    """Get RecruitmentService instance with database session."""
    return RecruitmentService(session)
