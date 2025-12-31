# End-to-End Architecture Mapping

## Overview

This document describes the complete end-to-end mapping between the Frontend (React), Backend (FastAPI), and Database (PostgreSQL) components of the HR Recruitment System.

---

## Architecture Flow

```
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│    Frontend     │────▶│     Backend     │────▶│    Database     │
│   (React/Vite)  │◀────│    (FastAPI)    │◀────│  (PostgreSQL)   │
└─────────────────┘     └─────────────────┘     └─────────────────┘
     Port 3000              Port 8000              Port 5432
```

---

## AI Modules - IMPORTANT: Separate Models & Checkpoints

⚠️ **CRITICAL: These are THREE SEPARATE AI modules with DIFFERENT models/checkpoints!**

### 1. FAQ Chatbot (Candidate Portal)
- **Purpose**: Semantic search for FAQ matching (candidates ask about company)
- **Model**: `sentence-transformers/all-MiniLM-L6-v2` (pre-trained embeddings)
- **Checkpoint**: N/A (uses pre-trained sentence transformer)
- **Logs to**: `faq_chatbot_logs` table
- **Feedback**: `faq_chatbot_feedback` table (thumbs up/down)
- **Router**: `/api/faq/*`

### 2. Policy Chatbot (HR Portal)
- **Purpose**: HR policy Q&A generation
- **Model**: FLAN-T5 (fine-tuned)
- **Checkpoint**: `checkpoints/flan_finetuned/` ← **DIFFERENT from Question Recommender!**
- **Logs to**: `policy_chatbot_logs` table
- **Feedback**: `policy_chatbot_feedback` table (thumbs up/down)
- **Router**: `/api/chat/*`

### 3. Question Recommender (HR Portal)
- **Purpose**: Interview question generation
- **Model**: FLAN-T5 (fine-tuned)
- **Checkpoint**: `checkpoints/question_gen_finetuned/` ← **DIFFERENT from Policy Chatbot!**
- **Logs to**: `question_recommender_logs` table
- **Feedback**: `question_recommender_feedback` table (thumbs up/down)
- **Router**: `/api/questions/*`

---

## Self-Learning System (Thumbs Up/Down Feedback)

All AI modules support self-learning through query/response logging and thumbs feedback:

```
┌──────────────────────────────────────────────────────────────────────┐
│                      SELF-LEARNING FLOW                              │
├──────────────────────────────────────────────────────────────────────┤
│                                                                      │
│  User Query ───▶ AI Model ───▶ Response ───▶ Log to Database        │
│                                    │                                 │
│                                    ▼                                 │
│                             Display to User                          │
│                                    │                                 │
│                                    ▼                                 │
│                        👍 Thumbs Up / 👎 Thumbs Down                │
│                                    │                                 │
│                                    ▼                                 │
│                           Save Feedback to DB                        │
│                                    │                                 │
│                                    ▼                                 │
│              Use for Future Fine-tuning (high thumbs up = good data) │
│                                                                      │
└──────────────────────────────────────────────────────────────────────┘
```

### Feedback Endpoints

| Module | Thumbs Endpoint | Stats Endpoint |
|--------|----------------|----------------|
| FAQ Chatbot | `POST /api/faq/feedback/thumbs` | `GET /api/faq/feedback/stats` |
| Policy Chatbot | `POST /api/chat/feedback/thumbs` | `GET /api/chat/feedback/stats` |
| Question Recommender | `POST /api/questions/feedback/thumbs` | `GET /api/questions/feedback/stats` |

### Feedback Tables Structure

```sql
-- Each module has a log table and a feedback table

-- Example: question_recommender_logs
CREATE TABLE question_recommender_logs (
    id SERIAL PRIMARY KEY,
    job_title TEXT,
    skills TEXT[],
    generated_questions JSONB,
    model_checkpoint TEXT DEFAULT 'checkpoints/question_gen_finetuned/',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Example: question_recommender_feedback
CREATE TABLE question_recommender_feedback (
    id SERIAL PRIMARY KEY,
    log_id INTEGER REFERENCES question_recommender_logs(id),
    query TEXT,
    response TEXT,
    thumbs_up BOOLEAN NOT NULL,  -- TRUE = 👍, FALSE = 👎
    feedback_text TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

---

## API Endpoints Mapping

### Jobs API

| Frontend Call | Backend Endpoint | Database Operation | Table |
|--------------|------------------|-------------------|-------|
| `jobsApi.getAll()` | `GET /api/recruitment/jobs` | `JobRepository.get_all_active()` | `jobs` |
| `jobsApi.getById(id)` | `GET /api/recruitment/jobs/{id}` | `JobRepository.get_by_id()` | `jobs` |
| `jobsApi.create(data)` | `POST /api/recruitment/job` | `JobRepository.create()` | `jobs` |
| `jobsApi.parseJD(text)` | `POST /api/recruitment/job/parse` | `JobRepository.create()` | `jobs` |

### Resume API

| Frontend Call | Backend Endpoint | Database Operation | Table |
|--------------|------------------|-------------------|-------|
| `resumeApi.upload(file)` | `POST /api/recruitment/resume/upload` | `ResumeRepository.create()` | `resumes` |
| `resumeApi.getById(id)` | `GET /api/recruitment/resumes/{id}` | `ResumeRepository.get_by_id()` | `resumes` |

### Screening API

| Frontend Call | Backend Endpoint | Database Operation | Table |
|--------------|------------------|-------------------|-------|
| `screeningApi.screen(req)` | `POST /api/recruitment/screen` | `CandidateRepository.create()` | `candidates` |
| `screeningApi.screenWithFiles(...)` | `POST /api/recruitment/screen/quick` | Creates resume, job, candidate | `resumes`, `jobs`, `candidates` |
| `screeningApi.batchScreen(files, jobId)` | `POST /api/recruitment/screen/batch` | Batch create candidates | `resumes`, `candidates` |

### Candidates API

| Frontend Call | Backend Endpoint | Database Operation | Table |
|--------------|------------------|-------------------|-------|
| `candidatesApi.getAll(jobId?)` | `GET /api/recruitment/candidates` | `CandidateRepository.get_by_job()` | `candidates` |
| `candidatesApi.getById(id)` | `GET /api/recruitment/candidates/{id}` | `CandidateRepository.get_by_id()` | `candidates` |
| `candidatesApi.updateStatus(id, status)` | `PATCH /api/recruitment/candidates/{id}/status` | `CandidateRepository.update_status()` | `candidates` |

### Chatbot API

| Frontend Call | Backend Endpoint | Database Operation | Table |
|--------------|------------------|-------------------|-------|
| `chatbotApi.askHR(query)` | `POST /api/chat/query` | Uses ML model, logs to DB | `chat_feedback` |
| `chatbotApi.sendMessage(req)` | `POST /api/recruitment/chat` | Uses candidate chatbot | `chatbot_sessions`, `chatbot_messages` |

### Feedback API

| Frontend Call | Backend Endpoint | Database Operation | Table |
|--------------|------------------|-------------------|-------|
| `feedbackApi.submitChatFeedback(...)` | `POST /api/feedback/chat` | `FeedbackRepository.create_chat_feedback()` | `chat_feedback` |
| `feedbackApi.submitScreeningFeedback(...)` | `POST /api/recruitment/candidates/{id}/feedback` | `FeedbackRepository.create_screening_feedback()` | `screening_feedback` |
| `feedbackApi.submitQuestionFeedback(...)` | `POST /api/feedback/questions` | `FeedbackRepository.create_question_feedback()` | `question_feedback` |

### Analytics API

| Frontend Call | Backend Endpoint | Database Operation | Table |
|--------------|------------------|-------------------|-------|
| `analyticsApi.getDashboard()` | `GET /api/recruitment/analytics/dashboard` | `CandidateRepository.get_statistics()` | `candidates` |
| `analyticsApi.getCandidateStats(jobId?)` | `GET /api/recruitment/analytics/candidates` | `CandidateRepository.get_statistics()` | `candidates` |

---

## Database Schema

### Core Tables

| Table | Purpose | Related Frontend Pages |
|-------|---------|----------------------|
| `jobs` | Store job postings with parsed requirements | JobsPage |
| `resumes` | Store parsed resume data | ScreeningPage, CandidatesPage |
| `candidates` | Track candidate screening results | CandidatesPage, ScreeningPage |
| `chatbot_sessions` | Track chatbot conversations | ChatbotPage |
| `chatbot_messages` | Store individual chat messages | ChatbotPage |

### Feedback & Analytics Tables

| Table | Purpose |
|-------|---------|
| `chat_feedback` | Store HR chatbot feedback |
| `screening_feedback` | Store screening result feedback |
| `question_feedback` | Store interview question feedback |
| `training_examples` | Collect examples for model retraining |
| `audit_log` | Track all system actions |

### Reference Tables

| Table | Purpose |
|-------|---------|
| `skills_taxonomy` | Skill normalization and categorization |
| `faq_documents` | FAQ documents for RAG chatbot |

---

## Service Layer Architecture

```
Frontend (React)
    │
    ▼
api.ts (Axios client)
    │
    ▼ HTTP Requests
    │
Backend (FastAPI)
    │
    ├── Routers
    │   ├── recruitment_db.py  ──▶ RecruitmentService
    │   ├── chat_db.py         ──▶ RecruitmentService
    │   ├── feedback_db.py     ──▶ RecruitmentService
    │   ├── faq.py             ──▶ FAQ Service
    │   └── questions.py       ──▶ Question Recommender
    │
    ├── Services
    │   └── RecruitmentService ──▶ Repositories + ML Agent
    │
    ├── Repositories (Database Layer)
    │   ├── JobRepository
    │   ├── ResumeRepository
    │   ├── CandidateRepository
    │   ├── FeedbackRepository
    │   ├── ChatbotSessionRepository
    │   └── AuditLogRepository
    │
    └── ML Services (RecruitmentAgent)
        ├── Resume Processor
        ├── Skill Extractor
        ├── JD Matcher
        ├── Fit Analyzer
        ├── Question Generator
        └── Candidate Chatbot
```

---

## Key Files

### Frontend
- `src/lib/api.ts` - API client with all endpoint definitions
- `src/pages/ScreeningPage.tsx` - Resume screening UI
- `src/pages/JobsPage.tsx` - Job management UI
- `src/pages/CandidatesPage.tsx` - Candidate list/management
- `src/pages/AnalyticsPage.tsx` - Analytics dashboard

### Backend
- `app/main.py` - FastAPI application entry point
- `app/routers/recruitment_db.py` - Recruitment API endpoints
- `app/routers/chat_db.py` - Chat API endpoints
- `app/routers/feedback_db.py` - Feedback API endpoints
- `app/services/recruitment_service.py` - Business logic layer
- `app/repositories/recruitment_repository.py` - Database operations
- `app/models/database_models.py` - SQLAlchemy models
- `app/config/database.py` - Database configuration

### Database
- `db/schema.sql` - Complete database schema

---

## Configuration

### Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `DATABASE_URL` | `postgresql://postgres:password@localhost:5432/hr_chatbot` | Sync database URL |
| `ASYNC_DATABASE_URL` | `postgresql+asyncpg://postgres:password@localhost:5432/hr_chatbot` | Async database URL |
| `VITE_API_URL` | `/api` | Frontend API base URL |

### Docker Compose Services

1. **db** (PostgreSQL 15)
   - Port: 5432
   - Database: `hr_chatbot`
   
2. **backend** (FastAPI)
   - Port: 8000
   - Depends on: db
   
3. **frontend** (React/Vite)
   - Port: 3000
   - Depends on: backend

---

## Running the Application

```bash
# Start all services with Docker Compose
docker-compose up -d

# Or run individually:

# 1. Start database
docker-compose up -d db

# 2. Start backend
cd backend && uvicorn app.main:app --reload --port 8000

# 3. Start frontend
cd frontend && npm run dev
```

---

## Data Flow Examples

### Screening Flow

1. User uploads resume on `ScreeningPage`
2. Frontend calls `POST /api/recruitment/resume/upload`
3. Backend parses resume using ML services
4. Resume stored in `resumes` table
5. User enters job description
6. Frontend calls `POST /api/recruitment/screen/quick`
7. Backend:
   - Creates/retrieves job record
   - Matches resume to JD
   - Analyzes candidate fit
   - Generates interview questions
   - Creates candidate record
8. All data persisted to database
9. Result returned to frontend for display

### Feedback Flow

1. User rates screening result
2. Frontend calls `POST /api/recruitment/candidates/{id}/feedback`
3. Backend stores feedback in `screening_feedback` table
4. If rating >= 4, training example created in `training_examples`
5. Data available for model retraining
