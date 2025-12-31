"""
Question Generator Service

Generates skill-specific interview questions based on candidate skills
and job requirements. Suitable for HR/first-round screening.
"""
import random
from typing import List, Dict, Optional, Tuple
from app.recruitment.schemas import (
    ExtractedResume,
    JDRequirements,
    MatchingResult,
    FitAnalysisResult,
    InterviewQuestion,
    InterviewQuestionSet,
    Skill,
    SkillCategory,
)
from app.slm.flan_model import generate_answer
from app.utils.logging_config import get_screening_logger

logger = get_screening_logger()


class QuestionGenerator:
    """
    Service for generating HR screening interview questions.
    Combines templated questions with SLM-generated questions.
    """
    
    # Technical question templates by skill domain
    TECHNICAL_TEMPLATES: Dict[str, List[Dict]] = {
        "programming": [
            {
                "template": "Can you describe your experience with {skill}? What types of projects have you built using it?",
                "skill_focus": "{skill}",
                "difficulty": "easy",
                "expected_points": ["Years of experience", "Types of projects", "Complexity handled"]
            },
            {
                "template": "What do you consider best practices when working with {skill}?",
                "skill_focus": "{skill}",
                "difficulty": "medium",
                "expected_points": ["Coding standards", "Testing approach", "Documentation"]
            },
            {
                "template": "Describe a challenging problem you solved using {skill}. What was your approach?",
                "skill_focus": "{skill}",
                "difficulty": "medium",
                "expected_points": ["Problem identification", "Solution approach", "Outcome"]
            },
        ],
        "database": [
            {
                "template": "What is your experience with {skill}? Can you describe how you've used it in production?",
                "skill_focus": "{skill}",
                "difficulty": "easy",
                "expected_points": ["Database design", "Query optimization", "Scale handled"]
            },
            {
                "template": "How do you approach database optimization and query performance tuning in {skill}?",
                "skill_focus": "{skill}",
                "difficulty": "medium",
                "expected_points": ["Indexing strategies", "Query analysis", "Performance metrics"]
            },
        ],
        "cloud": [
            {
                "template": "Describe your experience with {skill}. What services have you worked with?",
                "skill_focus": "{skill}",
                "difficulty": "easy",
                "expected_points": ["Services used", "Architecture patterns", "Cost considerations"]
            },
            {
                "template": "How do you approach infrastructure as code and automation in {skill}?",
                "skill_focus": "{skill}",
                "difficulty": "medium",
                "expected_points": ["IaC tools", "CI/CD integration", "Best practices"]
            },
        ],
        "framework": [
            {
                "template": "What is your experience level with {skill}? Can you walk us through a project where you used it?",
                "skill_focus": "{skill}",
                "difficulty": "easy",
                "expected_points": ["Project scope", "Features implemented", "Challenges faced"]
            },
            {
                "template": "What do you consider the strengths and limitations of {skill} compared to alternatives?",
                "skill_focus": "{skill}",
                "difficulty": "medium",
                "expected_points": ["Technical understanding", "Trade-off awareness", "Experience depth"]
            },
        ],
        "general": [
            {
                "template": "Can you tell us about your experience with {skill}?",
                "skill_focus": "{skill}",
                "difficulty": "easy",
                "expected_points": ["Experience level", "Practical application", "Learning journey"]
            },
            {
                "template": "How do you stay updated with the latest developments in {skill}?",
                "skill_focus": "{skill}",
                "difficulty": "easy",
                "expected_points": ["Learning resources", "Community involvement", "Continuous learning"]
            },
        ],
    }
    
    # Scenario-based question templates
    SCENARIO_TEMPLATES: List[Dict] = [
        {
            "template": "Imagine you're joining our team and need to quickly get up to speed on a legacy codebase. How would you approach this?",
            "question_type": "scenario",
            "difficulty": "medium",
            "expected_points": ["Documentation review", "Code exploration", "Team collaboration", "Incremental understanding"]
        },
        {
            "template": "You discover a critical bug in production on a Friday afternoon. Walk us through your response process.",
            "question_type": "scenario",
            "difficulty": "medium",
            "expected_points": ["Initial assessment", "Communication", "Root cause analysis", "Fix deployment", "Post-mortem"]
        },
        {
            "template": "A stakeholder requests a feature that you believe is technically problematic. How would you handle this situation?",
            "question_type": "scenario",
            "difficulty": "medium",
            "expected_points": ["Active listening", "Technical explanation", "Alternative solutions", "Documentation"]
        },
        {
            "template": "You're asked to estimate a complex project but have limited information. How do you approach this?",
            "question_type": "scenario",
            "difficulty": "medium",
            "expected_points": ["Information gathering", "Assumptions documentation", "Risk buffering", "Communication"]
        },
        {
            "template": "Describe how you would onboard a new team member to a project you've been leading.",
            "question_type": "scenario",
            "difficulty": "easy",
            "expected_points": ["Documentation", "Mentoring approach", "Knowledge transfer", "Integration support"]
        },
    ]
    
    # Skill domain mappings
    SKILL_DOMAINS: Dict[str, List[str]] = {
        "programming": ["python", "javascript", "java", "c++", "c#", "go", "rust", "typescript", "ruby", "php", "kotlin", "swift"],
        "database": ["sql", "postgresql", "mysql", "mongodb", "redis", "elasticsearch", "cassandra", "dynamodb", "oracle"],
        "cloud": ["aws", "azure", "google cloud", "gcp", "docker", "kubernetes", "terraform", "jenkins"],
        "framework": ["react", "angular", "vue", "django", "flask", "fastapi", "spring", "express", "rails", "nextjs"],
    }
    
    def __init__(self, use_slm: bool = True):
        """Initialize question generator."""
        self.use_slm = use_slm
        logger.info(f"QuestionGenerator initialized (SLM enabled: {use_slm})")
    
    def generate_questions(
        self,
        resume: ExtractedResume,
        jd: JDRequirements,
        fit_result: Optional[FitAnalysisResult] = None,
        num_technical: int = 5,
        num_scenario: int = 2
    ) -> InterviewQuestionSet:
        """
        Generate interview questions for a candidate.
        
        Args:
            resume: Candidate's extracted resume
            jd: Job description requirements
            fit_result: Optional fit analysis for context
            num_technical: Number of technical questions (3-5 recommended)
            num_scenario: Number of scenario questions (1-2 recommended)
            
        Returns:
            Complete set of interview questions
        """
        logger.info(f"Generating questions for {resume.candidate_name}")
        
        # Identify key skills to focus on
        focus_skills = self._identify_focus_skills(resume, jd, fit_result)
        
        # Generate technical questions
        technical_questions = self._generate_technical_questions(
            focus_skills, num_technical
        )
        
        # Generate scenario questions
        scenario_questions = self._generate_scenario_questions(
            resume, jd, num_scenario
        )
        
        # Generate behavioral questions (bonus)
        behavioral_questions = self._generate_behavioral_questions(resume, jd)
        
        # Optionally enhance with SLM
        if self.use_slm:
            technical_questions = self._enhance_with_slm(
                technical_questions, resume, jd
            )
        
        return InterviewQuestionSet(
            candidate_name=resume.candidate_name,
            job_title=jd.job_title,
            technical_questions=technical_questions,
            scenario_questions=scenario_questions,
            behavioral_questions=behavioral_questions
        )
    
    def _identify_focus_skills(
        self,
        resume: ExtractedResume,
        jd: JDRequirements,
        fit_result: Optional[FitAnalysisResult]
    ) -> List[Tuple[str, str]]:
        """Identify skills to focus questions on. Returns (skill, priority) tuples."""
        focus_skills = []
        
        # Prioritize matched required skills
        if fit_result and fit_result.matching_result:
            for match in fit_result.matching_result.skill_matches:
                if match.matched and match.is_required:
                    focus_skills.append((match.skill, "high"))
        
        # Add skills from resume that appear in JD
        candidate_skill_names = {s.normalized_name for s in resume.skills}
        jd_skills = set(jd.required_skills + jd.preferred_skills)
        
        for skill in candidate_skill_names:
            skill_lower = skill.lower()
            if skill_lower in jd_skills and (skill_lower, "high") not in focus_skills:
                focus_skills.append((skill_lower, "medium"))
        
        # Add top technical skills from resume
        tech_skills = [s for s in resume.skills if s.category == SkillCategory.TECHNICAL][:5]
        for skill in tech_skills:
            if (skill.normalized_name, "high") not in focus_skills and \
               (skill.normalized_name, "medium") not in focus_skills:
                focus_skills.append((skill.normalized_name, "low"))
        
        return focus_skills[:8]  # Limit to 8 skills
    
    def _get_skill_domain(self, skill: str) -> str:
        """Determine the domain of a skill for template selection."""
        skill_lower = skill.lower()
        
        for domain, skills in self.SKILL_DOMAINS.items():
            if skill_lower in skills:
                return domain
        
        return "general"
    
    def _generate_technical_questions(
        self,
        focus_skills: List[Tuple[str, str]],
        num_questions: int
    ) -> List[InterviewQuestion]:
        """Generate technical questions based on focus skills."""
        questions = []
        used_templates = set()
        
        # Prioritize high-priority skills
        sorted_skills = sorted(focus_skills, key=lambda x: {"high": 0, "medium": 1, "low": 2}[x[1]])
        
        for skill, priority in sorted_skills:
            if len(questions) >= num_questions:
                break
            
            domain = self._get_skill_domain(skill)
            templates = self.TECHNICAL_TEMPLATES.get(domain, self.TECHNICAL_TEMPLATES["general"])
            
            for template_data in templates:
                template_key = (domain, template_data["template"][:50])
                if template_key in used_templates:
                    continue
                
                if len(questions) >= num_questions:
                    break
                
                question_text = template_data["template"].format(skill=skill.title())
                
                questions.append(InterviewQuestion(
                    question=question_text,
                    question_type="technical",
                    skill_focus=skill,
                    difficulty=template_data.get("difficulty", "medium"),
                    expected_answer_points=[
                        p.format(skill=skill.title()) 
                        for p in template_data.get("expected_points", [])
                    ]
                ))
                
                used_templates.add(template_key)
                break
        
        return questions
    
    def _generate_scenario_questions(
        self,
        resume: ExtractedResume,
        jd: JDRequirements,
        num_questions: int
    ) -> List[InterviewQuestion]:
        """Generate scenario-based questions."""
        # Randomly select scenario templates
        selected_templates = random.sample(
            self.SCENARIO_TEMPLATES, 
            min(num_questions, len(self.SCENARIO_TEMPLATES))
        )
        
        questions = []
        for template_data in selected_templates:
            questions.append(InterviewQuestion(
                question=template_data["template"],
                question_type="scenario",
                difficulty=template_data.get("difficulty", "medium"),
                expected_answer_points=template_data.get("expected_points", [])
            ))
        
        return questions
    
    def _generate_behavioral_questions(
        self,
        resume: ExtractedResume,
        jd: JDRequirements
    ) -> List[InterviewQuestion]:
        """Generate behavioral questions based on soft skills."""
        behavioral_templates = [
            {
                "question": "Tell me about a time when you had to learn a new technology quickly. How did you approach it?",
                "skill_focus": "adaptability",
                "expected_points": ["Learning strategy", "Resources used", "Time management", "Outcome"]
            },
            {
                "question": "Describe a situation where you disagreed with a team decision. How did you handle it?",
                "skill_focus": "collaboration",
                "expected_points": ["Communication approach", "Compromise willingness", "Professional behavior", "Resolution"]
            },
            {
                "question": "Can you share an example of when you had to meet a tight deadline? What was your strategy?",
                "skill_focus": "time management",
                "expected_points": ["Prioritization", "Focus techniques", "Communication", "Quality maintenance"]
            },
        ]
        
        # Select 1-2 behavioral questions
        selected = random.sample(behavioral_templates, min(2, len(behavioral_templates)))
        
        questions = []
        for template in selected:
            questions.append(InterviewQuestion(
                question=template["question"],
                question_type="behavioral",
                skill_focus=template.get("skill_focus"),
                difficulty="medium",
                expected_answer_points=template.get("expected_points", [])
            ))
        
        return questions
    
    def _enhance_with_slm(
        self,
        questions: List[InterviewQuestion],
        resume: ExtractedResume,
        jd: JDRequirements
    ) -> List[InterviewQuestion]:
        """Use SLM to generate additional contextual questions."""
        if len(questions) >= 5:
            return questions
        
        try:
            # Generate a skill-specific question using SLM
            top_skills = [s.name for s in resume.skills[:3]]
            prompt = (
                f"Generate one technical interview question for a {jd.job_title} candidate "
                f"who has experience with {', '.join(top_skills)}. "
                f"Make it suitable for HR screening."
            )
            
            slm_response = generate_answer(prompt, "")
            
            if slm_response and len(slm_response) > 20:
                # Clean up the response
                question_text = slm_response.strip()
                if not question_text.endswith("?"):
                    question_text += "?"
                
                questions.append(InterviewQuestion(
                    question=question_text,
                    question_type="technical",
                    skill_focus=top_skills[0] if top_skills else None,
                    difficulty="medium",
                    expected_answer_points=["Technical depth", "Practical experience", "Problem-solving approach"]
                ))
                
        except Exception as e:
            logger.warning(f"SLM question enhancement failed: {e}")
        
        return questions


# Singleton instance
_generator_instance = None


def get_question_generator(use_slm: bool = True) -> QuestionGenerator:
    """Get singleton QuestionGenerator instance."""
    global _generator_instance
    if _generator_instance is None:
        _generator_instance = QuestionGenerator(use_slm=use_slm)
    return _generator_instance
