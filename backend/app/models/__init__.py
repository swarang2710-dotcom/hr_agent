"""
Database Models Package

Exports all SQLAlchemy models for the HR Chatbot and Recruitment System.
"""
from app.models.database_models import (
    # Jobs
    Job,
    
    # Resumes
    Resume,
    
    # Candidates
    Candidate,
    
    # Feedback
    ChatFeedback,
    ScreeningFeedback,
    QuestionFeedback,
    
    # Chatbot
    ChatbotSession,
    ChatbotMessage,
    
    # Reference Data
    SkillTaxonomy,
    FAQDocument,
    
    # Training
    TrainingExample,
    
    # Audit
    AuditLog,
    
    # Enums
    CandidateStatusEnum,
    FitClassificationEnum,
    SkillCategoryEnum,
)

__all__ = [
    "Job",
    "Resume",
    "Candidate",
    "ChatFeedback",
    "ScreeningFeedback",
    "QuestionFeedback",
    "ChatbotSession",
    "ChatbotMessage",
    "SkillTaxonomy",
    "FAQDocument",
    "TrainingExample",
    "AuditLog",
    "CandidateStatusEnum",
    "FitClassificationEnum",
    "SkillCategoryEnum",
]
