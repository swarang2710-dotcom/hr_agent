"""
Candidate Chatbot Service

RAG-based chatbot for selected candidates with guardrails.
Answers queries about hiring process, role expectations, interview rounds,
and company policies.
"""
import json
from typing import List, Dict, Optional, Tuple
from pathlib import Path
import numpy as np
from sentence_transformers import SentenceTransformer
import faiss

from app.recruitment.schemas import (
    ChatbotQuery,
    ChatbotResponse,
    Candidate,
    CandidateStatus,
)
from app.slm.flan_model import generate_answer
from app.utils.logging_config import get_chatbot_logger

logger = get_chatbot_logger()


# Guardrail patterns - topics to block or filter
BLOCKED_TOPICS = [
    "internal scoring",
    "evaluation score",
    "rating",
    "fit score",
    "ranking",
    "other candidates",
    "salary negotiation",
    "compensation details",
    "recruiter notes",
    "internal assessment",
    "rejection reason",
    "why rejected",
    "confidential",
    "internal process",
    "hiring manager opinion",
    "interview feedback",
    "reference check",
    "background check results",
]

# Pre-defined FAQ knowledge base
DEFAULT_FAQ_DATA = [
    {
        "topic": "hiring_process",
        "question": "What are the stages of the hiring process?",
        "answer": "Our hiring process typically consists of: 1) Application Review, 2) HR Screening Call, 3) Technical Interview, 4) Team Interview, 5) Final Interview with Hiring Manager, 6) Offer Discussion. The timeline varies by role but usually takes 2-4 weeks."
    },
    {
        "topic": "hiring_process",
        "question": "How long does the hiring process take?",
        "answer": "The typical hiring process takes 2-4 weeks from initial application to offer. This includes resume screening (1-2 days), HR call (1 week), technical interviews (1-2 weeks), and final decision (2-3 days)."
    },
    {
        "topic": "interview_rounds",
        "question": "What should I expect in the technical interview?",
        "answer": "The technical interview typically includes: coding exercises or live coding, system design discussions (for senior roles), questions about your past projects and technical decisions, and problem-solving scenarios. Prepare by reviewing fundamentals and practicing coding."
    },
    {
        "topic": "interview_rounds",
        "question": "How many interview rounds are there?",
        "answer": "Most positions have 3-4 interview rounds: 1) HR Screening (30 min), 2) Technical Round (60 min), 3) Team/Culture Fit (45 min), 4) Final Round with Hiring Manager (30-45 min). Some roles may have additional rounds."
    },
    {
        "topic": "interview_rounds",
        "question": "What is the HR screening call about?",
        "answer": "The HR screening call is typically 20-30 minutes and covers: your background and experience, motivation for the role, availability and notice period, salary expectations, and any questions you have about the company and role."
    },
    {
        "topic": "role_expectations",
        "question": "What are the typical work hours?",
        "answer": "We maintain flexible working hours with core hours from 10 AM to 4 PM. The standard work week is 40 hours. We support work-life balance and offer remote/hybrid options depending on the role."
    },
    {
        "topic": "role_expectations",
        "question": "Is remote work available?",
        "answer": "We offer flexible work arrangements including fully remote, hybrid, and in-office options depending on the role and team requirements. Your recruiter can provide specific details for your position."
    },
    {
        "topic": "role_expectations",
        "question": "What is the onboarding process like?",
        "answer": "Our onboarding program spans the first 90 days and includes: Day 1 orientation, IT setup and tool access, team introductions, mentorship assignment, training sessions, and regular check-ins with your manager."
    },
    {
        "topic": "company_policies",
        "question": "What benefits does the company offer?",
        "answer": "We offer comprehensive benefits including: health/dental/vision insurance, 401(k) with company match, paid time off, parental leave, professional development budget, wellness programs, and more. Specific details are shared during the offer stage."
    },
    {
        "topic": "company_policies",
        "question": "What is the company culture like?",
        "answer": "We foster a collaborative, inclusive, and innovative culture. We value transparency, continuous learning, and work-life balance. Teams are empowered to make decisions and we encourage open communication across all levels."
    },
    {
        "topic": "company_policies",
        "question": "Does the company support professional development?",
        "answer": "Yes! We provide annual learning budgets for courses, conferences, and certifications. We also offer internal training programs, mentorship opportunities, and career growth pathways."
    },
    {
        "topic": "next_steps",
        "question": "What happens after my interview?",
        "answer": "After your interview, the hiring team reviews all feedback within 2-3 business days. You'll hear from your recruiter about next steps, whether that's another round, an offer discussion, or feedback on your application."
    },
    {
        "topic": "next_steps", 
        "question": "How will I be contacted about the decision?",
        "answer": "Your recruiter will contact you via email or phone with the decision. If you're selected, we'll schedule a call to discuss the offer. If not, we provide constructive feedback when possible."
    },
    {
        "topic": "preparation",
        "question": "How should I prepare for my interview?",
        "answer": "To prepare: 1) Research the company and role thoroughly, 2) Review the job description and match your experience, 3) Prepare examples using the STAR method, 4) Practice technical skills if applicable, 5) Prepare thoughtful questions to ask."
    },
    {
        "topic": "preparation",
        "question": "What should I wear to the interview?",
        "answer": "We recommend business casual attire for most interviews. For technical roles, smart casual is acceptable. For leadership positions, business professional may be more appropriate. When in doubt, ask your recruiter."
    },
]


class CandidateChatbot:
    """
    RAG-based chatbot service for selected candidates.
    Implements guardrails to prevent information leakage.
    """
    
    def __init__(
        self,
        faq_data: Optional[List[Dict]] = None,
        embedding_model: str = 'all-MiniLM-L6-v2'
    ):
        """
        Initialize chatbot with FAQ data and embedding model.
        
        Args:
            faq_data: List of FAQ dictionaries with topic, question, answer
            embedding_model: Sentence transformer model name
        """
        self.faq_data = faq_data or DEFAULT_FAQ_DATA
        self._embedding_model = None
        self._model_name = embedding_model
        self._index = None
        self._embeddings = None
        
        # Candidate validation cache
        self._valid_candidates: Dict[str, CandidateStatus] = {}
        
        logger.info("CandidateChatbot initialized")
    
    @property
    def embedding_model(self) -> SentenceTransformer:
        """Lazy load embedding model."""
        if self._embedding_model is None:
            logger.info(f"Loading embedding model: {self._model_name}")
            self._embedding_model = SentenceTransformer(self._model_name)
            self._build_index()
        return self._embedding_model
    
    def _build_index(self):
        """Build FAISS index for FAQ retrieval."""
        logger.info("Building FAQ index...")
        
        # Create embeddings for all FAQ questions
        questions = [faq["question"] for faq in self.faq_data]
        self._embeddings = self._embedding_model.encode(questions, convert_to_numpy=True)
        
        # Build FAISS index
        dimension = self._embeddings.shape[1]
        self._index = faiss.IndexFlatIP(dimension)  # Inner product for cosine similarity
        
        # Normalize for cosine similarity
        faiss.normalize_L2(self._embeddings)
        self._index.add(self._embeddings)
        
        logger.info(f"FAQ index built with {len(questions)} entries")
    
    def register_candidate(self, candidate_id: str, status: CandidateStatus):
        """Register a candidate for chatbot access."""
        self._valid_candidates[candidate_id] = status
        logger.info(f"Registered candidate {candidate_id} with status {status}")
    
    def _validate_candidate(self, candidate_id: str) -> Tuple[bool, Optional[str]]:
        """Validate if candidate is allowed to use chatbot."""
        if candidate_id not in self._valid_candidates:
            return False, "Candidate not found. Please contact your recruiter."
        
        status = self._valid_candidates[candidate_id]
        
        # Only selected or interview-scheduled candidates can use chatbot
        allowed_statuses = [
            CandidateStatus.SELECTED,
            CandidateStatus.INTERVIEW_SCHEDULED,
            CandidateStatus.SCREENING  # Allow during screening too
        ]
        
        if status not in allowed_statuses:
            return False, f"Chatbot access not available for candidates with status: {status.value}"
        
        return True, None
    
    def _check_guardrails(self, query: str) -> Tuple[bool, Optional[str]]:
        """
        Check if query violates guardrails.
        
        Returns:
            (is_blocked, block_message)
        """
        query_lower = query.lower()
        
        for blocked in BLOCKED_TOPICS:
            if blocked in query_lower:
                return True, (
                    "I'm sorry, but I cannot provide information about internal "
                    "evaluation processes or confidential details. Please direct "
                    "such questions to your recruiter."
                )
        
        # Check for attempts to extract internal information
        extraction_patterns = [
            "what is my score",
            "how did i rank",
            "compared to other",
            "what did they say about",
            "internal feedback",
            "why was i",
            "chances of getting",
        ]
        
        for pattern in extraction_patterns:
            if pattern in query_lower:
                return True, (
                    "I can only answer questions about the hiring process, "
                    "role expectations, and company policies. For specific "
                    "feedback on your application, please speak with your recruiter."
                )
        
        return False, None
    
    def _retrieve_context(self, query: str, top_k: int = 3) -> List[Dict]:
        """Retrieve relevant FAQ entries using semantic search."""
        # Ensure index is built
        _ = self.embedding_model
        
        # Encode query
        query_embedding = self._embedding_model.encode([query], convert_to_numpy=True)
        faiss.normalize_L2(query_embedding)
        
        # Search
        distances, indices = self._index.search(query_embedding, top_k)
        
        # Collect results
        results = []
        for i, (dist, idx) in enumerate(zip(distances[0], indices[0])):
            if idx < len(self.faq_data):
                results.append({
                    "faq": self.faq_data[idx],
                    "score": float(dist)
                })
        
        return results
    
    def _format_context(self, retrieved: List[Dict]) -> str:
        """Format retrieved FAQs as context for SLM."""
        if not retrieved:
            return "No specific information available."
        
        context_parts = []
        for item in retrieved:
            faq = item["faq"]
            context_parts.append(f"Q: {faq['question']}\nA: {faq['answer']}")
        
        return "\n\n".join(context_parts)
    
    def answer_query(
        self,
        query: ChatbotQuery,
        candidate: Optional[Candidate] = None
    ) -> ChatbotResponse:
        """
        Answer a candidate query with RAG and guardrails.
        
        Args:
            query: The chatbot query
            candidate: Optional candidate object for validation
            
        Returns:
            Chatbot response with sources and guardrail info
        """
        logger.info(f"Processing query from candidate {query.candidate_id}")
        
        # Validate candidate
        if candidate:
            self.register_candidate(query.candidate_id, candidate.status)
        
        is_valid, validation_msg = self._validate_candidate(query.candidate_id)
        if not is_valid:
            return ChatbotResponse(
                response=validation_msg,
                sources=[],
                confidence=1.0,
                guardrail_triggered=True,
                guardrail_message="Access validation failed"
            )
        
        # Check guardrails
        is_blocked, block_msg = self._check_guardrails(query.query)
        if is_blocked:
            logger.warning(f"Guardrail triggered for query: {query.query[:50]}...")
            return ChatbotResponse(
                response=block_msg,
                sources=[],
                confidence=1.0,
                guardrail_triggered=True,
                guardrail_message="Query blocked by guardrails"
            )
        
        # Retrieve relevant context
        retrieved = self._retrieve_context(query.query)
        context = self._format_context(retrieved)
        sources = [item["faq"]["topic"] for item in retrieved]
        
        # Calculate confidence based on retrieval scores
        if retrieved:
            avg_score = sum(item["score"] for item in retrieved) / len(retrieved)
            confidence = min(1.0, avg_score)
        else:
            confidence = 0.5
        
        # Generate response using SLM with context
        prompt = f"""You are a helpful HR assistant chatbot for job candidates.
Answer the following question based on the provided context.
Be friendly, professional, and concise.
If you don't have enough information, say so and suggest contacting the recruiter.

Context:
{context}

Question: {query.query}

Answer:"""
        
        try:
            response = generate_answer(query.query, context)
            
            # Post-process response
            response = self._post_process_response(response)
            
        except Exception as e:
            logger.error(f"SLM generation failed: {e}")
            # Fallback to best FAQ match
            if retrieved:
                response = retrieved[0]["faq"]["answer"]
            else:
                response = (
                    "I apologize, but I'm having trouble processing your question. "
                    "Please try rephrasing or contact your recruiter for assistance."
                )
        
        return ChatbotResponse(
            response=response,
            sources=list(set(sources)),
            confidence=round(confidence, 3),
            guardrail_triggered=False
        )
    
    def _post_process_response(self, response: str) -> str:
        """Post-process SLM response to ensure quality and safety."""
        if not response:
            return (
                "I don't have enough information to answer that question. "
                "Please contact your recruiter for more details."
            )
        
        # Remove any accidental internal information
        for blocked in BLOCKED_TOPICS:
            if blocked.lower() in response.lower():
                return (
                    "I can help you with questions about the hiring process, "
                    "role expectations, and company policies. What would you like to know?"
                )
        
        # Ensure response isn't too short
        if len(response) < 20:
            return (
                f"{response} Feel free to ask if you need more details!"
            )
        
        return response
    
    def add_faq(self, topic: str, question: str, answer: str):
        """Add a new FAQ entry and rebuild index."""
        self.faq_data.append({
            "topic": topic,
            "question": question,
            "answer": answer
        })
        
        # Rebuild index
        if self._embedding_model is not None:
            self._build_index()
        
        logger.info(f"Added new FAQ: {question[:50]}...")
    
    def load_faqs_from_file(self, filepath: str):
        """Load FAQs from a JSON file."""
        with open(filepath, 'r') as f:
            additional_faqs = json.load(f)
        
        self.faq_data.extend(additional_faqs)
        
        # Rebuild index
        if self._embedding_model is not None:
            self._build_index()
        
        logger.info(f"Loaded {len(additional_faqs)} FAQs from {filepath}")


# Singleton instance
_chatbot_instance = None


def get_candidate_chatbot() -> CandidateChatbot:
    """Get singleton CandidateChatbot instance."""
    global _chatbot_instance
    if _chatbot_instance is None:
        _chatbot_instance = CandidateChatbot()
    return _chatbot_instance
