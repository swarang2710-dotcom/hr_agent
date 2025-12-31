"""
Database-backed services for HR Recruitment System.

Provides async services that integrate the recruitment agent with database persistence.
"""
from app.services.recruitment_service import RecruitmentService, get_recruitment_service

__all__ = ["RecruitmentService", "get_recruitment_service"]
