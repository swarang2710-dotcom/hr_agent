"""
Recruitment screening module.

This module provides an end-to-end AI Agent-based recruitment screening system.

Components:
- Resume Processor: PDF/DOCX parsing with OCR fallback
- Skill Extractor: Skill normalization and categorization
- JD Matcher: Semantic matching between resumes and job descriptions
- Fit Analyzer: Candidate classification with explainable rationale
- Question Generator: HR interview question generation
- Candidate Chatbot: RAG-based chatbot for selected candidates
- Recruitment Agent: Orchestrator for the full pipeline
"""
from .agent import RecruitmentAgent, get_recruitment_agent

__all__ = [
    "RecruitmentAgent",
    "get_recruitment_agent",
]
