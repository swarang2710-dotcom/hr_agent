"""
SQLAlchemy Database Models for HR Chatbot and Recruitment System

Defines all database tables for storing resumes, candidates, jobs,
feedback, and chatbot interactions.
"""
import uuid
from datetime import datetime
from typing import Optional, List
from sqlalchemy import (
    Column, String, Text, Float, Integer, Boolean, DateTime,
    ForeignKey, JSON, Enum as SQLEnum, Index, CheckConstraint
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship, Mapped, mapped_column
from sqlalchemy.sql import func

from app.config.database import Base


# ==================== Enums ====================

import enum

class CandidateStatusEnum(str, enum.Enum):
    PENDING = "pending"
    SCREENING = "screening"
    SELECTED = "selected"
    REJECTED = "rejected"
    INTERVIEW_SCHEDULED = "interview_scheduled"


class FitClassificationEnum(str, enum.Enum):
    GOOD_FIT = "good_fit"
    PARTIAL_FIT = "partial_fit"
    BAD_FIT = "bad_fit"


class SkillCategoryEnum(str, enum.Enum):
    TECHNICAL = "technical"
    TOOLS_FRAMEWORKS = "tools_frameworks"
    SOFT_SKILLS = "soft_skills"


# ==================== Job Model ====================

class Job(Base):
    """Job posting/description model."""
    __tablename__ = "jobs"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    title = Column(String(255), nullable=False)
    department = Column(String(100))
    required_skills = Column(JSON, default=list)
    preferred_skills = Column(JSON, default=list)
    experience_min_years = Column(Float)
    experience_max_years = Column(Float)
    education_requirements = Column(JSON, default=list)
    responsibilities = Column(JSON, default=list)
    certifications_required = Column(JSON, default=list)
    certifications_preferred = Column(JSON, default=list)
    raw_text = Column(Text)
    status = Column(String(50), default="active")
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    candidates = relationship("Candidate", back_populates="job")
    
    __table_args__ = (
        Index("idx_jobs_status", "status"),
        Index("idx_jobs_created_at", "created_at"),
    )


# ==================== Resume Model ====================

class Resume(Base):
    """Extracted resume information model."""
    __tablename__ = "resumes"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    candidate_name = Column(String(255), nullable=False)
    email = Column(String(255))
    phone = Column(String(50))
    linkedin = Column(String(500))
    location = Column(String(255))
    summary = Column(Text)
    education = Column(JSON, default=list)
    work_experience = Column(JSON, default=list)
    skills = Column(JSON, default=list)
    certifications = Column(JSON, default=list)
    languages = Column(JSON, default=list)
    total_experience_years = Column(Float)
    raw_text = Column(Text)
    extraction_confidence = Column(Float, default=1.0)
    file_name = Column(String(255))
    file_content = Column(Text)  # Base64 encoded file content
    file_hash = Column(String(64))  # For deduplication
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    candidates = relationship("Candidate", back_populates="resume")
    
    __table_args__ = (
        Index("idx_resumes_email", "email"),
        Index("idx_resumes_candidate_name", "candidate_name"),
        Index("idx_resumes_created_at", "created_at"),
    )


# ==================== Candidate Model ====================

class Candidate(Base):
    """Candidate screening record model."""
    __tablename__ = "candidates"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    resume_id = Column(UUID(as_uuid=True), ForeignKey("resumes.id", ondelete="SET NULL"))
    job_id = Column(UUID(as_uuid=True), ForeignKey("jobs.id", ondelete="SET NULL"))
    name = Column(String(255), nullable=False)
    status = Column(String(50), default="pending")
    classification = Column(String(50))  # good_fit, partial_fit, bad_fit
    confidence_score = Column(Float)
    scoring_breakdown = Column(JSON)
    matching_result = Column(JSON)
    strengths = Column(JSON, default=list)
    weaknesses = Column(JSON, default=list)
    rationale = Column(JSON, default=list)
    recommendation = Column(Text)
    interview_questions = Column(JSON)
    notes = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    resume = relationship("Resume", back_populates="candidates")
    job = relationship("Job", back_populates="candidates")
    chatbot_sessions = relationship("ChatbotSession", back_populates="candidate")
    screening_feedback = relationship("ScreeningFeedback", back_populates="candidate")
    
    __table_args__ = (
        Index("idx_candidates_status", "status"),
        Index("idx_candidates_job_id", "job_id"),
        Index("idx_candidates_classification", "classification"),
        Index("idx_candidates_created_at", "created_at"),
        CheckConstraint(
            "status IN ('pending', 'screening', 'selected', 'rejected', 'interview_scheduled')",
            name="valid_status"
        ),
    )


# ==================== Feedback Models ====================

class ChatFeedback(Base):
    """Feedback for general HR chatbot responses."""
    __tablename__ = "chat_feedback"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    query = Column(Text, nullable=False)
    answer = Column(Text, nullable=False)
    confidence = Column(Float)
    rating = Column(Integer)  # 1-5 scale
    feedback_text = Column(Text)  # Optional user comments
    model_version = Column(String(100))
    session_id = Column(String(100))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    __table_args__ = (
        Index("idx_chat_feedback_rating", "rating"),
        Index("idx_chat_feedback_created_at", "created_at"),
        CheckConstraint("rating >= 1 AND rating <= 5", name="valid_rating"),
    )


class ScreeningFeedback(Base):
    """Feedback for screening results and recommendations."""
    __tablename__ = "screening_feedback"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    candidate_id = Column(UUID(as_uuid=True), ForeignKey("candidates.id", ondelete="CASCADE"))
    feedback_type = Column(String(50))  # 'fit_analysis', 'questions', 'recommendation'
    rating = Column(Integer)  # 1-5 scale
    feedback_text = Column(Text)
    is_correct = Column(Boolean)  # Was the AI assessment correct?
    actual_outcome = Column(String(50))  # What actually happened with candidate
    reviewer = Column(String(255))  # Who provided feedback
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    candidate = relationship("Candidate", back_populates="screening_feedback")
    
    __table_args__ = (
        Index("idx_screening_feedback_candidate_id", "candidate_id"),
        Index("idx_screening_feedback_type", "feedback_type"),
        CheckConstraint("rating >= 1 AND rating <= 5", name="valid_screening_rating"),
    )


class QuestionFeedback(Base):
    """Feedback for generated interview questions."""
    __tablename__ = "question_feedback"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    candidate_id = Column(UUID(as_uuid=True), ForeignKey("candidates.id", ondelete="SET NULL"))
    question_text = Column(Text, nullable=False)
    question_type = Column(String(50))  # technical, scenario, behavioral
    skill_focus = Column(String(100))
    rating = Column(Integer)  # 1-5 scale
    is_relevant = Column(Boolean)  # Was the question relevant?
    is_appropriate_difficulty = Column(Boolean)
    feedback_text = Column(Text)
    suggested_improvement = Column(Text)
    reviewer = Column(String(255))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    __table_args__ = (
        Index("idx_question_feedback_rating", "rating"),
        Index("idx_question_feedback_type", "question_type"),
        CheckConstraint("rating >= 1 AND rating <= 5", name="valid_question_rating"),
    )


# ==================== Chatbot Session Models ====================

class ChatbotSession(Base):
    """Chatbot conversation session."""
    __tablename__ = "chatbot_sessions"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    candidate_id = Column(UUID(as_uuid=True), ForeignKey("candidates.id", ondelete="CASCADE"))
    session_token = Column(String(100), unique=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    ended_at = Column(DateTime(timezone=True))
    
    # Relationships
    candidate = relationship("Candidate", back_populates="chatbot_sessions")
    messages = relationship("ChatbotMessage", back_populates="session", cascade="all, delete-orphan")
    
    __table_args__ = (
        Index("idx_chatbot_sessions_candidate_id", "candidate_id"),
    )


class ChatbotMessage(Base):
    """Individual chatbot message."""
    __tablename__ = "chatbot_messages"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    session_id = Column(UUID(as_uuid=True), ForeignKey("chatbot_sessions.id", ondelete="CASCADE"))
    role = Column(String(20), nullable=False)  # 'user' or 'assistant'
    content = Column(Text, nullable=False)
    sources = Column(JSON, default=list)
    confidence = Column(Float)
    guardrail_triggered = Column(Boolean, default=False)
    rating = Column(Integer)  # User rating for this specific message
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    session = relationship("ChatbotSession", back_populates="messages")
    
    __table_args__ = (
        Index("idx_chatbot_messages_session_id", "session_id"),
    )


# ==================== Skills Taxonomy ====================

class SkillTaxonomy(Base):
    """Skill normalization and categorization reference."""
    __tablename__ = "skills_taxonomy"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    skill_name = Column(String(100), nullable=False, unique=True)
    normalized_name = Column(String(100), nullable=False)
    category = Column(String(50), nullable=False)  # technical, tools_frameworks, soft_skills
    aliases = Column(JSON, default=list)
    description = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    __table_args__ = (
        Index("idx_skills_taxonomy_category", "category"),
        Index("idx_skills_taxonomy_normalized", "normalized_name"),
    )


# ==================== FAQ Documents ====================

class FAQDocument(Base):
    """FAQ documents for chatbot RAG."""
    __tablename__ = "faq_documents"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    topic = Column(String(100), nullable=False)
    question = Column(Text, nullable=False)
    answer = Column(Text, nullable=False)
    tags = Column(JSON, default=list)
    embedding = Column(JSON)  # Store embedding vector for similarity search
    is_active = Column(Boolean, default=True)
    view_count = Column(Integer, default=0)  # Track popularity
    helpful_count = Column(Integer, default=0)
    not_helpful_count = Column(Integer, default=0)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    __table_args__ = (
        Index("idx_faq_documents_topic", "topic"),
        Index("idx_faq_documents_is_active", "is_active"),
    )


# ==================== Training Data ====================

class TrainingExample(Base):
    """Collected training examples for model improvement."""
    __tablename__ = "training_examples"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    input_text = Column(Text, nullable=False)
    output_text = Column(Text, nullable=False)
    task_type = Column(String(50))  # question_generation, hr_faq, skill_extraction, etc.
    source = Column(String(50))  # manual, feedback, synthetic
    quality_score = Column(Float)  # Based on feedback ratings
    is_validated = Column(Boolean, default=False)
    validated_by = Column(String(255))
    used_in_training = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    __table_args__ = (
        Index("idx_training_examples_task_type", "task_type"),
        Index("idx_training_examples_is_validated", "is_validated"),
    )


# ==================== Audit Log ====================

class AuditLog(Base):
    """Audit log for tracking all important actions."""
    __tablename__ = "audit_log"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    entity_type = Column(String(50), nullable=False)  # candidate, job, feedback, etc.
    entity_id = Column(String(100))
    action = Column(String(100), nullable=False)  # create, update, delete, screen, etc.
    old_values = Column(JSON)
    new_values = Column(JSON)
    performed_by = Column(String(255))
    ip_address = Column(String(50))
    user_agent = Column(String(500))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    __table_args__ = (
        Index("idx_audit_log_entity", "entity_type", "entity_id"),
        Index("idx_audit_log_action", "action"),
        Index("idx_audit_log_created_at", "created_at"),
    )


# ==================== Policy Chatbot (HR Chatbot) Models ====================
# Model: FLAN-T5 (checkpoints/flan_finetuned/)

class PolicyChatbotLog(Base):
    """Logs ALL queries and responses from the HR Policy Chatbot for self-learning."""
    __tablename__ = "policy_chatbot_logs"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    session_id = Column(String(100))
    query = Column(Text, nullable=False)
    response = Column(Text, nullable=False)
    confidence = Column(Float)
    model_checkpoint = Column(String(255), default="checkpoints/flan_finetuned/")
    response_time_ms = Column(Float)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationship to feedback
    feedback = relationship("PolicyChatbotFeedback", back_populates="log", uselist=False)
    
    __table_args__ = (
        Index("idx_policy_chatbot_logs_created_at", "created_at"),
        Index("idx_policy_chatbot_logs_session_id", "session_id"),
    )


class PolicyChatbotFeedback(Base):
    """Thumbs Up/Down feedback for Policy Chatbot responses."""
    __tablename__ = "policy_chatbot_feedback"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    log_id = Column(Integer, ForeignKey("policy_chatbot_logs.id", ondelete="CASCADE"))
    query = Column(Text, nullable=False)
    response = Column(Text, nullable=False)
    thumbs_up = Column(Boolean, nullable=False)  # TRUE = thumbs up, FALSE = thumbs down
    feedback_text = Column(Text)  # Optional detailed feedback
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationship
    log = relationship("PolicyChatbotLog", back_populates="feedback")
    
    __table_args__ = (
        Index("idx_policy_feedback_thumbs", "thumbs_up"),
        Index("idx_policy_feedback_created_at", "created_at"),
    )


# ==================== Question Recommender Models ====================
# Model: FLAN-T5 (checkpoints/question_gen_finetuned/)

class QuestionRecommenderLog(Base):
    """Logs ALL generated questions from Question Recommender for self-learning."""
    __tablename__ = "question_recommender_logs"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    job_title = Column(String(255), nullable=False)
    skills = Column(JSON, default=list)
    num_questions_requested = Column(Integer)
    categories = Column(JSON, default=list)
    generated_questions = Column(JSON, nullable=False)  # Array of generated questions
    model_checkpoint = Column(String(255), default="checkpoints/question_gen_finetuned/")
    generation_time_ms = Column(Float)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationship to feedback
    feedback_items = relationship("QuestionRecommenderFeedback", back_populates="log")
    
    __table_args__ = (
        Index("idx_question_recommender_logs_created_at", "created_at"),
        Index("idx_question_recommender_logs_job_title", "job_title"),
    )


class QuestionRecommenderFeedback(Base):
    """Thumbs Up/Down feedback for each generated question."""
    __tablename__ = "question_recommender_feedback"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    log_id = Column(Integer, ForeignKey("question_recommender_logs.id", ondelete="SET NULL"))
    question_text = Column(Text, nullable=False)
    job_title = Column(String(255))
    category = Column(String(50))  # technical, behavioral, scenario
    skill = Column(String(100))
    thumbs_up = Column(Boolean, nullable=False)  # TRUE = thumbs up, FALSE = thumbs down
    feedback_text = Column(Text)  # Optional detailed feedback
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationship
    log = relationship("QuestionRecommenderLog", back_populates="feedback_items")
    
    __table_args__ = (
        Index("idx_question_feedback_thumbs", "thumbs_up"),
        Index("idx_question_feedback_category", "category"),
        Index("idx_question_feedback_created_at", "created_at"),
    )


# ==================== FAQ Chatbot (Candidate Portal) Models ====================
# Model: sentence-transformers/all-MiniLM-L6-v2

class FAQChatbotLog(Base):
    """Logs ALL queries and responses from FAQ Chatbot for self-learning."""
    __tablename__ = "faq_chatbot_logs"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    session_id = Column(String(100))
    query = Column(Text, nullable=False)
    response = Column(Text, nullable=False)
    confidence = Column(Float)
    sources = Column(JSON, default=list)
    is_hr_related = Column(Boolean, default=True)
    is_blocked = Column(Boolean, default=False)
    model_used = Column(String(255), default="sentence-transformers/all-MiniLM-L6-v2")
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationship to feedback
    feedback = relationship("FAQChatbotFeedback", back_populates="log", uselist=False)
    
    __table_args__ = (
        Index("idx_faq_chatbot_logs_created_at", "created_at"),
        Index("idx_faq_chatbot_logs_session_id", "session_id"),
    )


class FAQChatbotFeedback(Base):
    """Thumbs Up/Down feedback for FAQ Chatbot responses."""
    __tablename__ = "faq_chatbot_feedback"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    log_id = Column(Integer, ForeignKey("faq_chatbot_logs.id", ondelete="CASCADE"))
    query = Column(Text, nullable=False)
    response = Column(Text, nullable=False)
    thumbs_up = Column(Boolean, nullable=False)  # TRUE = thumbs up, FALSE = thumbs down
    feedback_text = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationship
    log = relationship("FAQChatbotLog", back_populates="feedback")
    
    __table_args__ = (
        Index("idx_faq_feedback_thumbs", "thumbs_up"),
        Index("idx_faq_feedback_created_at", "created_at"),
    )
