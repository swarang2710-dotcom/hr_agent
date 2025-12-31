"""
Skill Extractor Service

Normalizes skills, categorizes them into technical/tools/soft skills,
and stores them in structured JSON format.
"""
import re
from typing import List, Dict, Set, Tuple
from functools import lru_cache

from app.recruitment.schemas import (
    Skill,
    SkillCategory,
    ExtractedResume,
)
from app.utils.logging_config import get_recruitment_logger

logger = get_recruitment_logger()


class SkillExtractor:
    """
    Service for extracting, normalizing, and categorizing skills from resumes.
    Uses a predefined taxonomy and fuzzy matching for normalization.
    """
    
    # Skill normalization mappings
    SKILL_NORMALIZATIONS: Dict[str, str] = {
        # Python variations
        "python3": "python",
        "python 3": "python",
        "python2": "python",
        "python 2": "python",
        "py": "python",
        
        # JavaScript variations
        "js": "javascript",
        "es6": "javascript",
        "es2015": "javascript",
        "ecmascript": "javascript",
        "vanilla js": "javascript",
        "node": "node.js",
        "nodejs": "node.js",
        "node js": "node.js",
        
        # TypeScript
        "ts": "typescript",
        
        # Databases
        "postgres": "postgresql",
        "psql": "postgresql",
        "mongo": "mongodb",
        "mysql db": "mysql",
        "ms sql": "sql server",
        "mssql": "sql server",
        
        # Cloud
        "amazon web services": "aws",
        "azure cloud": "azure",
        "microsoft azure": "azure",
        "gcp": "google cloud",
        "google cloud platform": "google cloud",
        
        # Frameworks
        "react.js": "react",
        "reactjs": "react",
        "react js": "react",
        "vue.js": "vue",
        "vuejs": "vue",
        "angular.js": "angular",
        "angularjs": "angular",
        "next.js": "nextjs",
        "express.js": "express",
        "expressjs": "express",
        "django rest framework": "django",
        "drf": "django",
        "fast api": "fastapi",
        "flask api": "flask",
        "spring boot": "spring",
        "springboot": "spring",
        
        # Data Science
        "ml": "machine learning",
        "dl": "deep learning",
        "ai": "artificial intelligence",
        "nlp": "natural language processing",
        "cv": "computer vision",
        "scikit learn": "scikit-learn",
        "sklearn": "scikit-learn",
        "tf": "tensorflow",
        "keras": "tensorflow",
        "pytorch": "pytorch",
        "py torch": "pytorch",
        
        # DevOps
        "k8s": "kubernetes",
        "kube": "kubernetes",
        "docker compose": "docker",
        "ci/cd": "cicd",
        "ci cd": "cicd",
        "jenkins": "jenkins",
        "github actions": "github actions",
        "gitlab ci": "gitlab",
        
        # Version Control
        "git hub": "github",
        "git lab": "gitlab",
        "bitbucket": "bitbucket",
        
        # Misc
        "rest api": "rest",
        "restful": "rest",
        "graphql api": "graphql",
        "micro services": "microservices",
        "micro-services": "microservices",
        "agile methodology": "agile",
        "scrum methodology": "scrum",
    }
    
    # Technical skills taxonomy
    TECHNICAL_SKILLS: Set[str] = {
        # Programming Languages
        "python", "javascript", "typescript", "java", "c++", "c#", "c",
        "go", "golang", "rust", "ruby", "php", "swift", "kotlin", "scala",
        "r", "matlab", "perl", "haskell", "elixir", "clojure", "dart",
        
        # Web Technologies
        "html", "css", "sass", "less", "bootstrap", "tailwind",
        
        # Data & ML
        "machine learning", "deep learning", "natural language processing",
        "computer vision", "data science", "data analysis", "data engineering",
        "statistics", "tensorflow", "pytorch", "scikit-learn", "pandas",
        "numpy", "matplotlib", "seaborn", "opencv", "huggingface",
        
        # Databases
        "sql", "postgresql", "mysql", "mongodb", "redis", "elasticsearch",
        "cassandra", "dynamodb", "sqlite", "oracle", "sql server", "neo4j",
        
        # Cloud & Infrastructure
        "aws", "azure", "google cloud", "docker", "kubernetes", "terraform",
        "ansible", "jenkins", "cicd", "linux", "unix", "bash", "shell",
        
        # Architecture
        "microservices", "rest", "graphql", "grpc", "websocket", "api design",
        "system design", "distributed systems", "event driven", "message queues",
        
        # Security
        "cybersecurity", "encryption", "oauth", "jwt", "ssl", "penetration testing",
        
        # Testing
        "unit testing", "integration testing", "test automation", "selenium",
        "pytest", "jest", "mocha", "cypress",
        
        # Mobile
        "ios", "android", "react native", "flutter", "mobile development",
    }
    
    # Tools and Frameworks
    TOOLS_FRAMEWORKS: Set[str] = {
        # Frontend Frameworks
        "react", "angular", "vue", "svelte", "nextjs", "nuxt", "gatsby",
        
        # Backend Frameworks
        "django", "flask", "fastapi", "express", "spring", "rails",
        "laravel", "asp.net", "gin", "fiber", "nest.js",
        
        # Data Tools
        "spark", "hadoop", "airflow", "kafka", "rabbitmq", "celery",
        "dbt", "tableau", "power bi", "looker", "superset",
        
        # DevOps Tools
        "git", "github", "gitlab", "bitbucket", "jira", "confluence",
        "slack", "teams", "circleci", "travis", "github actions",
        "prometheus", "grafana", "datadog", "splunk", "elk stack",
        
        # IDEs & Editors
        "vscode", "intellij", "pycharm", "vim", "emacs",
        
        # Design Tools
        "figma", "sketch", "adobe xd", "photoshop", "illustrator",
        
        # Project Management
        "jira", "trello", "asana", "notion", "monday",
        
        # Cloud Services
        "s3", "ec2", "lambda", "rds", "cloudfront", "route53",
        "azure functions", "azure devops", "bigquery", "cloud run",
    }
    
    # Soft Skills
    SOFT_SKILLS: Set[str] = {
        "communication", "leadership", "teamwork", "collaboration",
        "problem solving", "critical thinking", "creativity", "innovation",
        "time management", "project management", "mentoring", "coaching",
        "presentation", "public speaking", "negotiation", "conflict resolution",
        "adaptability", "flexibility", "attention to detail", "analytical",
        "strategic thinking", "decision making", "emotional intelligence",
        "customer focus", "stakeholder management", "cross functional",
        "agile", "scrum", "kanban", "lean",
    }
    
    def __init__(self):
        # Build reverse lookup for faster normalization
        self._norm_lookup = {k.lower(): v.lower() for k, v in self.SKILL_NORMALIZATIONS.items()}
        logger.info("SkillExtractor initialized")
    
    def extract_and_categorize(self, resume: ExtractedResume) -> List[Skill]:
        """
        Extract, normalize, and categorize all skills from a resume.
        
        Args:
            resume: Parsed resume with raw skills
            
        Returns:
            List of normalized and categorized skills
        """
        logger.info(f"Extracting skills for candidate: {resume.candidate_name}")
        
        # Collect raw skills from various sources
        raw_skills = set()
        
        # From parsed skills
        for skill in resume.skills:
            raw_skills.add(skill.name)
        
        # From work experience descriptions
        for exp in resume.work_experience:
            if exp.description:
                raw_skills.update(self._extract_skills_from_text(exp.description))
            for resp in exp.responsibilities:
                raw_skills.update(self._extract_skills_from_text(resp))
        
        # From summary
        if resume.summary:
            raw_skills.update(self._extract_skills_from_text(resume.summary))
        
        # From raw text (fallback)
        raw_skills.update(self._extract_skills_from_text(resume.raw_text))
        
        # Process and categorize
        processed_skills = []
        seen_normalized = set()
        
        for raw_skill in raw_skills:
            normalized = self._normalize_skill(raw_skill)
            
            if normalized and normalized not in seen_normalized:
                seen_normalized.add(normalized)
                category = self._categorize_skill(normalized)
                
                processed_skills.append(Skill(
                    name=raw_skill,
                    normalized_name=normalized,
                    category=category
                ))
        
        # Sort by category and name
        processed_skills.sort(key=lambda s: (s.category.value, s.normalized_name))
        
        logger.info(f"Extracted {len(processed_skills)} unique skills")
        return processed_skills
    
    def _normalize_skill(self, skill: str) -> str:
        """Normalize a skill name to canonical form."""
        if not skill:
            return ""
        
        # Clean up
        skill = skill.strip().lower()
        skill = re.sub(r'[^\w\s\.\+\#\-]', '', skill)
        skill = re.sub(r'\s+', ' ', skill)
        
        # Skip very short or very long strings
        if len(skill) < 2 or len(skill) > 50:
            return ""
        
        # Check normalization mappings
        if skill in self._norm_lookup:
            return self._norm_lookup[skill]
        
        # Check if it's a known skill (exact match)
        all_known = self.TECHNICAL_SKILLS | self.TOOLS_FRAMEWORKS | self.SOFT_SKILLS
        if skill in all_known:
            return skill
        
        # Fuzzy match - check if skill contains a known skill
        for known_skill in all_known:
            if known_skill in skill or skill in known_skill:
                return known_skill
        
        # Return cleaned skill if it looks valid
        if re.match(r'^[a-z][a-z0-9\s\.\+\#\-]*$', skill):
            return skill
        
        return ""
    
    def _categorize_skill(self, normalized_skill: str) -> SkillCategory:
        """Categorize a normalized skill."""
        skill_lower = normalized_skill.lower()
        
        if skill_lower in self.SOFT_SKILLS:
            return SkillCategory.SOFT_SKILLS
        elif skill_lower in self.TOOLS_FRAMEWORKS:
            return SkillCategory.TOOLS_FRAMEWORKS
        elif skill_lower in self.TECHNICAL_SKILLS:
            return SkillCategory.TECHNICAL
        else:
            # Default to technical for unknown technical-looking skills
            return SkillCategory.TECHNICAL
    
    def _extract_skills_from_text(self, text: str) -> Set[str]:
        """Extract potential skill mentions from free text."""
        skills = set()
        
        if not text:
            return skills
        
        text_lower = text.lower()
        
        # Check for known skills
        all_known = self.TECHNICAL_SKILLS | self.TOOLS_FRAMEWORKS | self.SOFT_SKILLS
        all_known.update(self._norm_lookup.keys())
        
        for skill in all_known:
            # Word boundary match
            pattern = rf'\b{re.escape(skill)}\b'
            if re.search(pattern, text_lower):
                skills.add(skill)
        
        return skills
    
    def get_skills_by_category(
        self, 
        skills: List[Skill]
    ) -> Dict[SkillCategory, List[Skill]]:
        """Group skills by category."""
        result = {
            SkillCategory.TECHNICAL: [],
            SkillCategory.TOOLS_FRAMEWORKS: [],
            SkillCategory.SOFT_SKILLS: [],
        }
        
        for skill in skills:
            result[skill.category].append(skill)
        
        return result
    
    def to_json_structure(self, skills: List[Skill]) -> Dict:
        """Convert skills to JSON-serializable structure."""
        by_category = self.get_skills_by_category(skills)
        
        return {
            "technical_skills": [
                {"name": s.name, "normalized": s.normalized_name}
                for s in by_category[SkillCategory.TECHNICAL]
            ],
            "tools_and_frameworks": [
                {"name": s.name, "normalized": s.normalized_name}
                for s in by_category[SkillCategory.TOOLS_FRAMEWORKS]
            ],
            "soft_skills": [
                {"name": s.name, "normalized": s.normalized_name}
                for s in by_category[SkillCategory.SOFT_SKILLS]
            ],
            "total_count": len(skills)
        }


# Singleton instance
_extractor_instance = None


def get_skill_extractor() -> SkillExtractor:
    """Get singleton SkillExtractor instance."""
    global _extractor_instance
    if _extractor_instance is None:
        _extractor_instance = SkillExtractor()
    return _extractor_instance
