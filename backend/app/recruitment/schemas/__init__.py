"""
Schemas package for recruitment screening system.
"""
from .base import (
    # Enums
    SkillCategory,
    FitClassification,
    CandidateStatus,
    # Resume
    ContactDetails,
    Education,
    WorkExperience,
    Certification,
    Skill,
    ExtractedResume,
    # Job Description
    ExperienceRequirement,
    JDRequirements,
    # Matching
    SkillMatch,
    MatchingResult,
    ScoringBreakdown,
    FitAnalysisResult,
    # Interview
    InterviewQuestion,
    InterviewQuestionSet,
    # Candidate
    Candidate,
    # Chatbot
    ChatbotQuery,
    ChatbotResponse,
    # API
    ResumeUploadRequest,
    JDSubmitRequest,
    ScreeningRequest,
    ScreeningResponse,
)

__all__ = [
    "SkillCategory",
    "FitClassification",
    "CandidateStatus",
    "ContactDetails",
    "Education",
    "WorkExperience",
    "Certification",
    "Skill",
    "ExtractedResume",
    "ExperienceRequirement",
    "JDRequirements",
    "SkillMatch",
    "MatchingResult",
    "ScoringBreakdown",
    "FitAnalysisResult",
    "InterviewQuestion",
    "InterviewQuestionSet",
    "Candidate",
    "ChatbotQuery",
    "ChatbotResponse",
    "ResumeUploadRequest",
    "JDSubmitRequest",
    "ScreeningRequest",
    "ScreeningResponse",
]
