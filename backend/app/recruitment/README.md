# AI-Powered Recruitment Screening System

## Overview

This module provides an end-to-end AI Agent-based recruitment screening system integrated with the HR Chatbot. It enables automated resume parsing, skill extraction, job matching, candidate fit analysis, interview question generation, and a RAG-based chatbot for selected candidates.

## Architecture

```
backend/
├── app/
│   ├── recruitment/
│   │   ├── __init__.py          # Module exports
│   │   ├── agent.py             # Main orchestration agent
│   │   ├── schemas/
│   │   │   ├── __init__.py
│   │   │   └── base.py          # Pydantic data models
│   │   └── services/
│   │       ├── __init__.py
│   │       ├── resume_processor.py    # PDF/DOCX parsing
│   │       ├── skill_extractor.py     # Skill normalization
│   │       ├── jd_matcher.py          # Semantic matching
│   │       ├── fit_analyzer.py        # Candidate classification
│   │       ├── question_generator.py  # Interview questions
│   │       └── candidate_chatbot.py   # RAG chatbot
│   ├── routers/
│   │   └── recruitment.py       # FastAPI endpoints
│   └── utils/
│       ├── confidence.py        # Confidence scoring
│       └── logging_config.py    # Logging setup
├── data/
│   ├── faq_documents.json       # Chatbot knowledge base
│   └── sample_recruitment_data.json
├── db/
│   └── schema.sql               # Database schemas
└── tests/
    └── test_recruitment.py      # Test suite
```

## Core Components

### 1. Resume Processor (`resume_processor.py`)

Handles resume parsing from PDF and DOCX formats with OCR fallback.

**Features:**
- PDF extraction using PyMuPDF (fitz)
- DOCX extraction using python-docx
- OCR fallback with pytesseract for scanned documents
- Structured extraction of:
  - Candidate name and contact details
  - Education history
  - Work experience
  - Skills and certifications

**Usage:**
```python
from app.recruitment.services import get_resume_processor

processor = get_resume_processor()
resume = processor.process_resume(file_content, "resume.pdf")
```

### 2. Skill Extractor (`skill_extractor.py`)

Normalizes and categorizes skills from resumes.

**Features:**
- Skill normalization (e.g., "Python3" → "python", "JS" → "javascript")
- Categorization into:
  - Technical skills
  - Tools & frameworks
  - Soft skills
- Comprehensive skill taxonomy with 200+ predefined skills
- Fuzzy matching for unknown skills

**Usage:**
```python
from app.recruitment.services import get_skill_extractor

extractor = get_skill_extractor()
skills = extractor.extract_and_categorize(resume)
skills_json = extractor.to_json_structure(skills)
```

### 3. JD Matcher (`jd_matcher.py`)

Parses job descriptions and performs semantic matching.

**Features:**
- Automatic extraction of:
  - Required skills
  - Preferred skills
  - Experience requirements
  - Education requirements
  - Certifications
- Semantic matching using sentence-transformers
- Support for exact, semantic, and partial matches
- Configurable similarity thresholds

**Usage:**
```python
from app.recruitment.services import get_jd_matcher

matcher = get_jd_matcher()
jd = matcher.parse_job_description(jd_text, "Software Engineer")
result = matcher.match_resume_to_jd(resume, jd)
```

### 4. Fit Analyzer (`fit_analyzer.py`)

Analyzes candidate fit with explainable classification.

**Features:**
- Weighted scoring across dimensions:
  - Skills (35%)
  - Experience (25%)
  - Education (15%)
  - Certifications (10%)
  - Tools/Frameworks (15%)
- Classification: Good Fit / Partial Fit / Bad Fit
- Explainable rationale with bullet points
- Strength and weakness identification
- Actionable recommendations

**Usage:**
```python
from app.recruitment.services import get_fit_analyzer

analyzer = get_fit_analyzer()
result = analyzer.analyze(resume, jd, matching_result)
print(result.classification)  # FitClassification.GOOD_FIT
print(result.rationale)       # List of explanation points
```

### 5. Question Generator (`question_generator.py`)

Generates skill-specific interview questions.

**Features:**
- Template-based question generation
- Skill-focused technical questions (3-5)
- Scenario-based questions (1-2)
- Behavioral questions
- Expected answer points for interviewers
- Optional SLM enhancement

**Usage:**
```python
from app.recruitment.services import get_question_generator

generator = get_question_generator()
questions = generator.generate_questions(resume, jd, fit_result)
```

### 6. Candidate Chatbot (`candidate_chatbot.py`)

RAG-based chatbot for selected candidates.

**Features:**
- Retrieval-augmented generation using FAISS
- Pre-defined FAQ knowledge base
- Topic coverage:
  - Hiring process
  - Interview rounds
  - Role expectations
  - Company policies
- **Guardrails** to prevent:
  - Internal scoring leakage
  - Confidential information exposure
  - Recruiter-only data access

**Usage:**
```python
from app.recruitment.services import get_candidate_chatbot
from app.recruitment.schemas import ChatbotQuery, CandidateStatus

chatbot = get_candidate_chatbot()
chatbot.register_candidate("candidate-123", CandidateStatus.SELECTED)

query = ChatbotQuery(candidate_id="candidate-123", query="What is the interview process?")
response = chatbot.answer_query(query)
```

### 7. Recruitment Agent (`agent.py`)

Central orchestrator for the full pipeline.

**Features:**
- Single entry point for all operations
- In-memory storage (pluggable for database)
- Batch screening support
- Analytics and statistics

**Usage:**
```python
from app.recruitment import get_recruitment_agent

agent = get_recruitment_agent()

# Process resume and JD
resume_id, resume = agent.process_resume(file_content, "resume.pdf")
job_id, jd = agent.process_job_description(jd_text, "Software Engineer")

# Run screening
result = agent.screen_candidate(resume_id, job_id)
print(result.fit_analysis.classification)
```

## API Endpoints

### Resume Operations

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/recruitment/resume/upload` | Upload and process a resume |
| GET | `/recruitment/resume/{id}` | Get resume details |
| GET | `/recruitment/resume/{id}/skills` | Get categorized skills |

### Job Description Operations

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/recruitment/job` | Submit a job description |
| GET | `/recruitment/job/{id}` | Get job details |

### Screening Operations

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/recruitment/screen` | Run screening pipeline |
| POST | `/recruitment/screen/direct` | Screen with file + JD text |

### Candidate Operations

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/recruitment/candidates` | List all candidates |
| GET | `/recruitment/candidates/{id}` | Get candidate details |
| PATCH | `/recruitment/candidates/{id}/status` | Update status |
| GET | `/recruitment/candidates/{id}/questions` | Get interview questions |
| GET | `/recruitment/candidates/{id}/fit-analysis` | Get fit analysis |

### Chatbot Operations

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/recruitment/candidates/{id}/chat` | Chat with candidate |

### Analytics

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/recruitment/stats` | Get screening statistics |
| GET | `/recruitment/health` | Service health check |

## Data Schemas

### Key Models

- `ExtractedResume`: Structured resume data
- `JDRequirements`: Parsed job description
- `Skill`: Normalized and categorized skill
- `MatchingResult`: Resume-JD matching results
- `FitAnalysisResult`: Classification with rationale
- `InterviewQuestionSet`: Generated questions
- `Candidate`: Complete candidate profile
- `ChatbotResponse`: Chatbot response with sources

### Enums

- `SkillCategory`: technical, tools_frameworks, soft_skills
- `FitClassification`: good_fit, partial_fit, bad_fit
- `CandidateStatus`: pending, screening, selected, rejected, interview_scheduled

## Installation

1. Install additional dependencies:
```bash
pip install PyMuPDF python-docx pytesseract Pillow python-multipart
```

2. For OCR support (optional):
```bash
# macOS
brew install tesseract

# Ubuntu
sudo apt-get install tesseract-ocr
```

3. Initialize the database:
```bash
psql -U postgres -d hr_chatbot -f backend/db/schema.sql
```

## Running the Service

```bash
cd backend
uvicorn app.main:app --reload --port 8000
```

Access the API docs at: http://localhost:8000/docs

## Testing

Run the test suite:
```bash
cd backend
python -m tests.test_recruitment
```

## Configuration

### Scoring Weights (fit_analyzer.py)

```python
WEIGHTS = {
    'skill': 0.35,
    'experience': 0.25,
    'education': 0.15,
    'certification': 0.10,
    'tools': 0.15,
}

GOOD_FIT_THRESHOLD = 70.0
PARTIAL_FIT_THRESHOLD = 45.0
```

### Chatbot Guardrails (candidate_chatbot.py)

Blocked topics include:
- Internal scoring
- Candidate rankings
- Salary negotiations
- Recruiter notes
- Reference/background checks

## Extensibility

### Adding Custom Skills

Edit `skill_extractor.py`:
```python
SKILL_NORMALIZATIONS["custom_skill_alias"] = "normalized_name"
TECHNICAL_SKILLS.add("new_technical_skill")
```

### Adding FAQ Entries

Edit `data/faq_documents.json` or use the API:
```python
chatbot.add_faq("topic", "question", "answer")
```

### Database Integration

Replace in-memory storage in `agent.py` with SQLAlchemy models:
```python
# Example: Save candidate to database
from app.config.database import SessionLocal

db = SessionLocal()
db.add(candidate_model)
db.commit()
```

## Future Enhancements

- [ ] ATS integration (Greenhouse, Lever, Workday)
- [ ] Multi-language resume support
- [ ] Advanced NER for entity extraction
- [ ] Interview scheduling automation
- [ ] Video interview analysis
- [ ] Bias detection and mitigation
- [ ] Candidate feedback collection
