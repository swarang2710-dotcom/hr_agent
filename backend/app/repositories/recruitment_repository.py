"""
Database Repository Pattern for Recruitment System

Provides async CRUD operations for all database models.
"""
import uuid
import hashlib
import base64
from datetime import datetime
from typing import Optional, List, Dict, Any
from sqlalchemy import select, update, delete, func, and_, or_, Integer
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.database_models import (
    Job, Resume, Candidate, ChatFeedback, ScreeningFeedback,
    QuestionFeedback, ChatbotSession, ChatbotMessage,
    FAQDocument, TrainingExample, AuditLog
)


class BaseRepository:
    """Base repository with common operations."""
    
    def __init__(self, session: AsyncSession):
        self.session = session
    
    async def commit(self):
        """Commit the current transaction."""
        await self.session.commit()
    
    async def rollback(self):
        """Rollback the current transaction."""
        await self.session.rollback()


class JobRepository(BaseRepository):
    """Repository for Job CRUD operations."""
    
    async def create(self, **kwargs) -> Job:
        """Create a new job posting."""
        job = Job(**kwargs)
        self.session.add(job)
        await self.session.flush()
        return job
    
    async def get_by_id(self, job_id: uuid.UUID) -> Optional[Job]:
        """Get a job by ID."""
        result = await self.session.execute(
            select(Job).where(Job.id == job_id)
        )
        return result.scalar_one_or_none()
    
    async def get_all_active(self, skip: int = 0, limit: int = 100) -> List[Job]:
        """Get all active jobs."""
        result = await self.session.execute(
            select(Job)
            .where(Job.status == "active")
            .order_by(Job.created_at.desc())
            .offset(skip)
            .limit(limit)
        )
        return result.scalars().all()
    
    async def update(self, job_id: uuid.UUID, **kwargs) -> Optional[Job]:
        """Update a job."""
        await self.session.execute(
            update(Job).where(Job.id == job_id).values(**kwargs)
        )
        return await self.get_by_id(job_id)
    
    async def delete(self, job_id: uuid.UUID) -> bool:
        """Delete a job (soft delete by setting status)."""
        await self.session.execute(
            update(Job).where(Job.id == job_id).values(status="deleted")
        )
        return True


class ResumeRepository(BaseRepository):
    """Repository for Resume CRUD operations."""
    
    async def create(self, file_content: Optional[bytes] = None, **kwargs) -> Resume:
        """Create a new resume record."""
        # Hash file content for deduplication
        if file_content:
            kwargs["file_hash"] = hashlib.sha256(file_content).hexdigest()
            kwargs["file_content"] = base64.b64encode(file_content).decode("utf-8")
        
        resume = Resume(**kwargs)
        self.session.add(resume)
        await self.session.flush()
        return resume
    
    async def get_by_id(self, resume_id: uuid.UUID) -> Optional[Resume]:
        """Get a resume by ID."""
        result = await self.session.execute(
            select(Resume).where(Resume.id == resume_id)
        )
        return result.scalar_one_or_none()
    
    async def get_by_email(self, email: str) -> Optional[Resume]:
        """Get the latest resume by email."""
        result = await self.session.execute(
            select(Resume)
            .where(Resume.email == email)
            .order_by(Resume.created_at.desc())
            .limit(1)
        )
        return result.scalar_one_or_none()
    
    async def get_by_hash(self, file_hash: str) -> Optional[Resume]:
        """Get resume by file hash (for deduplication)."""
        result = await self.session.execute(
            select(Resume).where(Resume.file_hash == file_hash)
        )
        return result.scalar_one_or_none()
    
    async def search(
        self,
        skills: Optional[List[str]] = None,
        min_experience: Optional[float] = None,
        skip: int = 0,
        limit: int = 100
    ) -> List[Resume]:
        """Search resumes by criteria."""
        query = select(Resume)
        
        if min_experience:
            query = query.where(Resume.total_experience_years >= min_experience)
        
        result = await self.session.execute(
            query.order_by(Resume.created_at.desc()).offset(skip).limit(limit)
        )
        return result.scalars().all()


class CandidateRepository(BaseRepository):
    """Repository for Candidate CRUD operations."""
    
    async def create(self, **kwargs) -> Candidate:
        """Create a new candidate screening record."""
        candidate = Candidate(**kwargs)
        self.session.add(candidate)
        await self.session.flush()
        return candidate
    
    async def get_by_id(self, candidate_id: uuid.UUID) -> Optional[Candidate]:
        """Get a candidate by ID with relationships."""
        result = await self.session.execute(
            select(Candidate)
            .options(
                selectinload(Candidate.resume),
                selectinload(Candidate.job),
                selectinload(Candidate.screening_feedback)
            )
            .where(Candidate.id == candidate_id)
        )
        return result.scalar_one_or_none()
    
    async def get_by_job(
        self,
        job_id: uuid.UUID,
        status: Optional[str] = None,
        classification: Optional[str] = None,
        skip: int = 0,
        limit: int = 100
    ) -> List[Candidate]:
        """Get candidates for a job."""
        query = select(Candidate).where(Candidate.job_id == job_id)
        
        if status:
            query = query.where(Candidate.status == status)
        if classification:
            query = query.where(Candidate.classification == classification)
        
        result = await self.session.execute(
            query.order_by(Candidate.confidence_score.desc()).offset(skip).limit(limit)
        )
        return result.scalars().all()
    
    async def update(self, candidate_id: uuid.UUID, **kwargs) -> Optional[Candidate]:
        """Update a candidate."""
        await self.session.execute(
            update(Candidate).where(Candidate.id == candidate_id).values(**kwargs)
        )
        return await self.get_by_id(candidate_id)
    
    async def update_status(self, candidate_id: uuid.UUID, status: str) -> bool:
        """Update candidate status."""
        await self.session.execute(
            update(Candidate)
            .where(Candidate.id == candidate_id)
            .values(status=status, updated_at=datetime.utcnow())
        )
        return True
    
    async def get_statistics(self, job_id: Optional[uuid.UUID] = None) -> Dict[str, Any]:
        """Get candidate statistics."""
        query = select(
            Candidate.classification,
            func.count(Candidate.id).label("count"),
            func.avg(Candidate.confidence_score).label("avg_confidence")
        )
        
        if job_id:
            query = query.where(Candidate.job_id == job_id)
        
        result = await self.session.execute(query.group_by(Candidate.classification))
        
        stats = {}
        for row in result:
            stats[row.classification or "unclassified"] = {
                "count": row.count,
                "avg_confidence": float(row.avg_confidence) if row.avg_confidence else 0
            }
        return stats


class FeedbackRepository(BaseRepository):
    """Repository for all feedback types."""
    
    # Chat Feedback
    async def create_chat_feedback(self, **kwargs) -> ChatFeedback:
        """Create chat feedback."""
        feedback = ChatFeedback(**kwargs)
        self.session.add(feedback)
        await self.session.flush()
        return feedback
    
    async def get_chat_feedback_by_rating(
        self,
        min_rating: int = 1,
        max_rating: int = 5,
        limit: int = 100
    ) -> List[ChatFeedback]:
        """Get chat feedback by rating range."""
        result = await self.session.execute(
            select(ChatFeedback)
            .where(and_(
                ChatFeedback.rating >= min_rating,
                ChatFeedback.rating <= max_rating
            ))
            .order_by(ChatFeedback.created_at.desc())
            .limit(limit)
        )
        return result.scalars().all()
    
    # Screening Feedback
    async def create_screening_feedback(self, **kwargs) -> ScreeningFeedback:
        """Create screening feedback."""
        feedback = ScreeningFeedback(**kwargs)
        self.session.add(feedback)
        await self.session.flush()
        return feedback
    
    async def get_screening_accuracy(self) -> Dict[str, float]:
        """Calculate screening accuracy based on feedback."""
        result = await self.session.execute(
            select(
                func.count(ScreeningFeedback.id).label("total"),
                func.sum(
                    func.cast(ScreeningFeedback.is_correct, Integer)
                ).label("correct")
            )
            .where(ScreeningFeedback.is_correct.isnot(None))
        )
        row = result.first()
        
        if row and row.total > 0:
            return {
                "total": row.total,
                "correct": row.correct or 0,
                "accuracy": (row.correct or 0) / row.total
            }
        return {"total": 0, "correct": 0, "accuracy": 0}
    
    # Question Feedback
    async def create_question_feedback(self, **kwargs) -> QuestionFeedback:
        """Create question feedback."""
        feedback = QuestionFeedback(**kwargs)
        self.session.add(feedback)
        await self.session.flush()
        return feedback
    
    async def get_low_rated_questions(self, threshold: int = 3) -> List[QuestionFeedback]:
        """Get questions with low ratings for improvement."""
        result = await self.session.execute(
            select(QuestionFeedback)
            .where(QuestionFeedback.rating < threshold)
            .order_by(QuestionFeedback.created_at.desc())
        )
        return result.scalars().all()


class ChatbotSessionRepository(BaseRepository):
    """Repository for chatbot sessions and messages."""
    
    async def create_session(self, candidate_id: uuid.UUID) -> ChatbotSession:
        """Create a new chatbot session."""
        session_token = str(uuid.uuid4())
        session = ChatbotSession(
            candidate_id=candidate_id,
            session_token=session_token
        )
        self.session.add(session)
        await self.session.flush()
        return session
    
    async def get_session(self, session_id: uuid.UUID) -> Optional[ChatbotSession]:
        """Get a session with messages."""
        result = await self.session.execute(
            select(ChatbotSession)
            .options(selectinload(ChatbotSession.messages))
            .where(ChatbotSession.id == session_id)
        )
        return result.scalar_one_or_none()
    
    async def get_by_token(self, token: str) -> Optional[ChatbotSession]:
        """Get session by token."""
        result = await self.session.execute(
            select(ChatbotSession)
            .options(selectinload(ChatbotSession.messages))
            .where(ChatbotSession.session_token == token)
        )
        return result.scalar_one_or_none()
    
    async def add_message(
        self,
        session_id: uuid.UUID,
        role: str,
        content: str,
        sources: Optional[List[str]] = None,
        confidence: Optional[float] = None,
        guardrail_triggered: bool = False
    ) -> ChatbotMessage:
        """Add a message to a session."""
        message = ChatbotMessage(
            session_id=session_id,
            role=role,
            content=content,
            sources=sources or [],
            confidence=confidence,
            guardrail_triggered=guardrail_triggered
        )
        self.session.add(message)
        await self.session.flush()
        return message
    
    async def rate_message(self, message_id: int, rating: int) -> bool:
        """Rate a chatbot message."""
        await self.session.execute(
            update(ChatbotMessage)
            .where(ChatbotMessage.id == message_id)
            .values(rating=rating)
        )
        return True
    
    async def end_session(self, session_id: uuid.UUID) -> bool:
        """End a chatbot session."""
        await self.session.execute(
            update(ChatbotSession)
            .where(ChatbotSession.id == session_id)
            .values(is_active=False, ended_at=datetime.utcnow())
        )
        return True


class FAQRepository(BaseRepository):
    """Repository for FAQ documents."""
    
    async def create(self, **kwargs) -> FAQDocument:
        """Create a new FAQ document."""
        faq = FAQDocument(**kwargs)
        self.session.add(faq)
        await self.session.flush()
        return faq
    
    async def get_all_active(self) -> List[FAQDocument]:
        """Get all active FAQ documents."""
        result = await self.session.execute(
            select(FAQDocument)
            .where(FAQDocument.is_active == True)
            .order_by(FAQDocument.topic)
        )
        return result.scalars().all()
    
    async def get_by_topic(self, topic: str) -> List[FAQDocument]:
        """Get FAQs by topic."""
        result = await self.session.execute(
            select(FAQDocument)
            .where(and_(
                FAQDocument.topic == topic,
                FAQDocument.is_active == True
            ))
        )
        return result.scalars().all()
    
    async def update_helpfulness(
        self,
        faq_id: int,
        is_helpful: bool
    ) -> bool:
        """Update FAQ helpfulness count."""
        if is_helpful:
            await self.session.execute(
                update(FAQDocument)
                .where(FAQDocument.id == faq_id)
                .values(helpful_count=FAQDocument.helpful_count + 1)
            )
        else:
            await self.session.execute(
                update(FAQDocument)
                .where(FAQDocument.id == faq_id)
                .values(not_helpful_count=FAQDocument.not_helpful_count + 1)
            )
        return True
    
    async def increment_view(self, faq_id: int) -> bool:
        """Increment view count."""
        await self.session.execute(
            update(FAQDocument)
            .where(FAQDocument.id == faq_id)
            .values(view_count=FAQDocument.view_count + 1)
        )
        return True


class TrainingDataRepository(BaseRepository):
    """Repository for training data collection."""
    
    async def create(self, **kwargs) -> TrainingExample:
        """Create a new training example."""
        example = TrainingExample(**kwargs)
        self.session.add(example)
        await self.session.flush()
        return example
    
    async def get_validated_examples(
        self,
        task_type: Optional[str] = None,
        limit: int = 1000
    ) -> List[TrainingExample]:
        """Get validated training examples."""
        query = select(TrainingExample).where(TrainingExample.is_validated == True)
        
        if task_type:
            query = query.where(TrainingExample.task_type == task_type)
        
        result = await self.session.execute(
            query.order_by(TrainingExample.quality_score.desc()).limit(limit)
        )
        return result.scalars().all()
    
    async def create_from_feedback(
        self,
        input_text: str,
        output_text: str,
        task_type: str,
        rating: int
    ) -> TrainingExample:
        """Create training example from user feedback."""
        # Only create examples from high-rated feedback
        if rating >= 4:
            return await self.create(
                input_text=input_text,
                output_text=output_text,
                task_type=task_type,
                source="feedback",
                quality_score=rating / 5.0
            )
        return None
    
    async def mark_as_used(self, example_ids: List[int]) -> bool:
        """Mark examples as used in training."""
        await self.session.execute(
            update(TrainingExample)
            .where(TrainingExample.id.in_(example_ids))
            .values(used_in_training=True)
        )
        return True


class AuditLogRepository(BaseRepository):
    """Repository for audit logging."""
    
    async def log(
        self,
        entity_type: str,
        entity_id: str,
        action: str,
        old_values: Optional[Dict] = None,
        new_values: Optional[Dict] = None,
        performed_by: Optional[str] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None
    ) -> AuditLog:
        """Create an audit log entry."""
        log_entry = AuditLog(
            entity_type=entity_type,
            entity_id=entity_id,
            action=action,
            old_values=old_values,
            new_values=new_values,
            performed_by=performed_by,
            ip_address=ip_address,
            user_agent=user_agent
        )
        self.session.add(log_entry)
        await self.session.flush()
        return log_entry


# ==================== Unit of Work Pattern ====================

class UnitOfWork:
    """
    Unit of Work pattern for managing database transactions.
    
    Usage:
        async with UnitOfWork(session) as uow:
            job = await uow.jobs.create(title="Developer")
            candidate = await uow.candidates.create(job_id=job.id, ...)
            await uow.commit()
    """
    
    def __init__(self, session: AsyncSession):
        self.session = session
        self.jobs = JobRepository(session)
        self.resumes = ResumeRepository(session)
        self.candidates = CandidateRepository(session)
        self.feedback = FeedbackRepository(session)
        self.chatbot = ChatbotSessionRepository(session)
        self.faq = FAQRepository(session)
        self.training = TrainingDataRepository(session)
        self.audit = AuditLogRepository(session)
    
    async def __aenter__(self):
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if exc_type:
            await self.session.rollback()
        else:
            await self.session.commit()
    
    async def commit(self):
        await self.session.commit()
    
    async def rollback(self):
        await self.session.rollback()
