"""
JD Matcher Service

Extracts requirements from Job Descriptions and performs semantic matching
with candidate resume skills.
"""
import re
from typing import List, Dict, Tuple, Optional
from functools import lru_cache
import numpy as np

from sentence_transformers import SentenceTransformer

from app.recruitment.schemas import (
    JDRequirements,
    ExperienceRequirement,
    ExtractedResume,
    Skill,
    SkillMatch,
    MatchingResult,
)
from app.utils.logging_config import get_recruitment_logger

logger = get_recruitment_logger()


class JDMatcher:
    """
    Service for parsing Job Descriptions and matching candidates against them.
    Uses semantic similarity for intelligent skill matching.
    """
    
    # Common skill section headers in JDs
    SKILL_SECTION_PATTERNS = [
        r'(?:required|must\s+have)\s+(?:skills|qualifications|requirements)[:\s]*\n?(.*?)(?=\n\s*(?:preferred|nice|bonus|experience|education|responsib)|$)',
        r'(?:you\s+(?:have|bring|should\s+have))[:\s]*\n?(.*?)(?=\n\s*(?:preferred|nice|bonus|what\s+we|responsib)|$)',
        r'(?:qualifications|requirements)[:\s]*\n?(.*?)(?=\n\s*(?:preferred|nice|bonus|experience|responsib)|$)',
    ]
    
    PREFERRED_SECTION_PATTERNS = [
        r'(?:preferred|nice\s+to\s+have|bonus|desired)[:\s]*\n?(.*?)(?=\n\s*(?:experience|education|responsib|benefit|what\s+we)|$)',
        r'(?:plus|advantage)[:\s]*\n?(.*?)(?=\n\s*(?:experience|education|responsib|benefit)|$)',
    ]
    
    EXPERIENCE_PATTERNS = [
        r'(\d+)\+?\s*(?:years?|yrs?)(?:\s+of)?\s+(?:experience|exp)',
        r'(\d+)\s*[-–]\s*(\d+)\s*(?:years?|yrs?)(?:\s+of)?\s+(?:experience|exp)',
        r'(?:experience|exp)[:\s]*(\d+)\+?\s*(?:years?|yrs?)',
        r'(?:minimum|min|at\s+least)\s*(\d+)\s*(?:years?|yrs?)',
    ]
    
    def __init__(self, model_name: str = 'all-MiniLM-L6-v2'):
        """Initialize with semantic embedding model."""
        self._embedding_model = None
        self._model_name = model_name
        logger.info("JDMatcher initialized")
    
    @property
    def embedding_model(self) -> SentenceTransformer:
        """Lazy load embedding model."""
        if self._embedding_model is None:
            logger.info(f"Loading embedding model: {self._model_name}")
            self._embedding_model = SentenceTransformer(self._model_name)
        return self._embedding_model
    
    def parse_job_description(self, jd_text: str, job_title: str = "") -> JDRequirements:
        """
        Parse a job description and extract structured requirements.
        
        Args:
            jd_text: Raw job description text
            job_title: Job title (optional, will extract if not provided)
            
        Returns:
            Structured JD requirements
        """
        logger.info(f"Parsing job description: {job_title or 'Unknown'}")
        
        # Extract job title if not provided
        if not job_title:
            job_title = self._extract_job_title(jd_text)
        
        # Extract required skills
        required_skills = self._extract_required_skills(jd_text)
        
        # Extract preferred skills
        preferred_skills = self._extract_preferred_skills(jd_text)
        
        # Extract experience requirements
        experience = self._extract_experience_requirement(jd_text)
        
        # Extract education requirements
        education = self._extract_education_requirements(jd_text)
        
        # Extract responsibilities
        responsibilities = self._extract_responsibilities(jd_text)
        
        # Extract certifications
        required_certs, preferred_certs = self._extract_certifications(jd_text)
        
        return JDRequirements(
            job_title=job_title,
            required_skills=required_skills,
            preferred_skills=preferred_skills,
            experience_requirement=experience,
            education_requirements=education,
            responsibilities=responsibilities,
            certifications_required=required_certs,
            certifications_preferred=preferred_certs,
            raw_text=jd_text
        )
    
    def match_resume_to_jd(
        self, 
        resume: ExtractedResume, 
        jd: JDRequirements,
        similarity_threshold: float = 0.6
    ) -> MatchingResult:
        """
        Match a resume against a job description.
        
        Args:
            resume: Extracted resume data
            jd: Parsed job description requirements
            similarity_threshold: Minimum similarity score for semantic matching
            
        Returns:
            Detailed matching results
        """
        logger.info(f"Matching resume for {resume.candidate_name} against {jd.job_title}")
        
        # Get candidate skills (normalized names)
        candidate_skills = {s.normalized_name for s in resume.skills}
        
        # Match required skills
        required_matches = self._match_skills(
            list(candidate_skills),
            jd.required_skills,
            is_required=True,
            threshold=similarity_threshold
        )
        
        # Match preferred skills
        preferred_matches = self._match_skills(
            list(candidate_skills),
            jd.preferred_skills,
            is_required=False,
            threshold=similarity_threshold
        )
        
        # Combine matches
        all_matches = required_matches + preferred_matches
        
        # Calculate match counts
        required_matched = sum(1 for m in required_matches if m.matched)
        preferred_matched = sum(1 for m in preferred_matches if m.matched)
        
        # Check experience match
        exp_match, exp_gap = self._match_experience(
            resume.total_experience_years,
            jd.experience_requirement
        )
        
        # Check education match
        edu_match = self._match_education(resume.education, jd.education_requirements)
        
        # Check certification match
        cert_match = self._match_certifications(resume.certifications, jd.certifications_required)
        
        # Calculate overall match percentage
        overall = self._calculate_overall_match(
            required_matched=required_matched,
            required_total=len(jd.required_skills),
            preferred_matched=preferred_matched,
            preferred_total=len(jd.preferred_skills),
            exp_match=exp_match,
            edu_match=edu_match,
            cert_match=cert_match
        )
        
        return MatchingResult(
            skill_matches=all_matches,
            required_skills_matched=required_matched,
            required_skills_total=len(jd.required_skills),
            preferred_skills_matched=preferred_matched,
            preferred_skills_total=len(jd.preferred_skills),
            experience_match=exp_match,
            experience_gap_years=exp_gap,
            education_match=edu_match,
            certification_match=cert_match,
            overall_match_percentage=overall
        )
    
    def _extract_job_title(self, text: str) -> str:
        """Extract job title from JD text."""
        patterns = [
            r'(?:job\s+title|position|role)[:\s]*([^\n]+)',
            r'^([A-Z][A-Za-z\s]+(?:Engineer|Developer|Manager|Analyst|Designer|Lead|Director))',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE | re.MULTILINE)
            if match:
                title = match.group(1).strip()
                if 5 < len(title) < 100:
                    return title
        
        return "Unknown Position"
    
    def _extract_required_skills(self, text: str) -> List[str]:
        """Extract required skills from JD."""
        skills = []
        
        for pattern in self.SKILL_SECTION_PATTERNS:
            match = re.search(pattern, text, re.IGNORECASE | re.DOTALL)
            if match:
                section_text = match.group(1)
                skills.extend(self._parse_skill_list(section_text))
        
        # Also look for skills mentioned with "required" context
        required_patterns = [
            r'(?:must\s+have|required|need)\s+(?:experience\s+with|knowledge\s+of|skills?\s+in)\s+([^.]+)',
            r'(?:proficiency|expertise)\s+in\s+([^.]+)',
        ]
        
        for pattern in required_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            for match in matches:
                skills.extend(self._parse_skill_list(match))
        
        # Deduplicate and clean
        return list(set(s.lower().strip() for s in skills if s.strip()))[:20]
    
    def _extract_preferred_skills(self, text: str) -> List[str]:
        """Extract preferred/nice-to-have skills from JD."""
        skills = []
        
        for pattern in self.PREFERRED_SECTION_PATTERNS:
            match = re.search(pattern, text, re.IGNORECASE | re.DOTALL)
            if match:
                section_text = match.group(1)
                skills.extend(self._parse_skill_list(section_text))
        
        return list(set(s.lower().strip() for s in skills if s.strip()))[:15]
    
    def _parse_skill_list(self, text: str) -> List[str]:
        """Parse a text block into individual skills."""
        skills = []
        
        # Split by common delimiters
        items = re.split(r'[,;•|\n]', text)
        
        for item in items:
            item = item.strip()
            # Remove bullet points and numbering
            item = re.sub(r'^[-•·\d.)\s]+', '', item)
            item = item.strip()
            
            if item and 2 < len(item) < 60:
                # Skip if it looks like a sentence
                if not item.endswith(('.', ':', '?', '!')):
                    skills.append(item)
        
        return skills
    
    def _extract_experience_requirement(self, text: str) -> Optional[ExperienceRequirement]:
        """Extract experience requirements from JD."""
        for pattern in self.EXPERIENCE_PATTERNS:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                groups = match.groups()
                if len(groups) == 1:
                    return ExperienceRequirement(
                        min_years=float(groups[0]),
                        description=match.group(0)
                    )
                elif len(groups) == 2:
                    return ExperienceRequirement(
                        min_years=float(groups[0]),
                        max_years=float(groups[1]),
                        description=match.group(0)
                    )
        
        return None
    
    def _extract_education_requirements(self, text: str) -> List[str]:
        """Extract education requirements from JD."""
        requirements = []
        
        edu_patterns = [
            r"(?:bachelor'?s?|master'?s?|ph\.?d\.?|b\.?s\.?|m\.?s\.?|b\.?a\.?|m\.?a\.?|mba)[^,\n]*(?:degree|in\s+[a-z\s]+)?",
            r"degree\s+in\s+[a-z\s,]+",
            r"(?:computer\s+science|engineering|information\s+technology|mathematics|statistics)[^,\n]*degree",
        ]
        
        for pattern in edu_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            requirements.extend(m.strip() for m in matches if m.strip())
        
        return list(set(requirements))[:5]
    
    def _extract_responsibilities(self, text: str) -> List[str]:
        """Extract job responsibilities from JD."""
        responsibilities = []
        
        resp_section = re.search(
            r'(?:responsibilities|what\s+you\'?ll\s+do|duties)[:\s]*\n?(.*?)(?=\n\s*(?:requirements|qualifications|skills|what\s+we)|$)',
            text, re.IGNORECASE | re.DOTALL
        )
        
        if resp_section:
            items = re.split(r'[\n•·]', resp_section.group(1))
            for item in items:
                item = re.sub(r'^[-\d.)\s]+', '', item).strip()
                if item and 10 < len(item) < 200:
                    responsibilities.append(item)
        
        return responsibilities[:10]
    
    def _extract_certifications(self, text: str) -> Tuple[List[str], List[str]]:
        """Extract required and preferred certifications from JD."""
        required = []
        preferred = []
        
        cert_patterns = [
            r'(AWS\s+(?:Certified\s+)?[\w\s]+)',
            r'(Azure\s+(?:Certified\s+)?[\w\s]+)',
            r'(Google\s+Cloud\s+(?:Certified\s+)?[\w\s]+)',
            r'(PMP|SCRUM\s+Master|CSM|CISSP|CISA|CCNA|CCNP)',
            r'(Certified\s+[\w\s]+)',
        ]
        
        for pattern in cert_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            for match in matches:
                # Determine if required or preferred based on context
                context_start = max(0, text.lower().find(match.lower()) - 50)
                context = text[context_start:context_start + len(match) + 100].lower()
                
                if 'required' in context or 'must have' in context:
                    required.append(match.strip())
                else:
                    preferred.append(match.strip())
        
        return list(set(required)), list(set(preferred))
    
    def _match_skills(
        self,
        candidate_skills: List[str],
        jd_skills: List[str],
        is_required: bool,
        threshold: float
    ) -> List[SkillMatch]:
        """Match candidate skills against JD skills using semantic similarity."""
        matches = []
        
        if not jd_skills:
            return matches
        
        if not candidate_skills:
            return [
                SkillMatch(skill=s, matched=False, is_required=is_required)
                for s in jd_skills
            ]
        
        # Get embeddings
        candidate_embeddings = self.embedding_model.encode(candidate_skills)
        jd_embeddings = self.embedding_model.encode(jd_skills)
        
        for i, jd_skill in enumerate(jd_skills):
            best_match = None
            best_score = 0.0
            match_type = "none"
            
            # First check for exact match
            jd_skill_lower = jd_skill.lower()
            if jd_skill_lower in [s.lower() for s in candidate_skills]:
                best_match = jd_skill
                best_score = 1.0
                match_type = "exact"
            else:
                # Semantic matching
                similarities = np.dot(candidate_embeddings, jd_embeddings[i]) / (
                    np.linalg.norm(candidate_embeddings, axis=1) * 
                    np.linalg.norm(jd_embeddings[i])
                )
                
                max_idx = np.argmax(similarities)
                max_sim = similarities[max_idx]
                
                if max_sim >= threshold:
                    best_match = candidate_skills[max_idx]
                    best_score = float(max_sim)
                    match_type = "semantic"
                elif max_sim >= threshold * 0.7:
                    best_match = candidate_skills[max_idx]
                    best_score = float(max_sim)
                    match_type = "partial"
            
            matches.append(SkillMatch(
                skill=jd_skill,
                matched=best_score >= threshold * 0.7,
                match_type=match_type,
                similarity_score=best_score,
                is_required=is_required
            ))
        
        return matches
    
    def _match_experience(
        self,
        candidate_years: Optional[float],
        requirement: Optional[ExperienceRequirement]
    ) -> Tuple[bool, Optional[float]]:
        """Check if candidate experience meets requirement."""
        if requirement is None:
            return True, None
        
        if candidate_years is None:
            return False, requirement.min_years
        
        if requirement.min_years and candidate_years < requirement.min_years:
            return False, requirement.min_years - candidate_years
        
        return True, None
    
    def _match_education(
        self,
        candidate_edu: List,
        requirements: List[str]
    ) -> bool:
        """Check if candidate education meets requirements."""
        if not requirements:
            return True
        
        if not candidate_edu:
            return False
        
        # Simple keyword matching for education
        candidate_text = " ".join(e.degree.lower() for e in candidate_edu)
        
        for req in requirements:
            req_lower = req.lower()
            # Check for degree type matches
            if any(d in req_lower for d in ['bachelor', 'b.s', 'b.a', 'bs', 'ba']):
                if any(d in candidate_text for d in ['bachelor', 'b.s', 'b.a', 'bs', 'ba', 'master', 'm.s', 'phd', 'ph.d']):
                    return True
            elif any(d in req_lower for d in ['master', 'm.s', 'm.a', 'mba']):
                if any(d in candidate_text for d in ['master', 'm.s', 'm.a', 'mba', 'phd', 'ph.d']):
                    return True
        
        return False
    
    def _match_certifications(
        self,
        candidate_certs: List,
        required_certs: List[str]
    ) -> bool:
        """Check if candidate has required certifications."""
        if not required_certs:
            return True
        
        if not candidate_certs:
            return False
        
        candidate_cert_text = " ".join(c.name.lower() for c in candidate_certs)
        
        for req in required_certs:
            if req.lower() in candidate_cert_text:
                return True
        
        return False
    
    def _calculate_overall_match(
        self,
        required_matched: int,
        required_total: int,
        preferred_matched: int,
        preferred_total: int,
        exp_match: bool,
        edu_match: bool,
        cert_match: bool
    ) -> float:
        """Calculate overall match percentage with weighted scoring."""
        # Weights
        required_weight = 0.50
        preferred_weight = 0.20
        exp_weight = 0.15
        edu_weight = 0.10
        cert_weight = 0.05
        
        # Calculate scores
        required_score = (required_matched / required_total * 100) if required_total > 0 else 100
        preferred_score = (preferred_matched / preferred_total * 100) if preferred_total > 0 else 100
        exp_score = 100 if exp_match else 0
        edu_score = 100 if edu_match else 50  # Partial credit for no edu requirement
        cert_score = 100 if cert_match else 50  # Partial credit for no cert requirement
        
        overall = (
            required_score * required_weight +
            preferred_score * preferred_weight +
            exp_score * exp_weight +
            edu_score * edu_weight +
            cert_score * cert_weight
        )
        
        return round(overall, 2)


# Singleton instance
_matcher_instance = None


def get_jd_matcher() -> JDMatcher:
    """Get singleton JDMatcher instance."""
    global _matcher_instance
    if _matcher_instance is None:
        _matcher_instance = JDMatcher()
    return _matcher_instance
