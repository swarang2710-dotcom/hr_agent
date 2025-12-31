-- ==================== Feedback Table (Legacy - for backwards compatibility) ====================

CREATE TABLE IF NOT EXISTS feedback (
    id SERIAL PRIMARY KEY,
    query TEXT NOT NULL,
    answer TEXT NOT NULL,
    confidence FLOAT,
    rating INTEGER CHECK (rating IN (1,5)),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_feedback_created_at
ON feedback(created_at);

CREATE INDEX IF NOT EXISTS idx_feedback_rating
ON feedback(rating);


-- ==================== Policy Chatbot Interaction Log ====================
-- Stores ALL queries and responses from the HR Policy Chatbot for self-learning
-- Model: FLAN-T5 (checkpoints/flan_finetuned/)

CREATE TABLE IF NOT EXISTS policy_chatbot_logs (
    id SERIAL PRIMARY KEY,
    session_id VARCHAR(100),
    query TEXT NOT NULL,
    response TEXT NOT NULL,
    confidence FLOAT,
    model_checkpoint VARCHAR(255) DEFAULT 'checkpoints/flan_finetuned/',
    response_time_ms FLOAT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_policy_chatbot_logs_created_at ON policy_chatbot_logs(created_at);
CREATE INDEX IF NOT EXISTS idx_policy_chatbot_logs_session_id ON policy_chatbot_logs(session_id);


-- Policy Chatbot Feedback (Thumbs Up/Down)
CREATE TABLE IF NOT EXISTS policy_chatbot_feedback (
    id SERIAL PRIMARY KEY,
    log_id INTEGER REFERENCES policy_chatbot_logs(id) ON DELETE CASCADE,
    query TEXT NOT NULL,
    response TEXT NOT NULL,
    thumbs_up BOOLEAN NOT NULL,  -- TRUE = thumbs up, FALSE = thumbs down
    feedback_text TEXT,  -- Optional detailed feedback
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_policy_feedback_thumbs ON policy_chatbot_feedback(thumbs_up);
CREATE INDEX IF NOT EXISTS idx_policy_feedback_created_at ON policy_chatbot_feedback(created_at);


-- ==================== Question Recommender Interaction Log ====================
-- Stores ALL queries and generated questions from the Question Recommender for self-learning
-- Model: FLAN-T5 (checkpoints/question_gen_finetuned/)

CREATE TABLE IF NOT EXISTS question_recommender_logs (
    id SERIAL PRIMARY KEY,
    job_title VARCHAR(255) NOT NULL,
    skills JSONB DEFAULT '[]',
    num_questions_requested INTEGER,
    categories JSONB DEFAULT '[]',
    generated_questions JSONB NOT NULL,  -- Array of generated questions
    model_checkpoint VARCHAR(255) DEFAULT 'checkpoints/question_gen_finetuned/',
    generation_time_ms FLOAT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_question_recommender_logs_created_at ON question_recommender_logs(created_at);
CREATE INDEX IF NOT EXISTS idx_question_recommender_logs_job_title ON question_recommender_logs(job_title);


-- Question Recommender Feedback (Thumbs Up/Down for each question)
CREATE TABLE IF NOT EXISTS question_recommender_feedback (
    id SERIAL PRIMARY KEY,
    log_id INTEGER REFERENCES question_recommender_logs(id) ON DELETE SET NULL,
    question_text TEXT NOT NULL,
    job_title VARCHAR(255),
    category VARCHAR(50),  -- technical, behavioral, scenario
    skill VARCHAR(100),
    thumbs_up BOOLEAN NOT NULL,  -- TRUE = thumbs up, FALSE = thumbs down
    feedback_text TEXT,  -- Optional detailed feedback
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_question_feedback_thumbs ON question_recommender_feedback(thumbs_up);
CREATE INDEX IF NOT EXISTS idx_question_feedback_category ON question_recommender_feedback(category);
CREATE INDEX IF NOT EXISTS idx_question_feedback_created_at ON question_recommender_feedback(created_at);


-- ==================== FAQ Chatbot Interaction Log ====================
-- Stores ALL queries and responses from the FAQ Chatbot (Candidate Portal)
-- Model: sentence-transformers/all-MiniLM-L6-v2

CREATE TABLE IF NOT EXISTS faq_chatbot_logs (
    id SERIAL PRIMARY KEY,
    session_id VARCHAR(100),
    query TEXT NOT NULL,
    response TEXT NOT NULL,
    confidence FLOAT,
    sources JSONB DEFAULT '[]',
    is_hr_related BOOLEAN DEFAULT TRUE,
    is_blocked BOOLEAN DEFAULT FALSE,
    model_used VARCHAR(255) DEFAULT 'sentence-transformers/all-MiniLM-L6-v2',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_faq_chatbot_logs_created_at ON faq_chatbot_logs(created_at);
CREATE INDEX IF NOT EXISTS idx_faq_chatbot_logs_session_id ON faq_chatbot_logs(session_id);


-- FAQ Chatbot Feedback (Thumbs Up/Down)
CREATE TABLE IF NOT EXISTS faq_chatbot_feedback (
    id SERIAL PRIMARY KEY,
    log_id INTEGER REFERENCES faq_chatbot_logs(id) ON DELETE CASCADE,
    query TEXT NOT NULL,
    response TEXT NOT NULL,
    thumbs_up BOOLEAN NOT NULL,  -- TRUE = thumbs up, FALSE = thumbs down
    feedback_text TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_faq_feedback_thumbs ON faq_chatbot_feedback(thumbs_up);
CREATE INDEX IF NOT EXISTS idx_faq_feedback_created_at ON faq_chatbot_feedback(created_at);


-- ==================== Recruitment Schema ====================

-- Jobs table - stores processed job descriptions
CREATE TABLE IF NOT EXISTS jobs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    title VARCHAR(255) NOT NULL,
    department VARCHAR(100),
    required_skills JSONB DEFAULT '[]',
    preferred_skills JSONB DEFAULT '[]',
    experience_min_years FLOAT,
    experience_max_years FLOAT,
    education_requirements JSONB DEFAULT '[]',
    responsibilities JSONB DEFAULT '[]',
    certifications_required JSONB DEFAULT '[]',
    certifications_preferred JSONB DEFAULT '[]',
    raw_text TEXT,
    status VARCHAR(50) DEFAULT 'active',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_jobs_status ON jobs(status);
CREATE INDEX IF NOT EXISTS idx_jobs_created_at ON jobs(created_at);


-- Resumes table - stores extracted resume information
CREATE TABLE IF NOT EXISTS resumes (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    candidate_name VARCHAR(255) NOT NULL,
    email VARCHAR(255),
    phone VARCHAR(50),
    linkedin VARCHAR(500),
    location VARCHAR(255),
    summary TEXT,
    education JSONB DEFAULT '[]',
    work_experience JSONB DEFAULT '[]',
    skills JSONB DEFAULT '[]',
    certifications JSONB DEFAULT '[]',
    languages JSONB DEFAULT '[]',
    total_experience_years FLOAT,
    raw_text TEXT,
    extraction_confidence FLOAT DEFAULT 1.0,
    file_name VARCHAR(255),
    file_content TEXT,  -- Base64 encoded file content for re-processing
    file_hash VARCHAR(64),  -- For deduplication
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_resumes_email ON resumes(email);
CREATE INDEX IF NOT EXISTS idx_resumes_candidate_name ON resumes(candidate_name);
CREATE INDEX IF NOT EXISTS idx_resumes_created_at ON resumes(created_at);


-- Candidates table - tracks candidate screening and status
CREATE TABLE IF NOT EXISTS candidates (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    resume_id UUID REFERENCES resumes(id) ON DELETE SET NULL,
    job_id UUID REFERENCES jobs(id) ON DELETE SET NULL,
    name VARCHAR(255) NOT NULL,
    status VARCHAR(50) DEFAULT 'pending',
    classification VARCHAR(50),  -- good_fit, partial_fit, bad_fit
    confidence_score FLOAT,
    scoring_breakdown JSONB,
    matching_result JSONB,
    strengths JSONB DEFAULT '[]',
    weaknesses JSONB DEFAULT '[]',
    rationale JSONB DEFAULT '[]',
    recommendation TEXT,
    interview_questions JSONB,
    notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT valid_status CHECK (status IN ('pending', 'screening', 'selected', 'rejected', 'interview_scheduled'))
);

CREATE INDEX IF NOT EXISTS idx_candidates_status ON candidates(status);
CREATE INDEX IF NOT EXISTS idx_candidates_job_id ON candidates(job_id);
CREATE INDEX IF NOT EXISTS idx_candidates_classification ON candidates(classification);
CREATE INDEX IF NOT EXISTS idx_candidates_created_at ON candidates(created_at);


-- Chatbot sessions table - tracks candidate chatbot interactions
CREATE TABLE IF NOT EXISTS chatbot_sessions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    candidate_id UUID REFERENCES candidates(id) ON DELETE CASCADE,
    session_id VARCHAR(100),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    ended_at TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_chatbot_sessions_candidate_id ON chatbot_sessions(candidate_id);


-- Chatbot messages table - stores chat history
CREATE TABLE IF NOT EXISTS chatbot_messages (
    id SERIAL PRIMARY KEY,
    session_id UUID REFERENCES chatbot_sessions(id) ON DELETE CASCADE,
    role VARCHAR(20) NOT NULL,  -- 'user' or 'assistant'
    content TEXT NOT NULL,
    sources JSONB DEFAULT '[]',
    confidence FLOAT,
    guardrail_triggered BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_chatbot_messages_session_id ON chatbot_messages(session_id);


-- Skills taxonomy table - for skill normalization
CREATE TABLE IF NOT EXISTS skills_taxonomy (
    id SERIAL PRIMARY KEY,
    skill_name VARCHAR(100) NOT NULL UNIQUE,
    normalized_name VARCHAR(100) NOT NULL,
    category VARCHAR(50) NOT NULL,  -- technical, tools_frameworks, soft_skills
    aliases JSONB DEFAULT '[]',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_skills_taxonomy_category ON skills_taxonomy(category);
CREATE INDEX IF NOT EXISTS idx_skills_taxonomy_normalized ON skills_taxonomy(normalized_name);


-- FAQ documents table - for chatbot RAG
CREATE TABLE IF NOT EXISTS faq_documents (
    id SERIAL PRIMARY KEY,
    topic VARCHAR(100) NOT NULL,
    question TEXT NOT NULL,
    answer TEXT NOT NULL,
    tags JSONB DEFAULT '[]',
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_faq_documents_topic ON faq_documents(topic);
CREATE INDEX IF NOT EXISTS idx_faq_documents_is_active ON faq_documents(is_active);


-- Screening audit log - for tracking screening decisions
CREATE TABLE IF NOT EXISTS screening_audit_log (
    id SERIAL PRIMARY KEY,
    candidate_id UUID REFERENCES candidates(id) ON DELETE SET NULL,
    action VARCHAR(100) NOT NULL,
    old_status VARCHAR(50),
    new_status VARCHAR(50),
    details JSONB,
    performed_by VARCHAR(255),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_screening_audit_candidate_id ON screening_audit_log(candidate_id);
CREATE INDEX IF NOT EXISTS idx_screening_audit_action ON screening_audit_log(action);


-- ==================== Functions ====================

-- Function to update updated_at timestamp
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Triggers for updated_at
DROP TRIGGER IF EXISTS update_jobs_updated_at ON jobs;
CREATE TRIGGER update_jobs_updated_at
    BEFORE UPDATE ON jobs
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

DROP TRIGGER IF EXISTS update_candidates_updated_at ON candidates;
CREATE TRIGGER update_candidates_updated_at
    BEFORE UPDATE ON candidates
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

DROP TRIGGER IF EXISTS update_faq_documents_updated_at ON faq_documents;
CREATE TRIGGER update_faq_documents_updated_at
    BEFORE UPDATE ON faq_documents
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();


-- ==================== Chat Feedback Table ====================

CREATE TABLE IF NOT EXISTS chat_feedback (
    id SERIAL PRIMARY KEY,
    query TEXT NOT NULL,
    answer TEXT NOT NULL,
    confidence FLOAT,
    rating INTEGER CHECK (rating >= 1 AND rating <= 5),
    feedback_text TEXT,
    model_version VARCHAR(100),
    session_id VARCHAR(100),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_chat_feedback_rating ON chat_feedback(rating);
CREATE INDEX IF NOT EXISTS idx_chat_feedback_created_at ON chat_feedback(created_at);


-- ==================== Screening Feedback Table ====================

CREATE TABLE IF NOT EXISTS screening_feedback (
    id SERIAL PRIMARY KEY,
    candidate_id UUID REFERENCES candidates(id) ON DELETE CASCADE,
    feedback_type VARCHAR(50),
    rating INTEGER CHECK (rating >= 1 AND rating <= 5),
    feedback_text TEXT,
    is_correct BOOLEAN,
    actual_outcome VARCHAR(50),
    reviewer VARCHAR(255),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_screening_feedback_candidate_id ON screening_feedback(candidate_id);
CREATE INDEX IF NOT EXISTS idx_screening_feedback_type ON screening_feedback(feedback_type);


-- ==================== Question Feedback Table ====================

CREATE TABLE IF NOT EXISTS question_feedback (
    id SERIAL PRIMARY KEY,
    candidate_id UUID REFERENCES candidates(id) ON DELETE SET NULL,
    question_text TEXT NOT NULL,
    question_type VARCHAR(50),
    skill_focus VARCHAR(100),
    rating INTEGER CHECK (rating >= 1 AND rating <= 5),
    is_relevant BOOLEAN,
    is_appropriate_difficulty BOOLEAN,
    feedback_text TEXT,
    suggested_improvement TEXT,
    reviewer VARCHAR(255),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_question_feedback_rating ON question_feedback(rating);
CREATE INDEX IF NOT EXISTS idx_question_feedback_type ON question_feedback(question_type);


-- ==================== Training Examples Table ====================

CREATE TABLE IF NOT EXISTS training_examples (
    id SERIAL PRIMARY KEY,
    input_text TEXT NOT NULL,
    output_text TEXT NOT NULL,
    task_type VARCHAR(50),
    source VARCHAR(50),
    quality_score FLOAT,
    is_validated BOOLEAN DEFAULT FALSE,
    validated_by VARCHAR(255),
    used_in_training BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_training_examples_task_type ON training_examples(task_type);
CREATE INDEX IF NOT EXISTS idx_training_examples_is_validated ON training_examples(is_validated);


-- ==================== Audit Log Table ====================

CREATE TABLE IF NOT EXISTS audit_log (
    id SERIAL PRIMARY KEY,
    entity_type VARCHAR(50) NOT NULL,
    entity_id VARCHAR(100),
    action VARCHAR(100) NOT NULL,
    old_values JSONB,
    new_values JSONB,
    performed_by VARCHAR(255),
    ip_address VARCHAR(50),
    user_agent VARCHAR(500),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_audit_log_entity ON audit_log(entity_type, entity_id);
CREATE INDEX IF NOT EXISTS idx_audit_log_action ON audit_log(action);
CREATE INDEX IF NOT EXISTS idx_audit_log_created_at ON audit_log(created_at);


-- ==================== Views ====================

-- View for candidate screening summary
CREATE OR REPLACE VIEW candidate_screening_summary AS
SELECT 
    c.id,
    c.name,
    c.status,
    c.classification,
    c.confidence_score,
    j.title as job_title,
    r.email,
    r.total_experience_years,
    c.created_at,
    c.updated_at
FROM candidates c
LEFT JOIN jobs j ON c.job_id = j.id
LEFT JOIN resumes r ON c.resume_id = r.id
ORDER BY c.created_at DESC;


-- View for job application statistics
CREATE OR REPLACE VIEW job_application_stats AS
SELECT 
    j.id as job_id,
    j.title as job_title,
    j.status as job_status,
    COUNT(c.id) as total_candidates,
    COUNT(CASE WHEN c.classification = 'good_fit' THEN 1 END) as good_fits,
    COUNT(CASE WHEN c.classification = 'partial_fit' THEN 1 END) as partial_fits,
    COUNT(CASE WHEN c.classification = 'bad_fit' THEN 1 END) as bad_fits,
    COUNT(CASE WHEN c.status = 'selected' THEN 1 END) as selected,
    COUNT(CASE WHEN c.status = 'rejected' THEN 1 END) as rejected,
    AVG(c.confidence_score) as avg_confidence_score
FROM jobs j
LEFT JOIN candidates c ON j.id = c.job_id
GROUP BY j.id, j.title, j.status
ORDER BY j.created_at DESC;
