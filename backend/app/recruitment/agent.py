"""
Recruitment Screening Agent

Orchestrates the end-to-end recruitment screening pipeline.
Acts as the central coordinator for all recruitment services.
"""
import uuid
import time
from typing import Optional, Dict, Any, List
from datetime import datetime

from app.recruitment.schemas import (
    ExtractedResume,
    JDRequirements,
    Skill,
    MatchingResult,
    FitAnalysisResult,
    InterviewQuestionSet,
    Candidate,
    CandidateStatus,
    ChatbotQuery,
    ChatbotResponse,
    ScreeningResponse,
)
from app.recruitment.services import (
    get_resume_processor,
    get_skill_extractor,
    get_jd_matcher,
    get_fit_analyzer,
    get_question_generator,
    get_candidate_chatbot,
)
from app.utils.logging_config import get_screening_logger

logger = get_screening_logger()


class RecruitmentAgent:
    """
    AI Agent for orchestrating recruitment screening.
    
    Coordinates the following pipeline:
    1. Resume parsing and information extraction
    2. Skill extraction and normalization
    3. Job description parsing
    4. Resume-JD matching
    5. Fit analysis and classification
    6. Interview question generation
    7. Candidate chatbot interactions
    """
    
    def __init__(self):
        """Initialize the recruitment agent with all required services."""
        self.resume_processor = get_resume_processor()
        self.skill_extractor = get_skill_extractor()
        self.jd_matcher = get_jd_matcher()
        self.fit_analyzer = get_fit_analyzer()
        self.question_generator = get_question_generator()
        self.candidate_chatbot = get_candidate_chatbot()
        
        # In-memory storage for demo purposes
        # In production, use database
        self._candidates: Dict[str, Candidate] = {}
        self._jobs: Dict[str, JDRequirements] = {}
        self._resumes: Dict[str, ExtractedResume] = {}
        
        logger.info("RecruitmentAgent initialized with all services")
    
    # ==================== Resume Processing ====================
    
    def process_resume(
        self,
        file_content: bytes,
        file_name: str
    ) -> tuple[str, ExtractedResume]:
        """
        Process a resume file and extract structured information.
        
        Args:
            file_content: Raw file bytes (PDF or DOCX)
            file_name: Original filename
            
        Returns:
            Tuple of (resume_id, extracted_resume)
        """
        logger.info(f"Processing resume: {file_name}")
        start_time = time.time()
        
        # Parse resume
        resume = self.resume_processor.process_resume(file_content, file_name)
        
        # Extract and categorize skills
        skills = self.skill_extractor.extract_and_categorize(resume)
        resume.skills = skills
        
        # Generate resume ID and store
        resume_id = str(uuid.uuid4())
        self._resumes[resume_id] = resume
        
        elapsed = (time.time() - start_time) * 1000
        logger.info(f"Resume processed in {elapsed:.0f}ms. ID: {resume_id}")
        
        return resume_id, resume
    
    def process_resume_base64(
        self,
        base64_content: str,
        file_name: str
    ) -> tuple[str, ExtractedResume]:
        """Process a base64 encoded resume."""
        resume = self.resume_processor.process_base64(base64_content, file_name)
        skills = self.skill_extractor.extract_and_categorize(resume)
        resume.skills = skills
        
        resume_id = str(uuid.uuid4())
        self._resumes[resume_id] = resume
        
        return resume_id, resume
    
    def get_resume(self, resume_id: str) -> Optional[ExtractedResume]:
        """Retrieve a processed resume by ID."""
        return self._resumes.get(resume_id)
    
    # ==================== Job Description Processing ====================
    
    def process_job_description(
        self,
        jd_text: str,
        job_title: str = ""
    ) -> tuple[str, JDRequirements]:
        """
        Process a job description and extract requirements.
        
        Args:
            jd_text: Raw job description text
            job_title: Optional job title
            
        Returns:
            Tuple of (job_id, jd_requirements)
        """
        logger.info(f"Processing job description: {job_title or 'Unknown'}")
        
        jd = self.jd_matcher.parse_job_description(jd_text, job_title)
        
        job_id = str(uuid.uuid4())
        self._jobs[job_id] = jd
        
        logger.info(f"JD processed. ID: {job_id}, Required skills: {len(jd.required_skills)}")
        
        return job_id, jd
    
    def get_job(self, job_id: str) -> Optional[JDRequirements]:
        """Retrieve a processed job description by ID."""
        return self._jobs.get(job_id)
    
    # ==================== Full Screening Pipeline ====================
    
    def screen_candidate(
        self,
        resume_id: str,
        job_id: str,
        generate_questions: bool = True
    ) -> ScreeningResponse:
        """
        Run the full screening pipeline for a candidate.
        
        Args:
            resume_id: ID of the processed resume
            job_id: ID of the processed job description
            generate_questions: Whether to generate interview questions
            
        Returns:
            Complete screening response
        """
        start_time = time.time()
        
        # Retrieve resume and JD
        resume = self._resumes.get(resume_id)
        jd = self._jobs.get(job_id)
        
        if not resume:
            raise ValueError(f"Resume not found: {resume_id}")
        if not jd:
            raise ValueError(f"Job not found: {job_id}")
        
        logger.info(f"Screening {resume.candidate_name} for {jd.job_title}")
        
        # Perform matching
        matching_result = self.jd_matcher.match_resume_to_jd(resume, jd)
        
        # Analyze fit
        fit_analysis = self.fit_analyzer.analyze(resume, jd, matching_result)
        
        # Generate questions if requested and candidate is not a bad fit
        questions = None
        if generate_questions and fit_analysis.classification != "bad_fit":
            questions = self.question_generator.generate_questions(
                resume, jd, fit_analysis
            )
        
        # Create/update candidate
        candidate_id = str(uuid.uuid4())
        candidate = Candidate(
            id=candidate_id,
            name=resume.candidate_name,
            status=self._determine_initial_status(fit_analysis),
            resume=resume,
            applied_job_id=job_id,
            fit_analysis=fit_analysis,
            interview_questions=questions
        )
        
        self._candidates[candidate_id] = candidate
        
        # Register with chatbot if selected
        if candidate.status in [CandidateStatus.SELECTED, CandidateStatus.SCREENING]:
            self.candidate_chatbot.register_candidate(candidate_id, candidate.status)
        
        elapsed = (time.time() - start_time) * 1000
        logger.info(f"Screening complete in {elapsed:.0f}ms. Result: {fit_analysis.classification.value}")
        
        return ScreeningResponse(
            candidate=candidate,
            fit_analysis=fit_analysis,
            interview_questions=questions or InterviewQuestionSet(
                candidate_name=resume.candidate_name,
                job_title=jd.job_title
            ),
            processing_time_ms=elapsed
        )
    
    def screen_candidate_direct(
        self,
        file_content: bytes,
        file_name: str,
        jd_text: str,
        job_title: str = ""
    ) -> ScreeningResponse:
        """
        Screen a candidate directly from file content and JD text.
        Convenience method that combines all steps.
        
        Args:
            file_content: Resume file bytes
            file_name: Resume filename
            jd_text: Job description text
            job_title: Optional job title
            
        Returns:
            Complete screening response
        """
        # Process resume
        resume_id, _ = self.process_resume(file_content, file_name)
        
        # Process JD
        job_id, _ = self.process_job_description(jd_text, job_title)
        
        # Run screening
        return self.screen_candidate(resume_id, job_id)
    
    def _determine_initial_status(self, fit_analysis: FitAnalysisResult) -> CandidateStatus:
        """Determine initial candidate status based on fit analysis."""
        if fit_analysis.classification.value == "good_fit":
            return CandidateStatus.SELECTED
        elif fit_analysis.classification.value == "partial_fit":
            return CandidateStatus.SCREENING
        else:
            return CandidateStatus.REJECTED
    
    # ==================== Candidate Management ====================
    
    def get_candidate(self, candidate_id: str) -> Optional[Candidate]:
        """Retrieve a candidate by ID."""
        return self._candidates.get(candidate_id)
    
    def update_candidate_status(
        self,
        candidate_id: str,
        new_status: CandidateStatus
    ) -> Optional[Candidate]:
        """Update a candidate's status."""
        candidate = self._candidates.get(candidate_id)
        if candidate:
            candidate.status = new_status
            candidate.updated_at = datetime.now()
            
            # Update chatbot access
            self.candidate_chatbot.register_candidate(candidate_id, new_status)
            
            logger.info(f"Updated candidate {candidate_id} status to {new_status.value}")
        
        return candidate
    
    def list_candidates(
        self,
        status_filter: Optional[CandidateStatus] = None,
        job_id: Optional[str] = None
    ) -> List[Candidate]:
        """List candidates with optional filters."""
        candidates = list(self._candidates.values())
        
        if status_filter:
            candidates = [c for c in candidates if c.status == status_filter]
        
        if job_id:
            candidates = [c for c in candidates if c.applied_job_id == job_id]
        
        return candidates
    
    # ==================== Chatbot Interaction ====================
    
    def chat_with_candidate(
        self,
        candidate_id: str,
        query: str,
        session_id: Optional[str] = None
    ) -> ChatbotResponse:
        """
        Handle a chatbot query from a candidate.
        
        Args:
            candidate_id: The candidate's ID
            query: The query text
            session_id: Optional session ID for context
            
        Returns:
            Chatbot response
        """
        candidate = self._candidates.get(candidate_id)
        
        chatbot_query = ChatbotQuery(
            candidate_id=candidate_id,
            query=query,
            session_id=session_id
        )
        
        return self.candidate_chatbot.answer_query(chatbot_query, candidate)
    
    # ==================== Batch Operations ====================
    
    def batch_screen(
        self,
        resume_files: List[tuple[bytes, str]],
        job_id: str
    ) -> List[ScreeningResponse]:
        """
        Screen multiple candidates against a job.
        
        Args:
            resume_files: List of (file_content, file_name) tuples
            job_id: ID of the job to screen against
            
        Returns:
            List of screening responses
        """
        results = []
        
        for file_content, file_name in resume_files:
            try:
                resume_id, _ = self.process_resume(file_content, file_name)
                result = self.screen_candidate(resume_id, job_id)
                results.append(result)
            except Exception as e:
                logger.error(f"Failed to screen {file_name}: {e}")
        
        return results
    
    # ==================== Analytics ====================
    
    def get_screening_stats(self, job_id: Optional[str] = None) -> Dict[str, Any]:
        """Get screening statistics."""
        candidates = self.list_candidates(job_id=job_id)
        
        if not candidates:
            return {
                "total_candidates": 0,
                "by_status": {},
                "by_classification": {}
            }
        
        by_status = {}
        by_classification = {}
        
        for candidate in candidates:
            # Count by status
            status = candidate.status.value
            by_status[status] = by_status.get(status, 0) + 1
            
            # Count by classification
            if candidate.fit_analysis:
                classification = candidate.fit_analysis.classification.value
                by_classification[classification] = by_classification.get(classification, 0) + 1
        
        return {
            "total_candidates": len(candidates),
            "by_status": by_status,
            "by_classification": by_classification,
            "avg_score": sum(
                c.fit_analysis.scoring_breakdown.weighted_total 
                for c in candidates if c.fit_analysis
            ) / len([c for c in candidates if c.fit_analysis]) if candidates else 0
        }


# Singleton instance
_agent_instance = None


def get_recruitment_agent() -> RecruitmentAgent:
    """Get singleton RecruitmentAgent instance."""
    global _agent_instance
    if _agent_instance is None:
        _agent_instance = RecruitmentAgent()
    return _agent_instance
