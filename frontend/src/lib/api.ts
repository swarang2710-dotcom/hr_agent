import axios from 'axios'

const API_BASE_URL = import.meta.env.VITE_API_URL || '/api'

export const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
})

// Request interceptor for logging
api.interceptors.request.use(
  (config) => {
    console.log(`[API] ${config.method?.toUpperCase()} ${config.url}`)
    return config
  },
  (error) => {
    return Promise.reject(error)
  }
)

// Response interceptor for error handling
api.interceptors.response.use(
  (response) => response,
  (error) => {
    const message = error.response?.data?.detail || error.message || 'An error occurred'
    console.error('[API Error]', message)
    return Promise.reject(error)
  }
)

// ==================== Jobs API ====================

export interface Job {
  id: string
  title: string
  department?: string
  required_skills: string[]
  preferred_skills: string[]
  experience_min_years?: number
  experience_max_years?: number
  education_requirements: string[]
  responsibilities: string[]
  status: string
  created_at: string
}

export interface CreateJobRequest {
  title: string
  department?: string
  raw_text: string
}

export const jobsApi = {
  getAll: async (): Promise<Job[]> => {
    const { data } = await api.get('/recruitment/jobs')
    return data
  },

  getById: async (id: string): Promise<Job> => {
    const { data } = await api.get(`/recruitment/jobs/${id}`)
    return data
  },

  create: async (job: CreateJobRequest): Promise<Job> => {
    const { data } = await api.post('/recruitment/job', job)
    return data
  },

  parseJD: async (rawText: string): Promise<Job> => {
    const { data } = await api.post('/recruitment/job/parse', { raw_text: rawText })
    return data
  },
}

// ==================== Resume API ====================

export interface Resume {
  id: string
  candidate_name: string
  email?: string
  phone?: string
  linkedin?: string
  location?: string
  summary?: string
  education: Education[]
  work_experience: WorkExperience[]
  skills: string[]
  certifications: string[]
  languages: string[]
  total_experience_years?: number
  extraction_confidence: number
  file_name?: string
  created_at: string
}

export interface Education {
  degree: string
  institution: string
  year?: string
  field?: string
}

export interface WorkExperience {
  title: string
  company: string
  start_date?: string
  end_date?: string
  duration_years?: number
  responsibilities: string[]
}

export const resumeApi = {
  upload: async (file: File): Promise<Resume> => {
    const formData = new FormData()
    formData.append('file', file)
    const { data } = await api.post('/recruitment/resume/upload', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
    return data
  },

  getById: async (id: string): Promise<Resume> => {
    const { data } = await api.get(`/recruitment/resumes/${id}`)
    return data
  },
}

// ==================== Screening API ====================

export interface ScreeningResult {
  candidate_id: string
  name: string
  classification: 'good_fit' | 'partial_fit' | 'bad_fit'
  confidence_score: number
  scoring_breakdown: ScoringBreakdown
  matching_result: MatchingResult
  strengths: string[]
  weaknesses: string[]
  rationale: string[]
  recommendation: string
  interview_questions?: InterviewQuestions
}

export interface ScoringBreakdown {
  skill_score: number
  experience_score: number
  education_score: number
  certification_score: number
  total_weighted_score: number
}

export interface MatchingResult {
  overall_score: number
  skill_match_percentage: number
  matched_skills: string[]
  missing_skills: string[]
  additional_skills: string[]
}

export interface InterviewQuestions {
  technical: Question[]
  scenario: Question[]
  behavioral: Question[]
}

export interface Question {
  question: string
  focus_area: string
  difficulty?: string
  expected_competency?: string
}

export interface ScreenRequest {
  resume_id: string
  job_id: string
  generate_questions?: boolean
}

export const screeningApi = {
  screen: async (request: ScreenRequest): Promise<ScreeningResult> => {
    const { data } = await api.post('/recruitment/screen', request)
    return data
  },

  screenWithFiles: async (
    resumeFile: File,
    jobDescription: string,
    generateQuestions = true
  ): Promise<ScreeningResult> => {
    const formData = new FormData()
    formData.append('resume_file', resumeFile)
    formData.append('job_description', jobDescription)
    formData.append('generate_questions', String(generateQuestions))
    
    const { data } = await api.post('/recruitment/screen/quick', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
    return data
  },

  batchScreen: async (resumeFiles: File[], jobId: string): Promise<ScreeningResult[]> => {
    const formData = new FormData()
    resumeFiles.forEach((file) => formData.append('resume_files', file))
    formData.append('job_id', jobId)
    
    const { data } = await api.post('/recruitment/screen/batch', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
    return data
  },
}

// ==================== Candidates API ====================

export interface Candidate {
  id: string
  name: string
  status: string
  classification?: string
  confidence_score?: number
  job_id?: string
  resume_id?: string
  created_at: string
  updated_at: string
}

export const candidatesApi = {
  getAll: async (jobId?: string): Promise<Candidate[]> => {
    const params = jobId ? { job_id: jobId } : {}
    const { data } = await api.get('/recruitment/candidates', { params })
    return data
  },

  getById: async (id: string): Promise<Candidate> => {
    const { data } = await api.get(`/recruitment/candidates/${id}`)
    return data
  },

  updateStatus: async (id: string, status: string): Promise<Candidate> => {
    const { data } = await api.patch(`/recruitment/candidates/${id}/status`, { status })
    return data
  },
}

// ==================== Chatbot API ====================

export interface ChatMessage {
  role: 'user' | 'assistant'
  content: string
  sources?: string[]
  confidence?: number
  guardrail_triggered?: boolean
  id?: number
}

export interface ChatSession {
  id: string
  candidate_id: string
  session_token: string
  is_active: boolean
  messages: ChatMessage[]
  created_at: string
}

export interface ChatRequest {
  query: string
  session_token?: string
  candidate_id?: string
}

export interface ChatResponse {
  answer: string
  confidence: number
  sources: string[]
  guardrail_triggered: boolean
  session_token?: string
  message_id?: number
}

export const chatbotApi = {
  sendMessage: async (request: ChatRequest): Promise<ChatResponse> => {
    const { data } = await api.post('/recruitment/chat', request)
    return data
  },

  getSession: async (token: string): Promise<ChatSession> => {
    const { data } = await api.get(`/recruitment/chat/session/${token}`)
    return data
  },

  rateMessage: async (messageId: number, rating: number): Promise<void> => {
    await api.post(`/recruitment/chat/rate/${messageId}`, { rating })
  },

  // General HR chatbot (existing endpoint)
  askHR: async (query: string): Promise<ChatResponse> => {
    const { data } = await api.post('/chat/query', { query })
    return data
  },
}

// ==================== Feedback API ====================

export interface FeedbackRequest {
  query?: string
  answer?: string
  rating: number
  feedback_text?: string
  candidate_id?: string
  feedback_type?: string
}

// Thumbs up/down feedback for self-learning
export interface ThumbsFeedbackRequest {
  log_id?: number
  query: string
  response: string
  thumbs_up: boolean  // TRUE = 👍, FALSE = 👎
  feedback_text?: string
}

export interface ThumbsFeedbackResponse {
  status: string
  message: string
  feedback_id: number
}

export interface FeedbackStats {
  total_feedback: number
  thumbs_up: number
  thumbs_down: number
  approval_rate: number
  model_checkpoint?: string
}

export const feedbackApi = {
  submitChatFeedback: async (feedback: FeedbackRequest): Promise<void> => {
    await api.post('/feedback/chat', feedback)
  },

  submitScreeningFeedback: async (candidateId: string, feedback: FeedbackRequest): Promise<void> => {
    await api.post(`/recruitment/candidates/${candidateId}/feedback`, feedback)
  },

  submitQuestionFeedback: async (feedback: FeedbackRequest): Promise<void> => {
    await api.post('/feedback/questions', feedback)
  },

  // Thumbs up/down for FAQ Chatbot (Candidate Portal)
  submitFaqThumbs: async (feedback: ThumbsFeedbackRequest): Promise<ThumbsFeedbackResponse> => {
    const { data } = await api.post('/faq/feedback/thumbs', feedback)
    return data
  },

  getFaqStats: async (): Promise<FeedbackStats> => {
    const { data } = await api.get('/faq/feedback/stats')
    return data
  },

  // Thumbs up/down for Policy Chatbot (HR Portal)
  submitPolicyThumbs: async (feedback: ThumbsFeedbackRequest): Promise<ThumbsFeedbackResponse> => {
    const { data } = await api.post('/chat/feedback/thumbs', feedback)
    return data
  },

  getPolicyStats: async (): Promise<FeedbackStats> => {
    const { data } = await api.get('/chat/feedback/stats')
    return data
  },

  // Thumbs up/down for Question Recommender (HR Portal)
  submitQuestionThumbs: async (feedback: ThumbsFeedbackRequest): Promise<ThumbsFeedbackResponse> => {
    const { data } = await api.post('/questions/feedback/thumbs', feedback)
    return data
  },

  getQuestionStats: async (): Promise<FeedbackStats> => {
    const { data } = await api.get('/questions/feedback/stats')
    return data
  },
}

// ==================== Analytics API ====================

export interface AnalyticsData {
  total_candidates: number
  good_fit_count: number
  partial_fit_count: number
  bad_fit_count: number
  avg_confidence: number
  screening_accuracy?: number
  top_skills: SkillCount[]
  daily_screenings: DailyCount[]
}

export interface SkillCount {
  skill: string
  count: number
}

export interface DailyCount {
  date: string
  count: number
}

export const analyticsApi = {
  getDashboard: async (): Promise<AnalyticsData> => {
    const { data } = await api.get('/recruitment/analytics/dashboard')
    return data
  },

  getCandidateStats: async (jobId?: string): Promise<AnalyticsData> => {
    const params = jobId ? { job_id: jobId } : {}
    const { data } = await api.get('/recruitment/analytics/candidates', { params })
    return data
  },
}

export default api
