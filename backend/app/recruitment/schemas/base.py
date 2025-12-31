"""
Base Pydantic schemas for the recruitment screening system.
"""
from pydantic import BaseModel, Field, EmailStr
from typing import Optional, List
from datetime import date, datetime
from enum import Enum


class SkillCategory(str, Enum):
    TECHNICAL = "technical"
    TOOLS_FRAMEWORKS = "tools_frameworks"
    SOFT_SKILLS = "soft_skills"


class FitClassification(str, Enum):
    GOOD_FIT = "good_fit"
    PARTIAL_FIT = "partial_fit"
    BAD_FIT = "bad_fit"


class CandidateStatus(str, Enum):
    PENDING = "pending"
    SCREENING = "screening"
    SELECTED = "selected"
    REJECTED = "rejected"
    INTERVIEW_SCHEDULED = "interview_scheduled"


# ==================== Resume Schemas ====================

class ContactDetails(BaseModel):
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    linkedin: Optional[str] = None
    location: Optional[str] = None


class Education(BaseModel):
    degree: str
    institution: str
    field_of_study: Optional[str] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    gpa: Optional[float] = None


class WorkExperience(BaseModel):
    job_title: str
    company: str
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    is_current: bool = False
    description: Optional[str] = None
    responsibilities: List[str] = Field(default_factory=list)


class Certification(BaseModel):
    name: str
    issuer: Optional[str] = None
    date_obtained: Optional[str] = None
    expiry_date: Optional[str] = None
    credential_id: Optional[str] = None


class Skill(BaseModel):
    name: str
    normalized_name: str
    category: SkillCategory
    proficiency_level: Optional[str] = None  # beginner, intermediate, advanced, expert
    years_of_experience: Optional[float] = None


class ExtractedResume(BaseModel):
    """Structured resume data extracted from PDF/DOCX"""
    candidate_name: str
    contact: ContactDetails = Field(default_factory=ContactDetails)
    summary: Optional[str] = None
    education: List[Education] = Field(default_factory=list)
    work_experience: List[WorkExperience] = Field(default_factory=list)
    skills: List[Skill] = Field(default_factory=list)
    certifications: List[Certification] = Field(default_factory=list)
    languages: List[str] = Field(default_factory=list)
    total_experience_years: Optional[float] = None
    raw_text: str = ""
    extraction_confidence: float = 1.0


# ==================== Job Description Schemas ====================

class ExperienceRequirement(BaseModel):
    min_years: Optional[float] = None
    max_years: Optional[float] = None
    description: Optional[str] = None


class JDRequirements(BaseModel):
    """Structured requirements extracted from Job Description"""
    job_title: str
    department: Optional[str] = None
    required_skills: List[str] = Field(default_factory=list)
    preferred_skills: List[str] = Field(default_factory=list)
    experience_requirement: Optional[ExperienceRequirement] = None
    education_requirements: List[str] = Field(default_factory=list)
    responsibilities: List[str] = Field(default_factory=list)
    certifications_required: List[str] = Field(default_factory=list)
    certifications_preferred: List[str] = Field(default_factory=list)
    raw_text: str = ""


# ==================== Matching & Scoring Schemas ====================

class SkillMatch(BaseModel):
    skill: str
    matched: bool
    match_type: str = "exact"  # exact, semantic, partial
    similarity_score: float = 0.0
    is_required: bool = True


class MatchingResult(BaseModel):
    """Result of matching resume against JD"""
    skill_matches: List[SkillMatch] = Field(default_factory=list)
    required_skills_matched: int = 0
    required_skills_total: int = 0
    preferred_skills_matched: int = 0
    preferred_skills_total: int = 0
    experience_match: bool = False
    experience_gap_years: Optional[float] = None
    education_match: bool = False
    certification_match: bool = False
    overall_match_percentage: float = 0.0


class ScoringBreakdown(BaseModel):
    """Detailed scoring breakdown"""
    skill_score: float = Field(ge=0.0, le=100.0)
    experience_score: float = Field(ge=0.0, le=100.0)
    education_score: float = Field(ge=0.0, le=100.0)
    certification_score: float = Field(ge=0.0, le=100.0)
    tool_framework_score: float = Field(ge=0.0, le=100.0)
    weighted_total: float = Field(ge=0.0, le=100.0)


class FitAnalysisResult(BaseModel):
    """Final fit analysis result with explainable rationale"""
    classification: FitClassification
    confidence_score: float = Field(ge=0.0, le=1.0)
    scoring_breakdown: ScoringBreakdown
    matching_result: MatchingResult
    strengths: List[str] = Field(default_factory=list)
    weaknesses: List[str] = Field(default_factory=list)
    rationale: List[str] = Field(default_factory=list)
    recommendation: str = ""


# ==================== Interview Question Schemas ====================

class InterviewQuestion(BaseModel):
    question: str
    question_type: str  # technical, scenario, behavioral
    skill_focus: Optional[str] = None
    difficulty: str = "medium"  # easy, medium, hard
    expected_answer_points: List[str] = Field(default_factory=list)


class InterviewQuestionSet(BaseModel):
    """Generated interview questions for a candidate"""
    candidate_name: str
    job_title: str
    technical_questions: List[InterviewQuestion] = Field(default_factory=list)
    scenario_questions: List[InterviewQuestion] = Field(default_factory=list)
    behavioral_questions: List[InterviewQuestion] = Field(default_factory=list)
    generated_at: datetime = Field(default_factory=datetime.now)


# ==================== Candidate Schemas ====================

class Candidate(BaseModel):
    """Complete candidate profile"""
    id: Optional[str] = None
    name: str
    status: CandidateStatus = CandidateStatus.PENDING
    resume: Optional[ExtractedResume] = None
    applied_job_id: Optional[str] = None
    fit_analysis: Optional[FitAnalysisResult] = None
    interview_questions: Optional[InterviewQuestionSet] = None
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)


# ==================== Chatbot Schemas ====================

class ChatbotQuery(BaseModel):
    """Query from selected candidate"""
    candidate_id: str
    query: str
    session_id: Optional[str] = None


class ChatbotResponse(BaseModel):
    """Response to candidate query"""
    response: str
    sources: List[str] = Field(default_factory=list)
    confidence: float = Field(ge=0.0, le=1.0)
    guardrail_triggered: bool = False
    guardrail_message: Optional[str] = None


# ==================== API Request/Response Schemas ====================

class ResumeUploadRequest(BaseModel):
    """Request for resume upload (base64 encoded file)"""
    file_content: str  # base64 encoded
    file_name: str
    file_type: str  # pdf, docx


class JDSubmitRequest(BaseModel):
    """Request for job description submission"""
    job_title: str
    description_text: str
    department: Optional[str] = None


class ScreeningRequest(BaseModel):
    """Request for full screening pipeline"""
    resume_id: str
    job_id: str


class ScreeningResponse(BaseModel):
    """Complete screening response"""
    candidate: Candidate
    fit_analysis: FitAnalysisResult
    interview_questions: InterviewQuestionSet
    processing_time_ms: float
