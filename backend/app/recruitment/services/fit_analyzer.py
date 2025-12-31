"""
Fit Analyzer Service

Analyzes candidate fit based on matching results and provides
explainable classification with detailed rationale.
"""
from typing import List, Tuple
from app.recruitment.schemas import (
    ExtractedResume,
    JDRequirements,
    MatchingResult,
    ScoringBreakdown,
    FitAnalysisResult,
    FitClassification,
    SkillCategory,
)
from app.utils.logging_config import get_screening_logger

logger = get_screening_logger()


class FitAnalyzer:
    """
    Service for analyzing candidate fit and generating explainable decisions.
    Implements weighted scoring and provides bullet-point rationale.
    """
    
    # Scoring weights
    WEIGHTS = {
        'skill': 0.35,
        'experience': 0.25,
        'education': 0.15,
        'certification': 0.10,
        'tools': 0.15,
    }
    
    # Classification thresholds
    GOOD_FIT_THRESHOLD = 70.0
    PARTIAL_FIT_THRESHOLD = 45.0
    
    def __init__(self):
        logger.info("FitAnalyzer initialized")
    
    def analyze(
        self,
        resume: ExtractedResume,
        jd: JDRequirements,
        matching_result: MatchingResult
    ) -> FitAnalysisResult:
        """
        Perform comprehensive fit analysis.
        
        Args:
            resume: Extracted resume data
            jd: Job description requirements
            matching_result: Results from JD matching
            
        Returns:
            Complete fit analysis with classification and rationale
        """
        logger.info(f"Analyzing fit for candidate: {resume.candidate_name}")
        
        # Calculate detailed scores
        scoring = self._calculate_scores(resume, jd, matching_result)
        
        # Determine classification
        classification = self._classify_fit(scoring.weighted_total)
        
        # Calculate confidence
        confidence = self._calculate_confidence(scoring, matching_result)
        
        # Generate strengths and weaknesses
        strengths = self._identify_strengths(resume, jd, matching_result, scoring)
        weaknesses = self._identify_weaknesses(resume, jd, matching_result, scoring)
        
        # Generate rationale
        rationale = self._generate_rationale(
            classification, resume, jd, matching_result, scoring, strengths, weaknesses
        )
        
        # Generate recommendation
        recommendation = self._generate_recommendation(
            classification, resume, jd, strengths, weaknesses
        )
        
        result = FitAnalysisResult(
            classification=classification,
            confidence_score=confidence,
            scoring_breakdown=scoring,
            matching_result=matching_result,
            strengths=strengths,
            weaknesses=weaknesses,
            rationale=rationale,
            recommendation=recommendation
        )
        
        logger.info(f"Fit analysis complete: {classification.value} (score: {scoring.weighted_total:.1f})")
        return result
    
    def _calculate_scores(
        self,
        resume: ExtractedResume,
        jd: JDRequirements,
        matching: MatchingResult
    ) -> ScoringBreakdown:
        """Calculate detailed scoring breakdown."""
        
        # Skill score (required skills weighted more heavily)
        if matching.required_skills_total > 0:
            required_pct = matching.required_skills_matched / matching.required_skills_total
        else:
            required_pct = 1.0
        
        if matching.preferred_skills_total > 0:
            preferred_pct = matching.preferred_skills_matched / matching.preferred_skills_total
        else:
            preferred_pct = 1.0
        
        skill_score = (required_pct * 0.7 + preferred_pct * 0.3) * 100
        
        # Experience score
        if matching.experience_match:
            experience_score = 100.0
        elif matching.experience_gap_years is not None:
            # Penalize based on gap
            gap = matching.experience_gap_years
            if gap <= 1:
                experience_score = 70.0
            elif gap <= 2:
                experience_score = 50.0
            elif gap <= 3:
                experience_score = 30.0
            else:
                experience_score = 10.0
        else:
            experience_score = 50.0  # Unknown experience
        
        # Education score
        if matching.education_match:
            education_score = 100.0
        elif resume.education:
            education_score = 60.0  # Has education but may not match
        else:
            education_score = 30.0
        
        # Certification score
        if matching.certification_match:
            certification_score = 100.0
        elif resume.certifications:
            certification_score = 50.0  # Has certs but may not match
        else:
            certification_score = 40.0  # Certs often optional
        
        # Tools/frameworks overlap score
        tool_skills = [s for s in resume.skills if s.category == SkillCategory.TOOLS_FRAMEWORKS]
        if tool_skills:
            tool_matches = sum(1 for m in matching.skill_matches 
                             if m.matched and not m.is_required)
            tool_score = min(100, (tool_matches / max(len(tool_skills), 1)) * 100 + 30)
        else:
            tool_score = 40.0
        
        # Calculate weighted total
        weighted_total = (
            skill_score * self.WEIGHTS['skill'] +
            experience_score * self.WEIGHTS['experience'] +
            education_score * self.WEIGHTS['education'] +
            certification_score * self.WEIGHTS['certification'] +
            tool_score * self.WEIGHTS['tools']
        )
        
        return ScoringBreakdown(
            skill_score=round(skill_score, 2),
            experience_score=round(experience_score, 2),
            education_score=round(education_score, 2),
            certification_score=round(certification_score, 2),
            tool_framework_score=round(tool_score, 2),
            weighted_total=round(weighted_total, 2)
        )
    
    def _classify_fit(self, score: float) -> FitClassification:
        """Classify candidate based on weighted score."""
        if score >= self.GOOD_FIT_THRESHOLD:
            return FitClassification.GOOD_FIT
        elif score >= self.PARTIAL_FIT_THRESHOLD:
            return FitClassification.PARTIAL_FIT
        else:
            return FitClassification.BAD_FIT
    
    def _calculate_confidence(
        self,
        scoring: ScoringBreakdown,
        matching: MatchingResult
    ) -> float:
        """Calculate confidence in the analysis."""
        # Base confidence from match clarity
        if scoring.weighted_total >= 85 or scoring.weighted_total <= 25:
            base_confidence = 0.95  # Clear cases
        elif scoring.weighted_total >= 75 or scoring.weighted_total <= 35:
            base_confidence = 0.85
        else:
            base_confidence = 0.70  # Borderline cases
        
        # Adjust based on data quality
        if matching.required_skills_total == 0:
            base_confidence *= 0.8  # Less confident with no clear requirements
        
        # Adjust based on match quality
        high_confidence_matches = sum(
            1 for m in matching.skill_matches 
            if m.match_type == "exact" and m.matched
        )
        if high_confidence_matches >= 3:
            base_confidence = min(1.0, base_confidence + 0.05)
        
        return round(base_confidence, 3)
    
    def _identify_strengths(
        self,
        resume: ExtractedResume,
        jd: JDRequirements,
        matching: MatchingResult,
        scoring: ScoringBreakdown
    ) -> List[str]:
        """Identify candidate strengths."""
        strengths = []
        
        # High skill match
        if scoring.skill_score >= 70:
            matched_skills = [m.skill for m in matching.skill_matches 
                           if m.matched and m.is_required][:5]
            if matched_skills:
                strengths.append(f"Strong match on required skills: {', '.join(matched_skills)}")
        
        # Experience
        if matching.experience_match and resume.total_experience_years:
            strengths.append(f"{resume.total_experience_years:.0f}+ years of relevant experience")
        
        # Education
        if matching.education_match and resume.education:
            degrees = [e.degree for e in resume.education[:2]]
            strengths.append(f"Relevant educational background: {', '.join(degrees)}")
        
        # Certifications
        if matching.certification_match and resume.certifications:
            certs = [c.name for c in resume.certifications[:2]]
            strengths.append(f"Holds relevant certifications: {', '.join(certs)}")
        
        # Tools/frameworks
        if scoring.tool_framework_score >= 70:
            tools = [s.name for s in resume.skills 
                    if s.category == SkillCategory.TOOLS_FRAMEWORKS][:4]
            if tools:
                strengths.append(f"Proficient with relevant tools: {', '.join(tools)}")
        
        # Soft skills
        soft_skills = [s.name for s in resume.skills 
                      if s.category == SkillCategory.SOFT_SKILLS][:3]
        if soft_skills:
            strengths.append(f"Demonstrates soft skills: {', '.join(soft_skills)}")
        
        return strengths[:6]  # Limit to 6 strengths
    
    def _identify_weaknesses(
        self,
        resume: ExtractedResume,
        jd: JDRequirements,
        matching: MatchingResult,
        scoring: ScoringBreakdown
    ) -> List[str]:
        """Identify candidate weaknesses or gaps."""
        weaknesses = []
        
        # Missing required skills
        missing_required = [m.skill for m in matching.skill_matches 
                          if not m.matched and m.is_required]
        if missing_required:
            weaknesses.append(f"Missing required skills: {', '.join(missing_required[:4])}")
        
        # Experience gap
        if not matching.experience_match and matching.experience_gap_years:
            gap = matching.experience_gap_years
            weaknesses.append(f"Experience gap of approximately {gap:.0f} year(s)")
        
        # Education gap
        if not matching.education_match and jd.education_requirements:
            weaknesses.append("Education background may not fully match requirements")
        
        # Missing certifications
        if not matching.certification_match and jd.certifications_required:
            weaknesses.append(f"Missing required certifications: {', '.join(jd.certifications_required[:2])}")
        
        # Low tool overlap
        if scoring.tool_framework_score < 50:
            weaknesses.append("Limited overlap with required tools and frameworks")
        
        return weaknesses[:5]  # Limit to 5 weaknesses
    
    def _generate_rationale(
        self,
        classification: FitClassification,
        resume: ExtractedResume,
        jd: JDRequirements,
        matching: MatchingResult,
        scoring: ScoringBreakdown,
        strengths: List[str],
        weaknesses: List[str]
    ) -> List[str]:
        """Generate explainable bullet-point rationale."""
        rationale = []
        
        # Overall assessment
        if classification == FitClassification.GOOD_FIT:
            rationale.append(
                f"✓ Candidate demonstrates strong alignment with {jd.job_title} requirements "
                f"(overall score: {scoring.weighted_total:.0f}/100)"
            )
        elif classification == FitClassification.PARTIAL_FIT:
            rationale.append(
                f"△ Candidate shows partial alignment with {jd.job_title} requirements "
                f"(overall score: {scoring.weighted_total:.0f}/100)"
            )
        else:
            rationale.append(
                f"✗ Candidate shows limited alignment with {jd.job_title} requirements "
                f"(overall score: {scoring.weighted_total:.0f}/100)"
            )
        
        # Skill match detail
        rationale.append(
            f"• Skill Match: {matching.required_skills_matched}/{matching.required_skills_total} "
            f"required skills, {matching.preferred_skills_matched}/{matching.preferred_skills_total} "
            f"preferred skills matched"
        )
        
        # Experience assessment
        if matching.experience_match:
            rationale.append("• Experience: Meets or exceeds experience requirements")
        elif matching.experience_gap_years:
            rationale.append(f"• Experience: Falls short by ~{matching.experience_gap_years:.0f} year(s)")
        else:
            rationale.append("• Experience: Unable to fully assess experience alignment")
        
        # Key strength highlight
        if strengths:
            rationale.append(f"• Key Strength: {strengths[0]}")
        
        # Key concern highlight
        if weaknesses:
            rationale.append(f"• Key Concern: {weaknesses[0]}")
        
        return rationale
    
    def _generate_recommendation(
        self,
        classification: FitClassification,
        resume: ExtractedResume,
        jd: JDRequirements,
        strengths: List[str],
        weaknesses: List[str]
    ) -> str:
        """Generate actionable recommendation."""
        if classification == FitClassification.GOOD_FIT:
            return (
                f"Recommended for interview. {resume.candidate_name} demonstrates strong "
                f"alignment with the {jd.job_title} role. Suggest proceeding with "
                f"technical screening to validate skills depth."
            )
        elif classification == FitClassification.PARTIAL_FIT:
            if strengths:
                return (
                    f"Consider for interview with reservations. While {resume.candidate_name} "
                    f"shows potential, there are gaps to address. Recommend focusing screening "
                    f"on: {weaknesses[0] if weaknesses else 'skill verification'}."
                )
            else:
                return (
                    f"Hold for review. {resume.candidate_name} shows some alignment but "
                    f"significant gaps exist. Consider only if candidate pool is limited."
                )
        else:
            return (
                f"Not recommended at this time. {resume.candidate_name}'s profile does not "
                f"sufficiently align with the {jd.job_title} requirements. "
                f"Primary gaps: {weaknesses[0] if weaknesses else 'multiple skill mismatches'}."
            )


# Singleton instance
_analyzer_instance = None


def get_fit_analyzer() -> FitAnalyzer:
    """Get singleton FitAnalyzer instance."""
    global _analyzer_instance
    if _analyzer_instance is None:
        _analyzer_instance = FitAnalyzer()
    return _analyzer_instance
