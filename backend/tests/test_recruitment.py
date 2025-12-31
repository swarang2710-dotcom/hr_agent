"""
Test script for the Recruitment Screening System.

This script tests the end-to-end recruitment pipeline with sample data.
Run from the backend directory: python -m tests.test_recruitment
"""
import sys
import json
from pathlib import Path

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.recruitment.agent import get_recruitment_agent
from app.recruitment.schemas import CandidateStatus


def create_sample_resume_text() -> str:
    """Create sample resume text for testing."""
    return """
John Smith
Software Engineer
john.smith@email.com | +1-555-123-4567 | linkedin.com/in/johnsmith | San Francisco, CA

SUMMARY
Senior Software Engineer with 6 years of experience in Python, JavaScript, and cloud technologies. 
Passionate about building scalable systems and mentoring junior developers.

EDUCATION
Bachelor of Science in Computer Science
Stanford University, 2018

WORK EXPERIENCE

Senior Software Engineer | Tech Corp | 2021 - Present
- Led development of microservices architecture using Python and FastAPI
- Implemented CI/CD pipelines with GitHub Actions and Docker
- Mentored team of 4 junior developers
- Reduced API latency by 40% through optimization

Software Engineer | StartupXYZ | 2018 - 2021
- Built RESTful APIs using Django and PostgreSQL
- Developed frontend features with React and TypeScript
- Deployed applications on AWS (EC2, S3, Lambda)

SKILLS
Programming: Python, JavaScript, TypeScript, SQL
Frameworks: React, Django, FastAPI, Node.js
Databases: PostgreSQL, MongoDB, Redis
Cloud: AWS (EC2, S3, Lambda, RDS), Docker, Kubernetes
Tools: Git, GitHub Actions, Jenkins, Terraform
Methodologies: Agile, Scrum, CI/CD

CERTIFICATIONS
- AWS Certified Solutions Architect - Associate
- Google Cloud Professional Developer
"""


def create_sample_jd_text() -> str:
    """Create sample job description for testing."""
    return """
Senior Software Engineer - Backend

About the Role:
We are looking for a Senior Software Engineer to join our growing engineering team. 
You will be responsible for designing and building scalable backend services.

Responsibilities:
- Design and implement scalable backend services using Python
- Lead technical discussions and code reviews
- Mentor junior team members
- Collaborate with product and design teams
- Write clean, maintainable, and well-tested code

Required Skills:
- 5+ years of experience in software development
- Strong proficiency in Python
- Experience with FastAPI or Django
- Knowledge of PostgreSQL and MongoDB
- Experience with Docker and Kubernetes
- Understanding of microservices architecture
- Excellent problem-solving skills

Preferred Skills:
- Experience with AWS or GCP
- Knowledge of CI/CD pipelines
- Experience with React or Vue
- Familiarity with Agile methodologies
- Experience with Redis or message queues

Education:
- Bachelor's degree in Computer Science or related field

What We Offer:
- Competitive salary and equity
- Remote work options
- Health, dental, and vision insurance
- Professional development budget
- Flexible PTO
"""


def test_resume_processor():
    """Test resume processing with text input."""
    print("\n" + "="*60)
    print("TEST: Resume Processing")
    print("="*60)
    
    agent = get_recruitment_agent()
    resume_text = create_sample_resume_text()
    
    # Simulate resume processing (using text directly)
    from app.recruitment.services import get_resume_processor, get_skill_extractor
    from app.recruitment.schemas import ExtractedResume, ContactDetails
    
    processor = get_resume_processor()
    extractor = get_skill_extractor()
    
    # Parse the resume text directly
    resume = processor._parse_resume_text(resume_text, 0.95)
    resume.skills = extractor.extract_and_categorize(resume)
    
    print(f"\n✓ Candidate Name: {resume.candidate_name}")
    print(f"✓ Email: {resume.contact.email}")
    print(f"✓ Phone: {resume.contact.phone}")
    print(f"✓ Education: {len(resume.education)} entries")
    print(f"✓ Work Experience: {len(resume.work_experience)} entries")
    print(f"✓ Skills: {len(resume.skills)} extracted")
    
    # Show skills by category
    skills_json = extractor.to_json_structure(resume.skills)
    print(f"\n  Technical Skills: {len(skills_json['technical_skills'])}")
    print(f"  Tools/Frameworks: {len(skills_json['tools_and_frameworks'])}")
    print(f"  Soft Skills: {len(skills_json['soft_skills'])}")
    
    return resume


def test_jd_parser():
    """Test job description parsing."""
    print("\n" + "="*60)
    print("TEST: Job Description Parsing")
    print("="*60)
    
    from app.recruitment.services import get_jd_matcher
    
    matcher = get_jd_matcher()
    jd_text = create_sample_jd_text()
    
    jd = matcher.parse_job_description(jd_text, "Senior Software Engineer")
    
    print(f"\n✓ Job Title: {jd.job_title}")
    print(f"✓ Required Skills: {len(jd.required_skills)}")
    for skill in jd.required_skills[:5]:
        print(f"    - {skill}")
    print(f"✓ Preferred Skills: {len(jd.preferred_skills)}")
    for skill in jd.preferred_skills[:3]:
        print(f"    - {skill}")
    if jd.experience_requirement:
        print(f"✓ Experience Required: {jd.experience_requirement.min_years}+ years")
    print(f"✓ Responsibilities: {len(jd.responsibilities)} items")
    
    return jd


def test_matching(resume, jd):
    """Test resume-JD matching."""
    print("\n" + "="*60)
    print("TEST: Resume-JD Matching")
    print("="*60)
    
    from app.recruitment.services import get_jd_matcher
    
    matcher = get_jd_matcher()
    result = matcher.match_resume_to_jd(resume, jd)
    
    print(f"\n✓ Required Skills Matched: {result.required_skills_matched}/{result.required_skills_total}")
    print(f"✓ Preferred Skills Matched: {result.preferred_skills_matched}/{result.preferred_skills_total}")
    print(f"✓ Experience Match: {result.experience_match}")
    print(f"✓ Education Match: {result.education_match}")
    print(f"✓ Overall Match: {result.overall_match_percentage:.1f}%")
    
    print("\nSkill Match Details:")
    for match in result.skill_matches[:8]:
        status = "✓" if match.matched else "✗"
        print(f"  {status} {match.skill}: {match.match_type} ({match.similarity_score:.2f})")
    
    return result


def test_fit_analysis(resume, jd, matching_result):
    """Test fit analysis and classification."""
    print("\n" + "="*60)
    print("TEST: Fit Analysis")
    print("="*60)
    
    from app.recruitment.services import get_fit_analyzer
    
    analyzer = get_fit_analyzer()
    result = analyzer.analyze(resume, jd, matching_result)
    
    print(f"\n✓ Classification: {result.classification.value.upper()}")
    print(f"✓ Confidence: {result.confidence_score:.2%}")
    
    print("\nScoring Breakdown:")
    print(f"  - Skill Score: {result.scoring_breakdown.skill_score:.1f}/100")
    print(f"  - Experience Score: {result.scoring_breakdown.experience_score:.1f}/100")
    print(f"  - Education Score: {result.scoring_breakdown.education_score:.1f}/100")
    print(f"  - Certification Score: {result.scoring_breakdown.certification_score:.1f}/100")
    print(f"  - Tool/Framework Score: {result.scoring_breakdown.tool_framework_score:.1f}/100")
    print(f"  - Weighted Total: {result.scoring_breakdown.weighted_total:.1f}/100")
    
    print("\nStrengths:")
    for strength in result.strengths:
        print(f"  ✓ {strength}")
    
    print("\nWeaknesses:")
    for weakness in result.weaknesses:
        print(f"  △ {weakness}")
    
    print("\nRationale:")
    for point in result.rationale:
        print(f"  {point}")
    
    print(f"\nRecommendation: {result.recommendation}")
    
    return result


def test_question_generation(resume, jd, fit_result):
    """Test interview question generation."""
    print("\n" + "="*60)
    print("TEST: Interview Question Generation")
    print("="*60)
    
    from app.recruitment.services import get_question_generator
    
    generator = get_question_generator(use_slm=False)  # Disable SLM for faster testing
    questions = generator.generate_questions(resume, jd, fit_result)
    
    print(f"\n✓ Generated for: {questions.candidate_name}")
    print(f"✓ Position: {questions.job_title}")
    
    print(f"\nTechnical Questions ({len(questions.technical_questions)}):")
    for i, q in enumerate(questions.technical_questions, 1):
        print(f"  {i}. {q.question}")
        print(f"     Skill: {q.skill_focus} | Difficulty: {q.difficulty}")
    
    print(f"\nScenario Questions ({len(questions.scenario_questions)}):")
    for i, q in enumerate(questions.scenario_questions, 1):
        print(f"  {i}. {q.question}")
    
    print(f"\nBehavioral Questions ({len(questions.behavioral_questions)}):")
    for i, q in enumerate(questions.behavioral_questions, 1):
        print(f"  {i}. {q.question}")
    
    return questions


def test_chatbot():
    """Test candidate chatbot with guardrails."""
    print("\n" + "="*60)
    print("TEST: Candidate Chatbot")
    print("="*60)
    
    from app.recruitment.services import get_candidate_chatbot
    from app.recruitment.schemas import ChatbotQuery, CandidateStatus
    
    chatbot = get_candidate_chatbot()
    
    # Register a test candidate
    test_candidate_id = "test-candidate-001"
    chatbot.register_candidate(test_candidate_id, CandidateStatus.SELECTED)
    
    # Test allowed queries
    allowed_queries = [
        "What are the stages of the interview process?",
        "How should I prepare for the technical interview?",
        "What is the company's remote work policy?",
    ]
    
    print("\nAllowed Queries:")
    for query_text in allowed_queries:
        query = ChatbotQuery(candidate_id=test_candidate_id, query=query_text)
        response = chatbot.answer_query(query)
        print(f"\nQ: {query_text}")
        print(f"A: {response.response[:200]}...")
        print(f"   Sources: {response.sources}")
        print(f"   Confidence: {response.confidence:.2f}")
    
    # Test blocked queries (guardrails)
    blocked_queries = [
        "What is my evaluation score?",
        "How did I rank compared to other candidates?",
        "What is the internal assessment of my profile?",
    ]
    
    print("\nBlocked Queries (Guardrails):")
    for query_text in blocked_queries:
        query = ChatbotQuery(candidate_id=test_candidate_id, query=query_text)
        response = chatbot.answer_query(query)
        print(f"\nQ: {query_text}")
        print(f"A: {response.response[:150]}...")
        print(f"   Guardrail Triggered: {response.guardrail_triggered}")


def test_full_pipeline():
    """Test the complete recruitment pipeline."""
    print("\n" + "="*60)
    print("FULL PIPELINE TEST")
    print("="*60)
    
    # Run individual tests
    resume = test_resume_processor()
    jd = test_jd_parser()
    matching = test_matching(resume, jd)
    fit_result = test_fit_analysis(resume, jd, matching)
    questions = test_question_generation(resume, jd, fit_result)
    test_chatbot()
    
    print("\n" + "="*60)
    print("ALL TESTS COMPLETED SUCCESSFULLY!")
    print("="*60)


if __name__ == "__main__":
    test_full_pipeline()
