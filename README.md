
# HR Recruitment Screening System with AI

An end-to-end AI-powered recruitment screening system featuring resume parsing, skill extraction, JD matching, candidate fit analysis, interview question generation, and an SLM-based HR chatbot.

## 🌟 Features

### Two Separate Portals

#### 🏢 HR Portal (`/hr`)
Full access to recruitment tools:
- **Dashboard**: Overview of recruitment metrics
- **Resume Screening**: AI-powered resume parsing and candidate matching
- **Job Management**: Create and manage job postings
- **Candidate Management**: Track candidates through the pipeline
- **Question Recommender**: T5-powered interview question generation
- **HR Chatbot**: RAG-based chatbot for HR policy questions
- **Analytics**: Recruitment performance metrics

#### 👤 Candidate Portal (`/candidate`)
Limited access for job applicants:
- **FAQ Chatbot**: Semantic search-based FAQ system for candidate questions
- Questions about company, interview process, benefits, culture, etc.
- Powered by sentence-transformers (separate from HR's T5 model)

### Core Capabilities
- **Resume Parsing**: Extract information from PDF/DOCX files with OCR fallback
- **Skill Extraction**: Normalize and categorize skills (100+ mappings)
- **JD Matching**: Semantic similarity matching between resumes and job descriptions
- **Fit Analysis**: Weighted scoring with explainable classification (Good Fit/Partial Fit/Not a Fit)
- **Question Generation**: AI-generated interview questions tailored to candidates
- **HR Chatbot**: RAG-based chatbot with guardrails for HR policy questions

### Model Architecture

| Model | Purpose | Architecture | Checkpoint |
|-------|---------|--------------|------------|
| FAQ Chatbot | Candidate FAQ answers | sentence-transformers/all-MiniLM-L6-v2 | N/A (pretrained) |
| Question Recommender | Interview question generation | FLAN-T5-small (fine-tuned) | `checkpoints/question_recommender/` |

**Note**: Models use different architectures to avoid checkpoint conflicts.

### Technical Highlights
- Fine-tuned FLAN-T5 model for question generation
- Sentence-transformers for semantic embeddings (FAQ chatbot)
- FAISS for vector similarity search
- Feedback collection for continuous model improvement
- PostgreSQL with async support for data persistence
- GPU training support (CUDA, MPS)

## 🚀 Quick Start

### Prerequisites
- Python 3.10+
- Node.js 18+
- PostgreSQL 14+
- (Optional) Tesseract OCR for image-based PDFs
- (Optional) NVIDIA GPU or Apple Silicon for faster training

### One-Command Start

```bash
chmod +x run.sh
./run.sh
```

Access:
- **Home**: http://localhost:3000
- **HR Portal**: http://localhost:3000/hr
- **Candidate Portal**: http://localhost:3000/candidate
- **API Docs**: http://localhost:8000/docs

### Backend Setup (Manual)

```bash
cd backend
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

### Frontend Setup (Manual)

```bash
cd frontend
npm install
npm run dev
```

## 📊 API Endpoints

### FAQ Chatbot (Candidate Portal)
| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/faq/ask` | POST | Ask FAQ question |
| `/api/faq/popular` | GET | Get popular FAQs |
| `/api/faq/categories` | GET | Get FAQ categories |
| `/api/faq/feedback` | POST | Submit feedback |

### Question Recommender (HR Portal)
| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/questions/generate` | POST | Generate interview questions |
| `/api/questions/templates` | GET | Get question templates |
| `/api/questions/by-skill/{skill}` | GET | Get questions for skill |
| `/api/questions/rate` | POST | Rate generated question |

### Recruitment Screening
| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/recruitment/resume/upload` | POST | Upload and parse resume |
| `/api/recruitment/job` | POST | Create job posting |
| `/api/recruitment/screen` | POST | Screen candidate against job |
| `/api/recruitment/candidates` | GET | List all candidates |

### HR Chatbot
| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/chat/query` | POST | Ask HR questions |
| `/api/chat/rate/{message_id}` | POST | Rate chatbot response |

## 🧠 Model Training

### Train Question Recommender on GPU

```bash
chmod +x train_gpu.sh
./train_gpu.sh
```

Or manually:

```bash
cd backend
source venv/bin/activate
python training/train_question_recommender.py \
    --model_name "google/flan-t5-small" \
    --output_dir "checkpoints/question_recommender" \
    --num_epochs 5 \
    --batch_size 8
```

The script auto-detects GPU (CUDA/MPS) and adjusts batch size accordingly.

---

## Original: HR Chatbot with SLM Fine-Tuning (Apple Silicon Optimized)

This repository contains a **production-grade HR chatbot system** with:
- Multiple Small Language Models (SLMs)
- Real fine-tuning (FLAN-T5, DistilBERT)
- Semantic retrieval (MiniLM)
- Model comparison & visualization
- Active retraining loop
- Automatic best-model selection
- Agentic AI hooks

## Tested For
- macOS (Apple Silicon: M1/M2/M3/M4)
- PyTorch MPS backend

## Setup
```bash
cd backend
pip install -r requirements.txt
python training/finetune_flan.py
python training/train_intent.py
python training/evaluate_models.py
python training/visualize.py
uvicorn app.main:app --reload
```

